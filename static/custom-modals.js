/**
 * CipherLogic Custom Theme Modals
 * Replaces standard browser alerts/prompts with glassmorphism UI
 */

const CipherModal = {
    createBase(content) {
        const overlay = document.createElement('div');
        overlay.className = "fixed inset-0 z-[400] flex items-center justify-center p-6 bg-black/60 backdrop-blur-sm animate-fade-in";
        overlay.id = "cipher-modal-overlay";
        
        const card = document.createElement('div');
        card.className = "glass max-w-sm w-full rounded-[2rem] p-8 shadow-2xl border border-white/10 animate-scale-up";
        card.innerHTML = content;
        
        overlay.appendChild(card);
        document.body.appendChild(overlay);
        return overlay;
    },

    close() {
        const overlay = document.getElementById('cipher-modal-overlay');
        if (overlay) {
            overlay.classList.replace('animate-fade-in', 'animate-fade-out');
            overlay.querySelector('.glass').classList.replace('animate-scale-up', 'animate-scale-down');
            setTimeout(() => overlay.remove(), 200);
        }
    },

    alert(message, title = "Notification") {
        return new Promise((resolve) => {
            const content = `
                <h3 class="text-xl font-bold text-white mb-2">${title}</h3>
                <p class="text-sm text-slate-400 mb-8 leading-relaxed">${message}</p>
                <button id="modal-ok" class="w-full bg-indigo-600 hover:bg-indigo-500 py-3.5 rounded-2xl font-bold text-sm transition-all shadow-lg shadow-indigo-500/20 active:scale-95 text-white">Continue</button>
            `;
            const overlay = this.createBase(content);
            document.getElementById('modal-ok').onclick = () => {
                this.close();
                resolve();
            };
        });
    },

    confirm(message, title = "Are you sure?") {
        return new Promise((resolve) => {
            const content = `
                <h3 class="text-xl font-bold text-white mb-2">${title}</h3>
                <p class="text-sm text-slate-400 mb-8 leading-relaxed">${message}</p>
                <div class="flex gap-3">
                    <button id="modal-cancel" class="flex-1 py-3.5 rounded-2xl font-bold text-xs text-slate-400 hover:bg-white/5 transition text-white">Cancel</button>
                    <button id="modal-confirm" class="flex-1 bg-rose-600 hover:bg-rose-500 py-3.5 rounded-2xl font-bold text-xs shadow-lg shadow-rose-500/20 transition text-white">Confirm</button>
                </div>
            `;
            const overlay = this.createBase(content);
            document.getElementById('modal-cancel').onclick = () => { this.close(); resolve(false); };
            document.getElementById('modal-confirm').onclick = () => { this.close(); resolve(true); };
        });
    },

    loading(message, title = "Processing Security Check") {
        const content = `
            <div class="flex flex-col items-center justify-center p-4 text-center">
                <div class="w-12 h-12 border-4 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin mb-6 mx-auto"></div>
                <h3 class="text-xl font-bold text-white mb-2">${title}</h3>
                <p class="text-xs text-indigo-300 animate-pulse font-mono flex items-center justify-center gap-2"><i class="fa-solid fa-lock"></i> ${message}</p>
            </div>
        `;
        return this.createBase(content);
    },

    prompt(message, title = "Input Required", type = "text") {
        return new Promise((resolve) => {
            const content = `
                <h3 class="text-xl font-bold text-white mb-2">${title}</h3>
                <p class="text-xs text-slate-500 mb-4">${message}</p>
                <input id="modal-input" type="${type}" class="w-full bg-black/30 border border-white/10 rounded-2xl px-5 py-4 outline-none focus:ring-2 focus:ring-indigo-500/50 transition-all text-white mb-6" autofocus>
                <div class="flex gap-3">
                    <button id="modal-cancel" class="flex-1 py-3.5 rounded-2xl font-bold text-xs text-slate-400 hover:bg-white/5 transition text-white">Cancel</button>
                    <button id="modal-submit" class="flex-1 bg-indigo-600 hover:bg-indigo-500 py-3.5 rounded-2xl font-bold text-xs shadow-lg shadow-indigo-500/20 transition text-white">Submit</button>
                </div>
            `;
            const overlay = this.createBase(content);
            const input = document.getElementById('modal-input');
            input.focus();
            
            input.onkeydown = (e) => { if(e.key === 'Enter') document.getElementById('modal-submit').click(); };
            document.getElementById('modal-cancel').onclick = () => { this.close(); resolve(null); };
            document.getElementById('modal-submit').onclick = () => {
                const val = input.value;
                this.close();
                resolve(val);
            };
        });
    }
};

// Add Animation Styles
const style = document.createElement('style');
style.textContent = `
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes fadeOut { from { opacity: 1; } to { opacity: 0; } }
    @keyframes scaleUp { from { opacity: 0; transform: scale(0.9); } to { opacity: 1; transform: scale(1); } }
    @keyframes scaleDown { from { opacity: 1; transform: scale(1); } to { opacity: 0; transform: scale(0.9); } }
    .animate-fade-in { animation: fadeIn 0.2s ease-out forwards; }
    .animate-fade-out { animation: fadeOut 0.2s ease-in forwards; }
    .animate-scale-up { animation: scaleUp 0.3s cubic-bezier(0.34, 1.56, 0.64, 1) forwards; }
    .animate-scale-down { animation: scaleDown 0.2s ease-in forwards; }
`;
document.head.appendChild(style);
