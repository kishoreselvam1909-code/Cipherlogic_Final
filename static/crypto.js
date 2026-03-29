let currentPath = '';
let currentView = localStorage.getItem('vaultViewPref') || 'list';
let allFiles = [];

function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    const borderClass = type === 'success' ? 'border-emerald-500/50' : (type === 'error' ? 'border-rose-500/50' : 'border-indigo-500/50');
    const bgClass = type === 'success' ? 'bg-emerald-900/80' : (type === 'error' ? 'bg-rose-900/80' : 'bg-indigo-900/80');
    const iconClass = type === 'success' ? 'fa-check text-emerald-400' : (type === 'error' ? 'fa-circle-exclamation text-rose-400' : 'fa-info-circle text-indigo-400');
    toast.className = `flex items-center gap-3 px-5 py-3 rounded-xl shadow-2xl backdrop-blur-md border ${borderClass} ${bgClass} transform translate-x-full opacity-0 transition-all duration-300 z-[200]`;
    toast.innerHTML = `<div class="w-6 flex justify-center"><i class="fa-solid ${iconClass}"></i></div><span class="text-sm font-bold text-white">${message}</span>`;
    container.appendChild(toast);
    setTimeout(() => { toast.classList.remove('translate-x-full', 'opacity-0'); }, 10);
    setTimeout(() => { toast.classList.add('translate-x-full', 'opacity-0'); setTimeout(() => toast.remove(), 300); }, 5000);
}

function setView(view) {
    currentView = view;
    localStorage.setItem('vaultViewPref', view);
    
    const listBtn = document.getElementById('btn-view-list');
    const gridBtn = document.getElementById('btn-view-grid');
    
    if (listBtn && gridBtn) {
        if (view === 'list') {
            listBtn.className = "p-2 rounded-lg text-indigo-400 bg-white/5 transition";
            gridBtn.className = "p-2 rounded-lg text-slate-500 hover:text-white transition";
        } else {
            gridBtn.className = "p-2 rounded-lg text-indigo-400 bg-white/5 transition";
            listBtn.className = "p-2 rounded-lg text-slate-500 hover:text-white transition";
        }
    }
    
    const query = document.getElementById('searchInput');
    if (query && query.value.trim().length > 0) {
        filterFiles();
    } else {
        renderFileList(allFiles, false);
    }
}

// Global Search Access
async function filterFiles() {
    const query = document.getElementById('searchInput').value.trim();
    if (query.length > 0) {
        const res = await fetch(`/files?search=${encodeURIComponent(query)}`);
        const files = await res.json();
        renderFileList(files, true);
    } else {
        loadFiles();
    }
}

async function loadFiles() {
    const res = await fetch(`/files?path=${encodeURIComponent(currentPath)}`);
    allFiles = await res.json();
    renderFileList(allFiles, false);
}

