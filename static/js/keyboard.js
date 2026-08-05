document.addEventListener('DOMContentLoaded', () => {
    // Keyboard Modal Elements
    const kbOpenBtn = document.getElementById('mathKbOpenBtn');
    const kbCloseBtn = document.getElementById('mathKbCloseBtn');
    const kbBackdrop = document.getElementById('mathKbBackdrop');
    
    // Modal Open/Close Logic
    function openMathKeyboard() {
        if (!kbBackdrop) return;
        kbBackdrop.style.display = 'flex';
        // Trigger reflow to ensure CSS transition runs
        void kbBackdrop.offsetWidth;
        kbBackdrop.classList.add('show');
        document.body.style.overflow = 'hidden'; // Prevent background scrolling
    }
    
    function closeMathKeyboard() {
        if (!kbBackdrop) return;
        kbBackdrop.classList.remove('show');
        document.body.style.overflow = '';
        
        // Wait for animation to finish before hiding
        setTimeout(() => {
            if (!kbBackdrop.classList.contains('show')) {
                kbBackdrop.style.display = 'none';
            }
        }, 250);
    }
    
    if (kbOpenBtn) {
        kbOpenBtn.addEventListener('click', openMathKeyboard);
    }
    if (kbCloseBtn) {
        kbCloseBtn.addEventListener('click', closeMathKeyboard);
    }
    
    // Close on Backdrop Click
    if (kbBackdrop) {
        kbBackdrop.addEventListener('click', (e) => {
            if (e.target === kbBackdrop) {
                closeMathKeyboard();
            }
        });
    }
    
    // Close on Escape Key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && kbBackdrop && kbBackdrop.classList.contains('show')) {
            closeMathKeyboard();
        }
    });

    // Tab Navigation Logic
    const tabBtns = document.querySelectorAll('.kb-tab-btn');
    const panels = document.querySelectorAll('.kb-panel');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const targetTab = btn.getAttribute('data-tab');
            
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            panels.forEach(panel => {
                panel.classList.remove('active');
                if (panel.id === `kb-panel-${targetTab}`) {
                    panel.classList.add('active');
                }
            });
        });
    });

    // Frequently Used Logic
    const FREQ_USED_KEY = 'apstin-math-kb-freq';
    const MAX_FREQ = 8;
    
    function getFreqUsed() {
        try {
            return JSON.parse(localStorage.getItem(FREQ_USED_KEY)) || [];
        } catch(e) {
            return [];
        }
    }
    
    function saveFreqUsed(symbol, insertText, cursorOffset) {
        let current = getFreqUsed();
        
        // Remove if exists
        const existingIdx = current.findIndex(item => item.insert === insertText);
        if (existingIdx !== -1) {
            current.splice(existingIdx, 1);
        }
        
        // Add to front
        current.unshift({
            display: symbol,
            insert: insertText,
            offset: cursorOffset
        });
        
        // Trim to max
        if (current.length > MAX_FREQ) {
            current = current.slice(0, MAX_FREQ);
        }
        
        localStorage.setItem(FREQ_USED_KEY, JSON.stringify(current));
        renderFreqUsed();
    }
    
    function renderFreqUsed() {
        const container = document.getElementById('mathKbFreqUsed');
        if (!container) return;
        
        const current = getFreqUsed();
        
        if (current.length === 0) {
            container.innerHTML = '<span class="text-muted small fst-italic">No recent symbols.</span>';
            return;
        }
        
        container.innerHTML = '';
        current.forEach(item => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'math-kb-btn kb-func';
            btn.innerHTML = item.display;
            
            // Reattach standard event listener logic inline
            btn.addEventListener('click', () => {
                insertSymbol(item.insert, item.offset || 0, item.display);
            });
            
            container.appendChild(btn);
        });
    }

    // Single Logic Handler for Symbol Insertion
    function insertSymbol(insertStr, cursorOffset = 0, displayStr = "") {
        const input = document.getElementById('expressionInput');
        if (!input) return;
        
        // Store frequent
        saveFreqUsed(displayStr || insertStr, insertStr, cursorOffset);

        const start = input.selectionStart;
        const end = input.selectionEnd;
        const text = input.value;
        
        // Store undo state (if undoManager exists)
        if (window.undoManager) {
            window.undoManager.saveState(text);
        }

        // Standard Insertion
        const before = text.substring(0, start);
        const after = text.substring(end, text.length);
        input.value = before + insertStr + after;

        // Position Cursor
        const newPos = start + insertStr.length - parseInt(cursorOffset);
        input.setSelectionRange(newPos, newPos);
        input.focus();
    }

    // Attach Insert Events to All Buttons (excluding freq and sys buttons)
    const kbButtons = document.querySelectorAll('.math-keyboard .math-kb-btn:not(.kb-sys)');
    kbButtons.forEach(btn => {
        // Skip dynamically created freq buttons to avoid double-binding
        if(btn.parentElement.id === 'mathKbFreqUsed') return;
        
        btn.addEventListener('click', (e) => {
            const insertText = btn.getAttribute('data-insert');
            const cursorOffset = btn.getAttribute('data-cursor-offset') || 0;
            if (insertText) {
                insertSymbol(insertText, cursorOffset, btn.innerHTML);
            }
        });
    });

    // System Button Logic
    const sysBackspace = document.getElementById('kb-btn-backspace');
    const sysSpace = document.getElementById('kb-btn-space');
    const sysEnter = document.getElementById('kb-btn-enter');
    const sysClear = document.getElementById('kb-btn-clear');
    const sysUndo = document.getElementById('kb-btn-undo');
    const sysRedo = document.getElementById('kb-btn-redo');

    const input = document.getElementById('expressionInput');

    if (sysBackspace && input) {
        sysBackspace.addEventListener('click', () => {
            const start = input.selectionStart;
            const end = input.selectionEnd;
            const text = input.value;
            
            if (window.undoManager) window.undoManager.saveState(text);

            if (start === end && start > 0) {
                input.value = text.substring(0, start - 1) + text.substring(end);
                input.setSelectionRange(start - 1, start - 1);
            } else if (start !== end) {
                input.value = text.substring(0, start) + text.substring(end);
                input.setSelectionRange(start, start);
            }
            input.focus();
        });
    }

    if (sysSpace && input) {
        sysSpace.addEventListener('click', () => {
            insertSymbol(' ', 0, 'Space');
        });
    }

    if (sysEnter && input) {
        sysEnter.addEventListener('click', () => {
            const form = input.closest('form');
            if (form) {
                form.dispatchEvent(new Event('submit', { cancelable: true }));
            }
        });
    }

    if (sysClear && input) {
        sysClear.addEventListener('click', () => {
            if (window.undoManager) window.undoManager.saveState(input.value);
            input.value = '';
            input.focus();
        });
    }

    if (sysUndo && window.undoManager) {
        sysUndo.addEventListener('click', () => window.undoManager.undo(input));
    }
    
    if (sysRedo && window.undoManager) {
        sysRedo.addEventListener('click', () => window.undoManager.redo(input));
    }

    // Initial render for freq used
    renderFreqUsed();
});
