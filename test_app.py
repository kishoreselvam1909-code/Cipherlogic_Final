import unittest
import os
import json
import io
import shutil
from app import app, db, User, Log, VaultFile

class CipherLogicAppTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['UPLOAD_FOLDER'] = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'Test_Storage')
        self.client = app.test_client()
        with app.app_context():
            User.query.delete()
            Log.query.delete()
            VaultFile.query.delete()
            db.session.commit()
        self.user_data = {
            'email': 'test@example.com',
            'password': 'Password123!',
            'name': 'Test User',
            'dob': '2000-01-01'
        }
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    def tearDown(self):
        with app.app_context():
            User.query.delete()
            Log.query.delete()
            VaultFile.query.delete()
            db.session.commit()
            db.session.remove()
        if os.path.exists(app.config['UPLOAD_FOLDER']):
            shutil.rmtree(app.config['UPLOAD_FOLDER'], ignore_errors=True)

    def test_register_and_login(self):
        res = self.client.post('/register', json=self.user_data)
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIn('recovery_key', data)
        self.recovery_key = data['recovery_key']
        
        res_login = self.client.post('/login', json={'email': 'test@example.com', 'password': 'Password123!'})
        self.assertEqual(res_login.status_code, 200)

    def test_recovery(self):
        res = self.client.post('/register', json=self.user_data)
        recovery_key = json.loads(res.data)['recovery_key']
        
        # Test valid recovery
        res_recover = self.client.post('/recover', json={
            'email': 'test@example.com',
            'recovery_key': recovery_key,
            'new_password': 'NewPassword123!'
        })
        self.assertEqual(res_recover.status_code, 200)
        
        # Verify new password works
        res_login = self.client.post('/login', json={'email': 'test@example.com', 'password': 'NewPassword123!'})
        self.assertEqual(res_login.status_code, 200)

    def test_file_upload_and_delete(self):
        self.client.post('/register', json=self.user_data)
        self.client.post('/login', json={'email': 'test@example.com', 'password': 'Password123!'})
        
        data = {
            'file': (io.BytesIO(b"dummy content"), 'test.txt')
        }
        res_upload = self.client.post('/upload', data=data, content_type='multipart/form-data')
        self.assertEqual(res_upload.status_code, 200)

        res_files = self.client.get('/files')
        self.assertEqual(res_files.status_code, 200)
        files = json.loads(res_files.data)
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0]['name'], 'test.txt')

        # Test download
        res_download = self.client.get('/download/test.txt')
        self.assertEqual(res_download.status_code, 200)
        self.assertEqual(res_download.data, b"dummy content")
        res_download.close()

        res_delete = self.client.delete('/delete/test.txt')
        self.assertEqual(res_delete.status_code, 200)

        # Admin Auth
        self.client.post('/admin/auth', json={'admin_key': 'CipherMaster2026!'})
        
        with app.app_context():
            user_id = User.query.filter_by(email='test@example.com').first().id
            
        res_restore = self.client.post('/api/admin/restore', json={'user_id': user_id, 'rel_path': 'test.txt'})
        self.assertEqual(res_restore.status_code, 200)

    def test_folders_and_move(self):
        self.client.post('/register', json=self.user_data)
        self.client.post('/login', json={'email': 'test@example.com', 'password': 'Password123!'})
        
        res_folder = self.client.post('/create_folder', json={'folder_name': 'MyFolder', 'path': ''})
        self.assertEqual(res_folder.status_code, 201)

        data = {'file': (io.BytesIO(b"dummy content"), 'test.txt')}
        self.client.post('/upload', data=data, content_type='multipart/form-data')

        res_move = self.client.post('/move_file', json={'source_path': 'test.txt', 'target_path': 'MyFolder'})
        self.assertEqual(res_move.status_code, 200)
        
        res_files_in_folder = self.client.get('/files?path=MyFolder')
        files = json.loads(res_files_in_folder.data)
        self.assertTrue(any(f['name'] == 'test.txt' for f in files))

    def test_admin_functions(self):
        self.client.post('/register', json=self.user_data)
        self.client.post('/admin/auth', json={'admin_key': 'CipherMaster2026!'})
        
        # Test Get Users
        res_users = self.client.get('/api/admin/users')
        self.assertEqual(res_users.status_code, 200)
        users = json.loads(res_users.data)
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]['email'], 'test@example.com')
        
        # Test Update User
        user_id = users[0]['id']
        res_update = self.client.post('/api/admin/update_user', json={'id': user_id, 'name': 'Updated Name'})
        self.assertEqual(res_update.status_code, 200)
        
        # Test User Logs
        res_logs = self.client.get(f'/api/admin/user_logs/{user_id}')
        self.assertEqual(res_logs.status_code, 200)

        # Test Delete User
        res_delete = self.client.post('/api/admin/delete_user', json={'user_id': user_id})
        self.assertEqual(res_delete.status_code, 200)
        
        res_users_after = self.client.get('/api/admin/users')
        self.assertEqual(len(json.loads(res_users_after.data)), 0)

if __name__ == '__main__':
    unittest.main()