function renderFileList(files, isSearchMode) {
    const list = document.getElementById('fileList');
    if (!list) return;
    list.className = (currentView === 'grid') ? "grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-6" : "flex flex-col gap-4";
    
    if (files.length === 0) {
        list.innerHTML = `<div class="col-span-full text-center text-slate-500 py-8 tracking-wide">No items found.</div>`;
        return;
    }

    const isGrid = currentView === 'grid';

    list.innerHTML = files.map(fileObj => {
        const safeName = fileObj.name.replace(/'/g, "\\'");
        const pathPrefix = isSearchMode ? (fileObj.rel_path ? fileObj.rel_path + '/' : '') : (currentPath ? currentPath + '/' : '');
        const fullPath = pathPrefix + fileObj.name;
        const safePath = fullPath.replace(/'/g, "\\'");

        if (fileObj.is_folder) {
            return `
                <div class="group relative bg-indigo-900/10 backdrop-blur-2xl border border-indigo-500/20 p-4 rounded-2xl shadow-lg hover:bg-indigo-900/20 transition-all flex ${isGrid ? 'flex-col items-center text-center justify-center h-full' : 'items-center'} gap-4 cursor-pointer" onclick="openFolder('${safeName}')">
                    <i class="fa-solid fa-folder text-indigo-400 ${isGrid ? 'text-5xl mt-2 mb-2' : 'text-2xl'}"></i>
                    <div class="flex-1 min-w-0 ${isGrid ? 'w-full px-2' : ''}">
                        <h3 class="font-bold text-indigo-200 text-sm truncate w-full">${fileObj.name}</h3>
                        ${isSearchMode ? `<div class="text-[9px] text-slate-500 truncate w-full">in ${fileObj.rel_path || 'Root'}</div>` : ''}
                    </div>
                    <div class="flex gap-2 ${isGrid ? 'mt-2 mb-1 justify-center w-full' : ''}" onclick="event.stopPropagation()">
                        <button onclick="deleteFile('${safePath}', true)" class="text-rose-400 hover:text-rose-300 p-2"><i class="fa-solid fa-trash-can"></i></button>
                    </div>
                </div>`;
        } else {
            const parts = fileObj.name.split('.');
            let ext = parts.length > 1 ? parts.pop().toLowerCase() : 'file';
            if (ext.length > 4 && ext !== 'jpeg') ext = ext.substring(0, 4); 

            let colorTheme = 'from-slate-600 to-slate-800 text-slate-100'; 
            let iconCode = 'fa-file';
            
            if (['pdf'].includes(ext)) { colorTheme = 'from-red-500 to-rose-700 text-white'; iconCode = 'fa-file-pdf'; }
            else if (['txt', 'md', 'doc', 'docx'].includes(ext)) { colorTheme = 'from-blue-500 to-indigo-700 text-white'; iconCode = 'fa-file-lines'; }
            else if (['jpg', 'jpeg', 'png', 'gif', 'svg', 'webp'].includes(ext)) { colorTheme = 'from-emerald-500 to-teal-700 text-white'; iconCode = 'fa-file-image'; }
            else if (['mp3', 'wav', 'ogg', 'm4a'].includes(ext)) { colorTheme = 'from-yellow-500 to-orange-600 text-white'; iconCode = 'fa-file-audio'; }
            else if (['mp4', 'avi', 'mkv', 'mov'].includes(ext)) { colorTheme = 'from-purple-500 to-fuchsia-700 text-white'; iconCode = 'fa-file-video'; }
            else if (['zip', 'rar', 'tar', 'gz', '7z'].includes(ext)) { colorTheme = 'from-orange-500 to-red-700 text-white'; iconCode = 'fa-file-zipper'; }
            else if (['csv', 'xls', 'xlsx'].includes(ext)) { colorTheme = 'from-emerald-600 to-green-800 text-white'; iconCode = 'fa-file-excel'; }
            else if (['py', 'js', 'html', 'css', 'json', 'ts'].includes(ext)) { colorTheme = 'from-cyan-500 to-blue-700 text-white'; iconCode = 'fa-file-code'; }

            const iconBox = `
                <div class="relative shrink-0 flex flex-col items-center justify-center ${isGrid ? 'w-16 h-20 mt-1 mb-2' : 'w-12 h-14'} bg-gradient-to-br ${colorTheme} rounded-lg shadow-xl shadow-black/20 border border-white/20 group-hover:scale-105 transition-transform duration-300">
                    <div class="absolute top-0 right-0 w-4 h-4 bg-white/20 rounded-bl-lg backdrop-blur-sm border-l border-b border-white/20"></div>
                    <i class="fa-solid ${iconCode} ${isGrid ? 'text-[22px] mb-1.5' : 'text-sm mb-0.5'} opacity-90 drop-shadow-md"></i>
                    <span class="${isGrid ? 'text-[10px]' : 'text-[8px]'} font-black uppercase tracking-widest bg-black/40 px-1.5 py-0.5 rounded w-11/12 text-center truncate shadow-inner text-white">${ext}</span>
                </div>
            `;

            return `
                <div class="group relative bg-white/5 backdrop-blur-2xl border border-white/10 p-4 rounded-2xl shadow-lg hover:bg-white/10 transition-all flex ${isGrid ? 'flex-col items-center text-center justify-center h-full' : 'items-center'} gap-4">
                    ${iconBox}
                    <div class="flex-1 min-w-0 ${isGrid ? 'w-full px-2' : ''}">
                        <h3 class="font-bold text-slate-100 text-sm truncate w-full" title="${fileObj.name}">${fileObj.name}</h3>
                        <div class="flex ${isGrid ? 'justify-center' : 'items-center'} gap-2 w-full mt-1">
                            <span class="text-[9px] text-slate-500 font-mono uppercase">AES-256</span>
                            ${isSearchMode ? `<span class="text-[9px] text-indigo-400/70 truncate">in ${fileObj.rel_path || 'Root'}</span>` : ''}
                        </div>
                    </div>
                    <div class="flex items-center justify-center gap-1.5 ${isGrid ? 'w-full mt-3 flex-wrap' : ''}">
                        <button onclick="previewFile('${safePath}')" class="bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-300 p-2.5 rounded-lg text-xs transition-all w-8 h-8 flex items-center justify-center" title="Preview"><i class="fa-solid fa-eye"></i></button>
                        <button onclick="openMoveModal('${safePath}')" class="bg-slate-500/10 hover:bg-slate-500/20 text-slate-300 p-2.5 rounded-lg text-xs transition-all w-8 h-8 flex items-center justify-center" title="Move"><i class="fa-solid fa-arrows-up-down-left-right"></i></button>
                        <button onclick="downloadAndDecrypt('${safePath}')" class="bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-300 p-2.5 rounded-lg text-xs transition-all w-8 h-8 flex items-center justify-center" title="Download"><i class="fa-solid fa-download"></i></button>
                        <button onclick="deleteFile('${safePath}', false)" class="bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 p-2.5 rounded-lg text-xs transition-all w-8 h-8 flex items-center justify-center" title="Delete"><i class="fa-solid fa-trash"></i></button>
                    </div>
                </div>`;
        }
    }).join('');
}

function openFolder(folderName) {
    currentPath = currentPath ? `${currentPath}/${folderName}` : folderName;
    updateBreadcrumb(); loadFiles(); loadFolderDropdown();
}

function updateBreadcrumb() {
    const bc = document.getElementById('breadcrumb');
    if (bc) bc.innerText = currentPath ? `/ ${currentPath}` : '/';
    
    const backBtn = document.getElementById('backBtn');
    if (backBtn) {
        if (currentPath) backBtn.classList.remove('hidden');
        else backBtn.classList.add('hidden');
    }
}

function goBack() {
    if (!currentPath) return;
    const parts = currentPath.split('/');
    parts.pop();
    currentPath = parts.join('/');
    updateBreadcrumb();
    loadFiles();
    loadFolderDropdown();
}

async function createFolder() {
    const input = document.getElementById('newFolderName');
    const name = input.value.trim();
    if (!name) return;
    const res = await fetch('/create_folder', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ folder_name: name, path: currentPath }) });
    if (res.ok) { input.value = ''; loadFiles(); loadFolderDropdown(); showToast("Folder created"); }
}

