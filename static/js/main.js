document.addEventListener("DOMContentLoaded", function() {
    // Navbar active state highlighting
    const currentPath = window.location.pathname;
    document.querySelectorAll('.navbar-nav .nav-link').forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active', 'text-primary', 'fw-bold');
        }
    });

    // Dark Mode Toggle Logic
    const darkModeToggle = document.getElementById('darkModeToggle');
    if (darkModeToggle) {
        const savedTheme = localStorage.getItem('apstin-theme') || 'dark';
        darkModeToggle.checked = savedTheme === 'dark';
        
        darkModeToggle.addEventListener('change', (e) => {
            const newTheme = e.target.checked ? 'dark' : 'light';
            localStorage.setItem('apstin-theme', newTheme);
            document.documentElement.setAttribute('data-theme', newTheme);
            
            // Re-render plotly if on dashboard
            if (window.Plotly && document.getElementById('graph-container').getElementsByClassName('js-plotly-plot').length > 0) {
                // For a smooth experience without a full reload, we just reload the page for now
                // since a hard reload re-renders Plotly correctly. 
                window.location.reload();
            }
        });
    }
    
    // Sticky Navbar scroll effect
    window.addEventListener('scroll', () => {
        const nav = document.getElementById('mainNavbar');
        if (window.scrollY > 10) {
            nav.classList.add('shadow-sm', 'bg-opacity-90');
        } else {
            nav.classList.remove('shadow-sm', 'bg-opacity-90');
        }
    });

    // Keyboard Shortcuts
    document.addEventListener('keydown', (e) => {
        // Ctrl + Enter: Solve
        if (e.ctrlKey && e.key === 'Enter') {
            const solveBtn = document.getElementById('solve-btn');
            if(solveBtn) solveBtn.click();
        }
        // Ctrl + L: Clear Input
        if (e.ctrlKey && e.key === 'l') {
            e.preventDefault();
            const input = document.getElementById('math-input');
            if(input) { input.value = ''; input.focus(); }
        }
        // Esc: Close Dialog/Tutor
        if (e.key === 'Escape') {
            const tutor = document.getElementById('aiTutorPanel');
            if(tutor && tutor.style.display === 'flex') {
                tutor.style.display = 'none';
            }
        }
    });

    // Bind tutor pills
    document.querySelectorAll('.tutor-pill').forEach(pill => {
        pill.addEventListener('click', (e) => {
            sendTutorMessage(e.target.innerText);
        });
    });
    
    const tutorInput = document.getElementById('tutorInput');
    if(tutorInput) {
        tutorInput.addEventListener('keypress', (e) => {
            if(e.key === 'Enter') sendTutorMessage();
        });
    }
});

// Floating AI Tutor Logic
window.toggleTutor = function() {
    const panel = document.getElementById('aiTutorPanel');
    if(!panel) return;
    if(panel.style.display === 'flex') {
        panel.style.display = 'none';
    } else {
        panel.style.display = 'flex';
        document.getElementById('tutorInput').focus();
    }
};

window.sendTutorMessage = function(text) {
    const input = document.getElementById('tutorInput');
    if(!input) return;
    const msg = text || input.value.trim();
    if(!msg) return;
    
    input.value = '';
    
    const container = document.getElementById('tutorMessages');
    
    // User message
    container.innerHTML += `
        <div class="bg-secondary bg-opacity-25 text-primary p-2 rounded-3 mb-2" style="align-self: flex-end; max-width: 85%;">
            <p class="mb-0 small fw-medium">${msg}</p>
        </div>
    `;
    container.scrollTop = container.scrollHeight;
    
    // Simulated AI response
    setTimeout(() => {
        let response = "I'm currently running in offline rule-based mode. I can help you interpret the AI Insights panel on the left!";
        if(msg.toLowerCase().includes("step")) response = "Take a look at the Step-by-Step section. We typically break down the problem by first identifying the mathematical category, then applying the core formula, and simplifying.";
        if(msg.toLowerCase().includes("10")) response = "Imagine you have a puzzle. The formula is the key that unlocks it! The 'Why it applies' section explains why we chose that specific key.";
        if(msg.toLowerCase().includes("method")) response = "Check the 'Alternative Formulas' section in the AI Insights panel! Often you can use graphical methods or different coordinate systems.";
        
        container.innerHTML += `
            <div class="bg-primary bg-opacity-10 text-primary p-3 rounded-3 mb-2" style="align-self: flex-start; max-width: 85%;">
                <p class="mb-0 small">${response}</p>
            </div>
        `;
        container.scrollTop = container.scrollHeight;
    }, 600);
};

// Input Suggestions Logic
const mathSuggestions = [
    { cmd: "integrate(x)", desc: "Calculus: Indefinite integral" },
    { cmd: "factor(x^2 - 1)", desc: "Algebra: Factorize" },
    { cmd: "expand((x+1)^2)", desc: "Algebra: Expand polynomial" },
    { cmd: "solve(x^2 - 4 = 0)", desc: "Algebra: Solve equation" },
    { cmd: "limit(sin(x)/x, x, 0)", desc: "Calculus: Compute limit" },
    { cmd: "diff(x^3)", desc: "Calculus: Derivative" },
    { cmd: "Matrix([[1,2],[3,4]])", desc: "Matrices: Create matrix" },
    { cmd: "mean([1,2,3])", desc: "Statistics: Calculate mean" },
    { cmd: "gcd(14, 21)", desc: "Number Theory: Greatest common divisor" }
];

