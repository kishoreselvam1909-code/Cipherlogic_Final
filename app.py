import os
from dotenv import load_dotenv
load_dotenv(override=True)
import shutil
import sqlite3
import random
import logging
import re
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, send_from_directory, session, redirect, url_for, send_file
from io import BytesIO
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.config['SECRET_KEY'] = 'cipherlogic_secure_key_2026'
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance', 'vault.db')
app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'Server_Side_Storage')
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0 # Disable caching for development
# Session timeout configuration
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=1)

db = SQLAlchemy(app)

@app.before_request
def make_session_permanent():
    session.permanent = True

@app.route('/api/settings/timeout', methods=['POST'])
def update_timeout():
    if 'user_id' not in session: return jsonify({"message": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    minutes = data.get('minutes', 60)
    try:
        minutes = int(minutes)
        if minutes < 1: minutes = 1
        app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=minutes)
        return jsonify({"message": "Timeout updated", "new_timeout": minutes}), 200
    except: return jsonify({"message": "Invalid value"}), 400

import secrets
import string

# User Table
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    is_verified = db.Column(db.Boolean, default=True)
    is_locked = db.Column(db.Boolean, default=False)
    otp_code = db.Column(db.String(6), nullable=True)
    otp_expiry = db.Column(db.DateTime, nullable=True)
    name = db.Column(db.String(150), nullable=True)
    dob = db.Column(db.String(50), nullable=True)
    recovery_key = db.Column(db.String(32), unique=True, nullable=False, default="00000000000000000000000000000000")

def generate_recovery_key():
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(32))