async function deleteFile(path, isFolder) {
    const confirmed = await CipherModal.confirm(`Are you sure you want to delete this ${isFolder ? 'folder' : 'file'}?`, "Confirm Deletion");
    if (!confirmed) return;
    const res = await fetch(`/delete/${encodeURIComponent(path)}`, { method: 'DELETE' });
    if (res.ok) { showToast("Deleted successfully"); loadFiles(); loadFolderDropdown(); }
}

let movePath = '';
async function openMoveModal(path) {
    movePath = path;
    document.getElementById('moveItemName').textContent = path;
    const res = await fetch('/folders');
    const folders = await res.json();
    const select = document.getElementById('moveFolderSelect');
    select.innerHTML = '<option value="">/ (Root)</option>';
    folders.forEach(f => { select.innerHTML += `<option value="${f}">/ ${f}</option>`; });
    document.getElementById('moveModal').classList.remove('hidden');
}

function closeMoveModal() { document.getElementById('moveModal').classList.add('hidden'); }

async function submitMove() {
    const target = document.getElementById('moveFolderSelect').value;
    const res = await fetch('/move_file', { 
        method: 'POST', 
        headers: { 'Content-Type': 'application/json' }, 
        body: JSON.stringify({ source_path: movePath, target_path: target }) 
    });
    if (res.ok) { closeMoveModal(); loadFiles(); loadFolderDropdown(); showToast("Moved successfully"); }
}