document.addEventListener("DOMContentLoaded", () => {
    const input = document.getElementById('math-input');
    if(!input) return;
    
    const suggBox = document.createElement('div');
    suggBox.className = 'list-group position-absolute w-100 shadow-lg border-0';
    suggBox.style.display = 'none';
    suggBox.style.zIndex = '1000';
    suggBox.style.top = '100%';
    suggBox.style.marginTop = '4px';
    input.parentNode.appendChild(suggBox);
    
    input.addEventListener('input', (e) => {
        const val = e.target.value.toLowerCase();
        suggBox.innerHTML = '';
        if(val.length < 2) {
            suggBox.style.display = 'none';
            return;
        }
        const matches = mathSuggestions.filter(s => s.cmd.toLowerCase().includes(val));
        if(matches.length > 0) {
            matches.forEach(match => {
                const a = document.createElement('button');
                a.className = 'list-group-item list-group-item-action bg-secondary bg-opacity-10 text-primary font-monospace py-2 border-0 border-bottom';
                a.innerHTML = `<strong>${match.cmd}</strong> <span class="text-muted small ms-2">${match.desc}</span>`;
                a.type = 'button';
                a.onclick = () => {
                    input.value = match.cmd;
                    suggBox.style.display = 'none';
                    input.focus();
                };
                suggBox.appendChild(a);
            });
            suggBox.style.display = 'block';
        } else {
            suggBox.style.display = 'none';
        }
    });
    
    document.addEventListener('click', (e) => {
        if(e.target !== input && !suggBox.contains(e.target)) {
            suggBox.style.display = 'none';
        }
    });
});

// Global Custom Confirmation Modal Utility
window.showConfirmModal = function(options = {}) {
    return new Promise((resolve) => {
        const backdrop = document.getElementById('apstinConfirmModal');
        const titleEl = document.getElementById('confirmModalTitle');
        const msgEl = document.getElementById('confirmModalMessage');
        const iconEl = document.getElementById('confirmModalIcon');
        const cancelBtn = document.getElementById('confirmModalCancelBtn');
        const confirmBtn = document.getElementById('confirmModalConfirmBtn');
        const confirmBtnText = document.getElementById('confirmModalConfirmText');
        const confirmBtnIcon = document.getElementById('confirmModalBtnIcon');

        if (!backdrop) {
            resolve(false);
            return;
        }

        const triggerElement = document.activeElement;

        titleEl.innerText = options.title || 'Are you sure?';
        msgEl.innerHTML = options.message || 'This action cannot be undone.';
        confirmBtnText.innerText = options.confirmText || 'Delete';
        
        if (options.iconClass) {
            iconEl.className = `bi ${options.iconClass} display-4`;
        } else {
            iconEl.className = 'bi bi-exclamation-triangle-fill display-4';
        }

        if (options.confirmBtnIcon) {
            confirmBtnIcon.className = `bi ${options.confirmBtnIcon} me-2`;
        } else {
            confirmBtnIcon.className = 'bi bi-trash3-fill me-2';
        }

        backdrop.style.display = 'flex';
        setTimeout(() => backdrop.classList.add('show'), 10);

        confirmBtn.focus();

        function closeModal(result) {
            backdrop.classList.remove('show');
            setTimeout(() => {
                backdrop.style.display = 'none';
                if (triggerElement && typeof triggerElement.focus === 'function') {
                    triggerElement.focus();
                }
            }, 250);
            cleanup();
            resolve(result);
        }

        function onCancel() { closeModal(false); }
        function onConfirm() { closeModal(true); }

        function onKeyDown(e) {
            if (e.key === 'Escape') {
                e.preventDefault();
                onCancel();
            }
            if (e.key === 'Tab') {
                const focusables = [cancelBtn, confirmBtn];
                const idx = focusables.indexOf(document.activeElement);
                if (e.shiftKey && idx === 0) {
                    e.preventDefault();
                    confirmBtn.focus();
                } else if (!e.shiftKey && idx === focusables.length - 1) {
                    e.preventDefault();
                    cancelBtn.focus();
                }
            }
        }

        function onBackdropClick(e) {
            if (e.target === backdrop) {
                onCancel();
            }
        }

        cancelBtn.addEventListener('click', onCancel);
        confirmBtn.addEventListener('click', onConfirm);
        backdrop.addEventListener('click', onBackdropClick);
        document.addEventListener('keydown', onKeyDown);

        function cleanup() {
            cancelBtn.removeEventListener('click', onCancel);
            confirmBtn.removeEventListener('click', onConfirm);
            backdrop.removeEventListener('click', onBackdropClick);
            document.removeEventListener('keydown', onKeyDown);
        }
    });
};

// Global Toast Notification Utility
window.showToast = function(message, type = 'success') {
    const toast = document.getElementById('apstinToast');
    const toastMsg = document.getElementById('toastMessage');
    const toastIcon = document.getElementById('toastIcon');

    if (!toast) return;

    toastMsg.innerText = message;
    if (type === 'success') {
        toastIcon.className = 'bi bi-check-circle-fill fs-5 text-success';
    } else if (type === 'danger' || type === 'error') {
        toastIcon.className = 'bi bi-x-circle-fill fs-5 text-danger';
    } else {
        toastIcon.className = 'bi bi-info-circle-fill fs-5 text-info';
    }

    toast.style.display = 'flex';
    setTimeout(() => toast.classList.add('show'), 10);

    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.style.display = 'none', 300);
    }, 3000);
};