class Log(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    timestamp = db.Column(db.String(50), nullable=False)

class VaultFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    user_file_path = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

from blockchain import Blockchain
audit_ledger = Blockchain(db_path=os.path.join(basedir, 'instance', 'vault.db'))

with app.app_context():
    db.create_all()
    # Phase 1: Sync traditional SQLite logs into the cryptographic chain on boot
    audit_ledger.sync_with_sqlite()

from functools import wraps

# --- UTILS ---

def check_account_lock(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' in session:
            user = User.query.get(session['user_id'])
            if user and user.is_locked:
                session.clear()
                return redirect(url_for('index', locked=1))
        return f(*args, **kwargs)
    return decorated_function

def notify_user_lock(user_email, is_locked):
    """Sends a Gmail notification when a vault is locked/unlocked."""
    sender = os.getenv("GMAIL_EMAIL")
    password = os.getenv("GMAIL_APP_PASSWORD")
    if not sender or not password:
        print("Email credentials missing, skipping notification.")
        return

    subject = "SECURITY ALERT: Vault Access Restricted" if is_locked else "SECURITY UPDATE: Vault Access Restored"
    body = f"""
    Hello,
    
    The Administrator has {'LOCKED' if is_locked else 'UNLOCKED'} your CipherLogic Vault.
    
    {'While locked, you will not be able to access your files or dashboard.' if is_locked else 'You can now access your files as normal.'}
    
    If you believe this is an error, please contact support.
    
    Best,
    CipherLogic Security Team
    """
    
    msg = MIMEMultipart()
    msg['From'] = sender
    msg['To'] = user_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"Email Error: {e}")
        return False

def log_event(user_id, action):
    """Logs an action to the DB and the blockchain ledger."""
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_log = Log(user_id=user_id, action=action, timestamp=timestamp)
        db.session.add(new_log)
        db.session.commit()
        audit_ledger.mine_log(user_id=user_id, action=action, timestamp=timestamp, log_id=new_log.id)
        return True
    except Exception as e:
        print(f"Logging Error: {e}")
        return False

def get_file_icon(filename):
    """Determines the Font Awesome icon class based on the file extension."""
    _, ext = os.path.splitext(filename)
    ext = ext.lower()
    icon_map = {
        'fa-file-image': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg'],
        'fa-file-pdf':   ['.pdf'],
        'fa-file-word':  ['.doc', '.docx'],
        'fa-file-excel': ['.xls', '.xlsx'],
        'fa-file-archive': ['.zip', '.rar', '.tar', '.gz', '.7z'],
        'fa-file-code':  ['.py', '.js', '.html', '.css', '.json']
    }
    for icon_class, extensions in icon_map.items():
        if ext in extensions:
            return icon_class
    return 'fa-file'

def get_file_category(filename):
    """Categorizes files for frontend display logic."""
    _, ext = os.path.splitext(filename)
    ext = ext.lower()
    if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg']:
        return 'image'
    elif ext in ['.pdf']:
        return 'pdf'
    elif ext in ['.zip', '.rar', '.tar', '.gz', '.7z']:
        return 'archive'
    return 'other'

def is_strong_password(password):
    if len(password) < 8: return False
    if not re.search(r"[A-Z]", password): return False
    if not re.search(r"\d", password): return False
    if not re.search(r"[@$!%*?&]", password): return False
    return True

# --- ROUTES ---

@app.route('/favicon.ico')
def favicon():
    return '', 204

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard_view'))
    return render_template('login.html')

@app.route('/register', methods=['POST'])
def register_user():
    data = request.get_json(silent=True) or request.form
    email = data.get('email')
    password = data.get('password')
    name = data.get('name')
    dob = data.get('dob')

    if not email or not password or not name or not dob:
        return jsonify({"message": "All fields required"}), 400

    if not is_strong_password(password):
        return jsonify({"message": "Weak password"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"message": "Email already exists"}), 400

    hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')
    recovery_key = generate_recovery_key()
    new_user = User(name=name, dob=dob, email=email, password=hashed_pw, recovery_key=recovery_key, is_verified=True)
    db.session.add(new_user)
    db.session.commit()
    log_event(new_user.id, "Account Created & Identity Verified")
    return jsonify({"message": "Success", "require_otp": False, "recovery_key": recovery_key}), 200

@app.route('/login', methods=['POST'])
def login_user():
    data = request.get_json(silent=True) or request.form
    user = User.query.filter_by(email=data.get('email')).first()
    if user and check_password_hash(user.password, data.get('password')):
        if user.is_locked:
            return jsonify({"message": "Vault Access Restricted. Contact Administrator."}), 403
        session['user_id'] = user.id
        session['email'] = user.email
        log_event(user.id, "Secure Login Successful")
        return jsonify({"message": "Success", "require_otp": False}), 200
    return jsonify({"message": "Invalid credentials"}), 401

@app.route('/recovery')
def recovery_view():
    return render_template('recovery.html')

@app.route('/recover', methods=['POST'])
def recover_vault():
    data = request.get_json(silent=True) or request.form
    email = data.get('email')
    recovery_key = data.get('recovery_key')
    new_password = data.get('new_password')

    if not email or not recovery_key or not new_password:
        return jsonify({"message": "All fields required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"message": "Invalid credentials or recovery key"}), 401

    if user.recovery_key != recovery_key:
        return jsonify({"message": "Incorrect recovery key. Please check for typos or refer to your physical backup."}), 401

    if not is_strong_password(new_password):
        return jsonify({"message": "Weak new password"}), 400

    user.password = generate_password_hash(new_password, method='pbkdf2:sha256')
    db.session.commit()
    log_event(user.id, "Emergency Vault Recovery - Password Reset")
    return jsonify({"message": "Vault unlocked and password updated successfully"}), 200

@app.route('/dashboard')
@check_account_lock
def dashboard_view():
    if 'user_id' not in session: return redirect(url_for('index'))
    user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
    files = []
    if os.path.exists(user_folder):
        files = [{'name': f, 'icon': get_file_icon(f)} for f in os.listdir(user_folder)]
    return render_template('dashboard.html', files=files)

@app.route('/insights')
@check_account_lock
def insights_view():
    if 'user_id' not in session: return redirect(url_for('index'))
    return render_template('insights.html')

@app.route('/api/insights')
@check_account_lock
def get_insights():
    if 'user_id' not in session: return jsonify({"message": "Unauthorized"}), 401
    user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
    if not os.path.exists(user_folder):
        return jsonify({'total_files': 0, 'total_folders': 0, 'total_size_bytes': 0, 'type_breakdown': []})
    total_files = total_folders = total_size_bytes = 0
    type_counts = {}; type_sizes = {}
    for root, dirs, files in os.walk(user_folder):
        total_folders += len(dirs)
        for f in files:
            total_files += 1
            file_path = os.path.join(root, f)
            try:
                size = os.path.getsize(file_path); total_size_bytes += size
                _, ext = os.path.splitext(f); ext = ext.lstrip('.').lower() or 'unknown'
                type_counts[ext] = type_counts.get(ext, 0) + 1; type_sizes[ext] = type_sizes.get(ext, 0) + size
            except: pass
    type_breakdown = [{'type': k, 'count': v, 'size': type_sizes[k]} for k, v in type_counts.items()]
    type_breakdown.sort(key=lambda x: x['count'], reverse=True)
    return jsonify({'total_files': total_files, 'total_folders': total_folders, 'total_size_bytes': total_size_bytes, 'type_breakdown': type_breakdown})

@app.route('/upload', methods=['POST'])
@check_account_lock
def upload_file():
    try:
        if 'user_id' not in session: return jsonify({"message": "Unauthorized"}), 401
        if 'file' not in request.files: return jsonify({"message": "No file"}), 400
        
        target_path = request.form.get('path', '')
        file = request.files['file']
        filename = secure_filename(file.filename)
        if not filename: return jsonify({"message": "Invalid filename or empty file."}), 400
        
        user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
        # Sanitize and join target_path
        if target_path:
            # Basic sanitization to prevent directory traversal
            target_path = target_path.strip('/').replace('..', '')
            upload_dir = os.path.join(user_folder, target_path)
        else:
            upload_dir = user_folder

        if not os.path.abspath(upload_dir).startswith(os.path.abspath(user_folder)):
            return jsonify({"message": "Invalid path security violation"}), 403

        os.makedirs(upload_dir, exist_ok=True)
        
        user_file_path = os.path.join(upload_dir, filename)
        file.save(user_file_path)
            
        # Save metadata to DB
        vault_file = VaultFile(
            user_id=session['user_id'],
            filename=filename,
            user_file_path=user_file_path
        )
        db.session.add(vault_file)
        db.session.commit()
        log_event(session['user_id'], f"Uploaded file: {filename} to {target_path or 'root'}")
        return jsonify({"message": "Upload successful"}), 200
    except Exception as e:
        return jsonify({"message": str(e)}), 500

@app.route('/files')
@check_account_lock
def get_file_list():
    if 'user_id' not in session: return jsonify([])
    path = request.args.get('path', '')
    search = request.args.get('search', '').lower()
    user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
    
    if search:
        matched_files = []
        for root, dirs, files in os.walk(user_folder):
            for name in dirs + files:
                if search in name.lower():
                    rel_dir = os.path.relpath(root, user_folder)
                    if rel_dir == ".": rel_dir = ""
                    
                    full_p = os.path.join(root, name)
                    is_dir = os.path.isdir(full_p)
                    
                    item = {'name': name, 'is_folder': is_dir, 'rel_path': rel_dir.replace('\\', '/')}
                    if not is_dir:
                        cat = get_file_category(name)
                        _, ext = os.path.splitext(name)
                        item.update({'icon': get_file_icon(name), 'category': cat, 'file_type': ext.lstrip('.').lower() or 'file'})
                    matched_files.append(item)
        return jsonify(matched_files)

    target_dir = os.path.join(user_folder, path)
    if not os.path.abspath(target_dir).startswith(os.path.abspath(user_folder)) or not os.path.exists(target_dir): return jsonify([])
    
    files = []
    for f in os.listdir(target_dir):
        full_path = os.path.join(target_dir, f); is_folder = os.path.isdir(full_path)
        if is_folder: files.append({'name': f, 'is_folder': True})
        else:
            cat = get_file_category(f); _, ext = os.path.splitext(f)
            files.append({'name': f, 'icon': get_file_icon(f), 'category': cat, 'is_image': (cat == 'image'), 'file_type': ext.lstrip('.').lower() or 'file', 'is_folder': False})
    return jsonify(files)

@app.route('/download/<path:filename>')
@check_account_lock
def download_file(filename):
    if 'user_id' not in session: return redirect(url_for('index'))
    try:
        user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
        return send_from_directory(user_folder, filename, as_attachment=True)
    except Exception as e:
        return str(e), 500

@app.route('/delete/<path:filename>', methods=['DELETE'])
@check_account_lock
def delete_vault_file(filename):
    if 'user_id' not in session: return jsonify({"message": "Unauthorized"}), 401
    user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
    abs_file_path = os.path.abspath(os.path.join(user_folder, filename))
    if not abs_file_path.startswith(os.path.abspath(user_folder)): return jsonify({"message": "Invalid path"}), 400
    
    if os.path.exists(abs_file_path):
        # RAID-Style Shadow Mirror (Soft Delete)
        shadow_dir = os.path.join(app.config['UPLOAD_FOLDER'], '.shadow_mirrors', str(session['user_id']))
        os.makedirs(shadow_dir, exist_ok=True)
        
        rel_path = os.path.relpath(abs_file_path, user_folder).replace('\\', '/')
        shadow_target = os.path.abspath(os.path.join(shadow_dir, rel_path))
        os.makedirs(os.path.dirname(shadow_target), exist_ok=True)
        
        if os.path.exists(shadow_target):
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            shadow_target += f"_{timestamp}"
        
        shutil.move(abs_file_path, shadow_target)

        # Log this action for the ledger and retrieval
        log_event(session['user_id'], f"Deleted file: {rel_path}")

        return jsonify({"message": "Deleted securely (Mirrored)"}), 200
        
    return jsonify({"message": "Not found"}), 404

@app.route('/create_folder', methods=['POST'])
@check_account_lock
def create_folder():
    if 'user_id' not in session: return jsonify({"message": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    folder_name = data.get('folder_name'); path = data.get('path', '')
    user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
    target_dir = os.path.join(user_folder, path)
    if not os.path.abspath(target_dir).startswith(os.path.abspath(user_folder)): return jsonify({"message": "Invalid path"}), 400
    new_folder_path = os.path.join(target_dir, secure_filename(folder_name))
    if os.path.exists(new_folder_path): return jsonify({"message": "Exists"}), 400
    os.makedirs(new_folder_path)
    log_event(session['user_id'], f"Created folder: {folder_name} in {path or 'root'}")
    return jsonify({"message": "Created"}), 201

@app.route('/folders')
@check_account_lock
def get_folders():
    if 'user_id' not in session: return jsonify([])
    user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
    if not os.path.exists(user_folder): return jsonify([])
    folders = []
    for root, dirs, _ in os.walk(user_folder):
        for d in dirs:
            rel_path = os.path.relpath(os.path.join(root, d), user_folder)
            folders.append(rel_path.replace('\\', '/'))
    return jsonify(folders)

@app.route('/move_file', methods=['POST'])
@check_account_lock
def move_file():
    if 'user_id' not in session: return jsonify({"message": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    source_path = data.get('source_path'); target_path = data.get('target_path', '')
    user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(session['user_id']))
    abs_src = os.path.abspath(os.path.join(user_folder, source_path))
    abs_tgt = os.path.abspath(os.path.join(user_folder, target_path))
    
    if not os.path.exists(abs_src): return jsonify({"message": "Source not found"}), 404
    if not abs_src.startswith(os.path.abspath(user_folder)) or not abs_tgt.startswith(os.path.abspath(user_folder)): return jsonify({"message": "Invalid"}), 400
    
    tgt_path_full = os.path.join(abs_tgt, os.path.basename(abs_src))
    if os.path.exists(tgt_path_full): return jsonify({"message": "Target already exists"}), 400
    
    shutil.move(abs_src, tgt_path_full)
    log_event(session['user_id'], f"Moved item: {source_path} to {target_path or 'root'}")
    return jsonify({"message": "Moved"}), 200

@app.route('/logout')
def logout_user():
    if 'user_id' in session:
        log_event(session['user_id'], "User Logged Out Safely")
    session.clear(); return redirect(url_for('index'))

@app.route('/log', methods=['POST'])
def save_log():
    if 'user_id' in session:
        action = (request.get_json(silent=True) or {}).get('action')
        if action:
            log_event(session['user_id'], action)
    return jsonify({"status": "success"}), 200

@app.route('/logs')
def get_logs():
    if 'user_id' not in session: return jsonify([])
    logs = Log.query.filter_by(user_id=session['user_id']).order_by(Log.id.desc()).all()
    return jsonify([{'action': l.action, 'timestamp': l.timestamp} for l in logs])

@app.route('/api/audit/verify')
def verify_blockchain():
    """
    Mathematically verifies the physical integrity of the SQLite database
    against the immutable SHA-256 chain in the memory ledger.
    """
    if 'user_id' not in session: return jsonify({"message": "Unauthorized"}), 401
    
    is_valid = audit_ledger.is_chain_valid(audit_ledger.chain)
    total_blocks = len(audit_ledger.chain)
    
    if is_valid:
        return jsonify({
            "status": "INTEGRITY_VERIFIED", 
            "message": "The cryptographic ledger mathematically matches the SQLite database. Zero tampering detected.",
            "blocks_secured": total_blocks,
            "latest_hash": audit_ledger.hash(audit_ledger.get_last_block())
        }), 200
    else:
        return jsonify({
            "status": "TAMPER_DETECTED",
            "message": "CRITICAL ALERT: The SQLite database history has been maliciously altered and no longer matches the Blockchain hashes!",
            "blocks_secured": total_blocks
        }), 403

# --- ADMIN GATEWAY ---

ADMIN_KEY = "CipherMaster2026!"

@app.route('/admin')
def admin_view():
    return render_template('admin.html')

@app.route('/admin/auth', methods=['POST'])
def admin_auth():
    data = request.get_json(silent=True) or request.form
    if data.get('admin_key') == ADMIN_KEY:
        session['is_admin'] = True
        return jsonify({"message": "Admin Authorized"}), 200
    return jsonify({"message": "Unauthorized Access Denied"}), 401
    
@app.route('/api/admin/users')
def admin_get_users():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    users = User.query.all()
    user_data = []
    for u in users:
        # Calculate total vault size robustly
        user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(u.id))
        total_size = 0
        if os.path.exists(user_folder):
            for root, _, files in os.walk(user_folder):
                for f in files:
                    try: total_size += os.path.getsize(os.path.join(root, f))
                    except: pass
        
        user_data.append({
            "id": u.id, "name": u.name, "dob": u.dob, "email": u.email, 
            "is_verified": u.is_verified, "is_locked": u.is_locked, "vault_size": total_size
        })
    return jsonify(user_data)

@app.route('/api/admin/mirrors')
def admin_get_mirrors():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    shadow_base = os.path.join(app.config['UPLOAD_FOLDER'], '.shadow_mirrors')
    mirrored_files = []
    if os.path.exists(shadow_base):
        for user_id_str in os.listdir(shadow_base):
            user_shadow_dir = os.path.join(shadow_base, user_id_str)
            if os.path.isdir(user_shadow_dir):
                for root, _, files in os.walk(user_shadow_dir):
                    for f in files:
                        full_path = os.path.join(root, f)
                        rel_path = os.path.relpath(full_path, user_shadow_dir)
                        try: size = os.path.getsize(full_path)
                        except: size = 0
                        mirrored_files.append({
                            "user_id": user_id_str, "filename": f,
                            "rel_path": rel_path.replace('\\', '/'),
                            "size": size, "timestamp": os.path.getmtime(full_path)
                        })
    mirrored_files.sort(key=lambda x: x['timestamp'], reverse=True)
    return jsonify(mirrored_files)

@app.route('/api/admin/restore', methods=['POST'])
def admin_restore_file():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id'))
    rel_path = data.get('rel_path')
    
    if not user_id or not rel_path: 
        return jsonify({"message": "Missing parameters: user_id or rel_path"}), 400
    
    # Normalize paths for security check
    upload_base = os.path.realpath(app.config['UPLOAD_FOLDER'])
    shadow_base = os.path.join(upload_base, '.shadow_mirrors')
    
    # Target and Source paths
    shadow_file = os.path.realpath(os.path.join(shadow_base, user_id, rel_path))
    target_file = os.path.realpath(os.path.join(upload_base, user_id, rel_path))
    
    # Security: Ensure paths stay within their respective boundaries
    if not shadow_file.startswith(shadow_base):
        return jsonify({"message": "Security Violation: Shadow path escape detected"}), 403
    if not target_file.startswith(os.path.join(upload_base, user_id)):
        return jsonify({"message": "Security Violation: Target path escape detected"}), 403
        
    if not os.path.exists(shadow_file):
        return jsonify({"message": f"Mirror payload not found: {rel_path}"}), 404
        
    try:
        os.makedirs(os.path.dirname(target_file), exist_ok=True)
        # If target exists, remove it first to avoid shutil.move error
        if os.path.exists(target_file):
            if os.path.isdir(target_file): shutil.rmtree(target_file)
            else: os.remove(target_file)
            
        shutil.move(shadow_file, target_file)
        
        # Log restoration
        log_event(int(user_id), f"Restored file: {rel_path}")
        
        return jsonify({"message": "File successfully restored to user vault"}), 200
    except Exception as e:
        return jsonify({"message": f"Restoration Error: {str(e)}"}), 500

@app.route('/api/admin/delete_user', methods=['POST'])
def admin_delete_user():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    user_id = request.get_json(silent=True).get('user_id')
    user = User.query.get(user_id)
    if user:
        db.session.delete(user)
        db.session.commit()
        log_event(user_id, "CRITICAL: Identity and all associated data purged by Administrator")
        # Clean up files
        user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(user_id))
        shadow_folder = os.path.join(app.config['UPLOAD_FOLDER'], '.shadow_mirrors', str(user_id))
        if os.path.exists(user_folder): shutil.rmtree(user_folder)
        if os.path.exists(shadow_folder): shutil.rmtree(shadow_folder)
        return jsonify({"message": "User deleted"}), 200
    return jsonify({"message": "User not found"}), 404

@app.route('/api/admin/update_user', methods=['POST'])
def admin_update_user():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    user_id = data.get('id')
    user = User.query.get(user_id)
    if not user: return jsonify({"message": "User not found"}), 404
    
    if 'name' in data: user.name = data.get('name')
    if 'email' in data: 
        new_email = data.get('email')
        if User.query.filter(User.email == new_email, User.id != user_id).first():
            return jsonify({"message": "Email already in use"}), 400
        user.email = new_email
    if 'is_verified' in data: user.is_verified = bool(data.get('is_verified'))
    
    if 'is_locked' in data:
        new_lock_status = bool(data.get('is_locked'))
        if user.is_locked != new_lock_status:
            user.is_locked = new_lock_status
            log_event(user_id, f"Vault Access {'RESTRICTED' if new_lock_status else 'RESTORED'} by Administrator")
            notify_user_lock(user.email, new_lock_status)
    
    db.session.commit()
    log_event(user_id, "User Identity metadata updated by Administrator")
    return jsonify({"message": "User identity updated successfully"}), 200

@app.route('/api/admin/blockchain_status')
def admin_blockchain_status():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    # Ensure blockchain is synced with latest SQLite logs
    audit_ledger.sync_with_sqlite()
    is_valid = audit_ledger.is_chain_valid(audit_ledger.chain)
    return jsonify({
        "is_valid": is_valid,
        "total_blocks": len(audit_ledger.chain),
        "last_hash": audit_ledger.hash(audit_ledger.get_last_block()) if audit_ledger.chain else None
    })

@app.route('/debug/test_admin')
def debug_test_admin():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    try:
        # Test Users
        users = User.query.all()
        user_data = []
        for u in users:
            user_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(u.id))
            total_size = 0
            if os.path.exists(user_folder):
                for root, _, files in os.walk(user_folder):
                    for f in files:
                        try: total_size += os.path.getsize(os.path.join(root, f))
                        except: pass
            user_data.append({"id": u.id, "email": u.email, "is_verified": u.is_verified, "vault_size": total_size})
            
        # Test Mirrors
        shadow_base = os.path.join(app.config['UPLOAD_FOLDER'], '.shadow_mirrors')
        mirrors = []
        if os.path.exists(shadow_base):
            for user_id_str in os.listdir(shadow_base):
                user_shadow_dir = os.path.join(shadow_base, user_id_str)
                if os.path.isdir(user_shadow_dir):
                    for root, _, files in os.walk(user_shadow_dir):
                        for f in files:
                            full_path = os.path.join(root, f)
                            mirrors.append({"user_id": user_id_str, "filename": f})
                            
        # Test Blockchain
        is_valid = audit_ledger.is_chain_valid(audit_ledger.chain)
        last_block = audit_ledger.get_last_block()
        last_hash = audit_ledger.hash(last_block)
        
        return jsonify({
            "users_count": len(user_data),
            "mirrors_count": len(mirrors),
            "blockchain": {"is_valid": is_valid, "total_blocks": len(audit_ledger.chain), "last_hash": last_hash}
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/user_logs/<int:user_id>')
def admin_get_user_logs(user_id):
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    logs = Log.query.filter_by(user_id=user_id).order_by(Log.id.desc()).limit(100).all()
    
    output = []
    shadow_base = os.path.realpath(os.path.join(app.config['UPLOAD_FOLDER'], '.shadow_mirrors'))
    
    for l in logs:
        log_data = {'action': l.action, 'timestamp': l.timestamp, 'can_restore': False}
        
        if l.action.startswith("Deleted file: "):
            rel_path = l.action.replace("Deleted file: ", "")
            shadow_file = os.path.join(shadow_base, str(user_id), rel_path)
            
            if os.path.exists(shadow_file):
                log_data['can_restore'] = True
            # We keep the original action name to clearly show it was a deletion
                
        output.append(log_data)
        
    return jsonify(output)

@app.route('/api/admin/purge_mirror', methods=['POST'])
def admin_purge_mirror():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id'))
    rel_path = data.get('rel_path')
    
    if not user_id or not rel_path: return jsonify({"message": "Missing parameters"}), 400
    
    shadow_file = os.path.abspath(os.path.join(app.config['UPLOAD_FOLDER'], '.shadow_mirrors', user_id, rel_path))
    base_shadow = os.path.abspath(os.path.join(app.config['UPLOAD_FOLDER'], '.shadow_mirrors'))
    
    if not shadow_file.startswith(base_shadow) or not os.path.exists(shadow_file):
        return jsonify({"message": "Invalid mirror path"}), 400
        
    os.remove(shadow_file)
    # Optional: remove empty directories
    try:
        parent = os.path.dirname(shadow_file)
        if not os.listdir(parent) and parent != base_shadow:
            os.removedirs(parent)
    except: pass
    
    log_event(int(user_id), f"Permanently Purged Mirror: {rel_path}")
    return jsonify({"message": "Payload permanently purged from server"}), 200

@app.route('/api/admin/db_explorer')
def admin_db_explorer():
    if not session.get('is_admin'): return jsonify({"message": "Unauthorized"}), 401
    try:
        conn = sqlite3.connect(os.path.join(basedir, 'instance', 'vault.db'))
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [t[0] for t in c.fetchall() if t[0] not in ['sqlite_sequence']]
        
        db_data = {}
        for table in tables:
            c.execute(f"PRAGMA table_info({table})")
            columns = [col[1] for col in c.fetchall()]
            c.execute(f"SELECT * FROM {table}")
            rows = c.fetchall()
            db_data[table] = {"columns": columns, "rows": rows}
        conn.close()
        return jsonify(db_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