async function previewFile(path) {
    const modal = document.getElementById('previewModal');
    const content = document.getElementById('previewContent');
    const title = document.getElementById('previewTitle');
    
    title.textContent = path.split('/').pop();
    content.innerHTML = '<div class="text-indigo-400 animate-pulse">Waiting for decryption key...</div>';
    modal.classList.remove('hidden');

    try {
        const password = await CipherModal.prompt("Enter vault key to decrypt preview:", "Security Check", "password");
        if (!password) { closePreview(); return; }

        content.innerHTML = '<div class="text-indigo-400 animate-pulse">Decrypting...</div>';

        const res = await fetch(`/download/${encodeURIComponent(path)}`);
        const blob = await res.blob();
        const arrayBuf = await blob.arrayBuffer();
        const iv = new Uint8Array(arrayBuf.slice(0, 12));
        const ciphertext = arrayBuf.slice(12);

        const enc = new TextEncoder();
        const keyMaterial = await window.crypto.subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveKey']);
        const key = await window.crypto.subtle.deriveKey({ name: 'PBKDF2', salt: enc.encode('unique-vault-salt'), iterations: 1000, hash: 'SHA-256' }, keyMaterial, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
        const decrypted = await window.crypto.subtle.decrypt({ name: 'AES-GCM', iv: iv }, key, ciphertext);

        const ext = path.split('.').pop().toLowerCase();
        if (['jpg', 'jpeg', 'png', 'gif', 'svg', 'webp'].includes(ext)) {
            const url = URL.createObjectURL(new Blob([decrypted]));
            content.innerHTML = `<img src="${url}" class="max-w-full max-h-full object-contain rounded-lg shadow-2xl border border-white/5 animate-scale-up">`;
        } else {
            const text = new TextDecoder().decode(decrypted);
            content.innerHTML = `<pre class="text-xs text-slate-300 w-full p-6 bg-black/40 rounded-2xl overflow-auto leading-relaxed border border-white/5 animate-scale-up">${text.replace(/</g, '&lt;')}</pre>`;
        }
    } catch (e) { content.innerHTML = '<div class="text-rose-500 font-bold p-4 bg-rose-500/10 rounded-xl border border-rose-500/20">Access Denied: Incorrect decryption key.</div>'; }
}

function closePreview() { document.getElementById('previewModal').classList.add('hidden'); }

async function downloadAndDecrypt(path) {
    try {
        const password = await CipherModal.prompt("Enter vault key to download:", "Security Check", "password");
        if (!password) return;

        const res = await fetch(`/download/${encodeURIComponent(path)}`);
        const arrayBuf = await (await res.blob()).arrayBuffer();
        const iv = new Uint8Array(arrayBuf.slice(0, 12));
        const ciphertext = arrayBuf.slice(12);

        const enc = new TextEncoder();
        const keyMaterial = await window.crypto.subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveKey']);
        const key = await window.crypto.subtle.deriveKey({ name: 'PBKDF2', salt: enc.encode('unique-vault-salt'), iterations: 1000, hash: 'SHA-256' }, keyMaterial, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
        const decrypted = await window.crypto.subtle.decrypt({ name: 'AES-GCM', iv: iv }, key, ciphertext);
        
        const a = document.createElement('a'); 
        a.href = URL.createObjectURL(new Blob([decrypted])); 
        a.download = path.split('/').pop(); 
        a.click();
        showToast("File decrypted and downloaded");
    } catch (e) { CipherModal.alert("Failed to decrypt file. Please check your key.", "Decryption Error"); }
}

async function loadFolderDropdown() {
    const res = await fetch('/folders');
    const folders = await res.json();
    const select = document.getElementById('uploadFolder');
    if (!select) return;
    
    let options = '<option value="">/ (Root)</option>';
    folders.forEach(f => {
        const selected = (f === currentPath) ? 'selected' : '';
        options += `<option value="${f}" ${selected}>/ ${f}</option>`;
    });
    select.innerHTML = options;
}

async function encryptAndUpload() {
    const fileInput = document.getElementById('fileInput');
    const password = document.getElementById('encryptPass').value;
    const file = fileInput.files[0];
    
    if (!file) {
        CipherModal.alert("Please select a file to encrypt and upload.", "No File Selected");
        return;
    }
    if (!password) {
        CipherModal.alert("A vault encryption key is required to secure your file.", "Key Required");
        return;
    }
    
    const loader = CipherModal.loading("Processing AES-256 encryption. This may take a moment for large files...", "Securing File");

    try {
        const enc = new TextEncoder();
        const iv = window.crypto.getRandomValues(new Uint8Array(12));
        const keyMaterial = await window.crypto.subtle.importKey("raw", enc.encode(password), "PBKDF2", false, ["deriveKey"]);
        const key = await window.crypto.subtle.deriveKey({ name: "PBKDF2", salt: enc.encode("unique-vault-salt"), iterations: 1000, hash: "SHA-256" }, keyMaterial, { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
        const encrypted = await window.crypto.subtle.encrypt({ name: "AES-GCM", iv: iv }, key, await file.arrayBuffer());
        const formData = new FormData();
        formData.append('file', new Blob([iv, encrypted]), file.name);
        formData.append('path', document.getElementById('uploadFolder').value);
        const res = await fetch('/upload', { method: 'POST', body: formData });
        
        if (loader) loader.remove();

        if (res.ok) { 
            showToast("Vault entry created successfully!"); 
            loadFiles(); 
            fileInput.value = ''; 
            document.getElementById('encryptPass').value = ''; 
        } else {
            const errData = await res.json().catch(() => ({}));
            CipherModal.alert(errData.message || "An unexpected error occurred during upload. Please check file and try again.", "Upload Failed");
        }
    } catch (e) {
        if (loader) loader.remove();
        CipherModal.alert("A network or encryption error prevented the upload: " + e.message, "Encryption/Upload Error");
    }
}

function init() { 
    setView(currentView);
    loadFolderDropdown(); 
    loadFiles(); 
}
document.addEventListener('DOMContentLoaded', init);
