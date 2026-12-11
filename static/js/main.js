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
            if (typeof showToast === 'function') {
                showToast(`Theme updated to ${newTheme} mode.`, 'info');
            }
            if (window.Plotly && document.getElementById('graph-container') && document.getElementById('graph-container').getElementsByClassName('js-plotly-plot').length > 0) {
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
    });
});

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

// Global Reusable APSTIN Popup Notification System
window.showNotification = function(message, type = 'info', duration = null) {
    if (!message) return;

    // Normalize type string
    const normalizedType = String(type).toLowerCase().trim();
    let toastType = 'info';
    let iconClass = 'bi-info-circle-fill text-info';
    let defaultDuration = 4000;

    if (normalizedType === 'success') {
        toastType = 'success';
        iconClass = 'bi-check-circle-fill text-success';
        defaultDuration = 4000;
    } else if (normalizedType === 'error' || normalizedType === 'danger') {
        toastType = 'error';
        iconClass = 'bi-x-circle-fill text-danger';
        defaultDuration = 6000;
    } else if (normalizedType === 'warning') {
        toastType = 'warning';
        iconClass = 'bi-exclamation-triangle-fill text-warning';
        defaultDuration = 6000;
    } else if (normalizedType === 'info' || normalizedType === 'primary') {
        toastType = 'info';
        iconClass = 'bi-info-circle-fill text-info';
        defaultDuration = 4000;
    }

    const finalDuration = typeof duration === 'number' ? duration : defaultDuration;

    let container = document.getElementById('apstinToastContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'apstinToastContainer';
        container.className = 'apstin-toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `apstin-toast-item toast-${toastType}`;

    toast.innerHTML = `
        <div class="d-flex align-items-center gap-3 overflow-hidden flex-grow-1 me-2">
            <i class="bi ${iconClass} fs-5 flex-shrink-0"></i>
            <span class="small fw-semibold leading-snug text-break" style="color: rgba(255, 255, 255, 0.95);">${message}</span>
        </div>
        <button type="button" class="btn-close btn-close-white opacity-75 hover-opacity-100 flex-shrink-0 ms-auto" aria-label="Close"></button>
    `;

    container.appendChild(toast);

    // Trigger smooth slide-in
    requestAnimationFrame(() => {
        toast.classList.add('show');
    });

    let timer = null;
    let remaining = finalDuration;
    let start = Date.now();

    function startTimer() {
        if (remaining <= 0) return;
        start = Date.now();
        timer = setTimeout(closeToast, remaining);
    }

    function pauseTimer() {
        clearTimeout(timer);
        remaining -= Date.now() - start;
    }

    function closeToast() {
        clearTimeout(timer);
        toast.classList.remove('show');
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    }

    const closeBtn = toast.querySelector('.btn-close');
    if (closeBtn) {
        closeBtn.onclick = (e) => {
            e.stopPropagation();
            closeToast();
        };
    }

    toast.onmouseenter = pauseTimer;
    toast.onmouseleave = startTimer;

    startTimer();
};

// Global Alias for Backward Compatibility
window.showToast = function(msgOrTitle, msgOrType, typeOrDuration) {
    let message = msgOrTitle;
    let type = 'success';
    let duration = null;

    if (typeof msgOrType === 'string' && ['success', 'danger', 'error', 'warning', 'info', 'primary'].includes(msgOrType)) {
        type = msgOrType;
        if (typeof typeOrDuration === 'number') duration = typeOrDuration;
    } else if (typeof msgOrType === 'string') {
        message = msgOrType;
        if (typeof typeOrDuration === 'string') type = typeOrDuration;
    }

    window.showNotification(message, type, duration);
};
