/**
 * CipherLogic Session Manager
 * Handles auto-logout timer and settings
 */

(function() {
    let timerInterval;
    // Get the base timeout (default 60 mins)
    const baseTimeout = parseInt(localStorage.getItem('sessionTimeout')) || 3600;
    
    // Check if we have an active countdown from a previous page/tab in the same session
    let timeLeft = parseInt(localStorage.getItem('sessionTimeLeft'));
    
    // If no active countdown exists, use the base timeout
    if (isNaN(timeLeft)) {
        timeLeft = baseTimeout;
    }

    let timerDisabled = localStorage.getItem('sessionTimerDisabled') === 'true';

    function updateTimerUI() {
        const display = document.getElementById('sessionTimer');
        if (!display) return;

        if (timerDisabled) {
            display.textContent = "Unlimited";
            display.classList.remove('text-rose-500', 'animate-pulse');
            return;
        }

        const hrs = Math.floor(timeLeft / 3600);
        const mins = Math.floor((timeLeft % 3600) / 60);
        const secs = timeLeft % 60;

        display.textContent = `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
        
        if (timeLeft <= 300) {
            display.classList.add('text-rose-500', 'animate-pulse');
        } else {
            display.classList.remove('text-rose-500', 'animate-pulse');
        }
    }

    function startTimer() {
        if (timerInterval) clearInterval(timerInterval);
        if (timerDisabled) return; // Don't start if disabled
        
        timerInterval = setInterval(() => {
            timeLeft--;
            localStorage.setItem('sessionTimeLeft', timeLeft);
            updateTimerUI();

            if (timeLeft <= 0) {
                clearInterval(timerInterval);
                localStorage.removeItem('sessionTimeLeft'); // Reset for next login
                window.location.href = '/logout';
            }
        }, 1000);
    }

    window.updateSessionTimeout = async function(minutes) {
        try {
            const res = await fetch('/api/settings/timeout', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ minutes })
            });
            if (res.ok) {
                timeLeft = minutes * 60;
                localStorage.setItem('sessionTimeLeft', timeLeft);
                updateTimerUI();
                if (!timerDisabled) startTimer();
                return true;
            }
        } catch (e) { console.error(e); }
        return false;
    };

    window.togglePersistence = function() {
        const checkbox = document.getElementById('persistenceToggle');
        timerDisabled = checkbox.checked;
        localStorage.setItem('sessionTimerDisabled', timerDisabled);
        
        if (timerDisabled) {
            if (timerInterval) clearInterval(timerInterval);
        } else {
            startTimer();
        }
        updateTimerUI();
    };

    document.addEventListener('DOMContentLoaded', () => {
        const checkbox = document.getElementById('persistenceToggle');
        if (checkbox) checkbox.checked = timerDisabled;

        const savedLeft = localStorage.getItem('sessionTimeLeft');
        if (savedLeft) timeLeft = parseInt(savedLeft);
        
        updateTimerUI();
        startTimer();
    });
})();
