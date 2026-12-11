/**
 * APSTIN Math Keyboard Controller
 * Draggable Floating Panel, Active Input Tracking, Cursor Position Insertion, Matrix Integration & Solver Execution
 */

(function() {
    'use strict';

    // Global Active Input Reference
    window.activeMathInput = null;
    let lastSelectionStart = null;
    let lastSelectionEnd = null;

    // Track Focused Input Elements Across the Entire Application
    function updateActiveInput(target) {
        if (!target) return;
        const isInput = target.tagName === 'INPUT' || target.tagName === 'TEXTAREA';
        const isMatrixCell = target.classList && target.classList.contains('matrix-cell');
        
        if (isInput || isMatrixCell) {
            window.activeMathInput = target;
            if (typeof target.selectionStart === 'number') {
                lastSelectionStart = target.selectionStart;
                lastSelectionEnd = target.selectionEnd;
            }
        }
    }

    // Register Global Focus & Cursor Position Event Listeners
    document.addEventListener('focusin', (e) => updateActiveInput(e.target), true);
    document.addEventListener('click', (e) => updateActiveInput(e.target), true);
    document.addEventListener('keyup', (e) => updateActiveInput(e.target), true);

    // Get Best Available Active Input Field
    function getActiveInput() {
        if (window.activeMathInput && document.body.contains(window.activeMathInput)) {
            return window.activeMathInput;
        }
        // Fallbacks
        const primaryInput = document.getElementById('math-input') ||
                             document.getElementById('hero-expression') ||
                             document.getElementById('expressionInput') ||
                             document.querySelector('.solver-input') ||
                             document.querySelector('textarea, input[type="text"]');
        if (primaryInput) {
            window.activeMathInput = primaryInput;
            return primaryInput;
        }
        return null;
    }

    document.addEventListener('DOMContentLoaded', () => {
        const kbOpenBtn = document.getElementById('mathKbOpenBtn');
        const kbCloseBtn = document.getElementById('mathKbCloseBtn');
        const kbBackdrop = document.getElementById('mathKbBackdrop');
        const kbContainer = document.getElementById('mathKbContainer');
        const kbHeader = document.getElementById('mathKbHeader');

        // Update Open/Hide Button Text
        function updateOpenBtnLabel(isOpen) {
            if (!kbOpenBtn) return;
            if (isOpen) {
                kbOpenBtn.innerHTML = '<i class="bi bi-keyboard-fill me-2 fs-5 text-primary"></i> Hide Keyboard';
                kbOpenBtn.classList.add('active');
            } else {
                kbOpenBtn.innerHTML = '<i class="bi bi-keyboard me-2 fs-5"></i> Open Math Keyboard';
                kbOpenBtn.classList.remove('active');
            }
        }

        // Strict Viewport Clamping Manager (10px Safety Margins)
        function clampKeyboardPosition() {
            if (!kbContainer || !kbBackdrop || !kbBackdrop.classList.contains('show')) return;

            const margin = 10;
            const panelWidth = kbContainer.offsetWidth || Math.min(640, window.innerWidth - (margin * 2));
            const panelHeight = kbContainer.offsetHeight || 400;

            const minLeft = margin;
            const maxLeft = Math.max(margin, window.innerWidth - panelWidth - margin);

            const minTop = margin;
            const maxTop = Math.max(margin, window.innerHeight - panelHeight - margin);

            let currentLeft = parseFloat(kbContainer.style.left);
            let currentTop = parseFloat(kbContainer.style.top);

            // Default position when first opened or unpositioned: bottom-right inside viewport
            if (isNaN(currentLeft) || isNaN(currentTop)) {
                currentLeft = maxLeft;
                currentTop = maxTop;
            }

            const clampedLeft = Math.max(minLeft, Math.min(currentLeft, maxLeft));
            const clampedTop = Math.max(minTop, Math.min(currentTop, maxTop));

            kbContainer.style.position = 'fixed';
            kbContainer.style.left = clampedLeft + 'px';
            kbContainer.style.top = clampedTop + 'px';
            kbContainer.style.right = 'auto';
            kbContainer.style.bottom = 'auto';
            kbContainer.style.transform = 'none';
        }

        // Window Resize & Orientation Change Position Recalculation
        window.addEventListener('resize', clampKeyboardPosition);
        window.addEventListener('orientationchange', clampKeyboardPosition);

        // Floating Panel Open/Close/Toggle Logic
        function openMathKeyboard() {
            if (!kbBackdrop) return;
            kbBackdrop.style.display = 'flex';
            void kbBackdrop.offsetWidth; // Trigger reflow for CSS transition
            kbBackdrop.classList.add('show');
            updateOpenBtnLabel(true);
            clampKeyboardPosition();
        }

        function closeMathKeyboard() {
            if (!kbBackdrop) return;
            kbBackdrop.classList.remove('show');
            updateOpenBtnLabel(false);

            setTimeout(() => {
                if (!kbBackdrop.classList.contains('show')) {
                    kbBackdrop.style.display = 'none';
                }
            }, 250);
        }

        function toggleMathKeyboard() {
            if (kbBackdrop && kbBackdrop.classList.contains('show')) {
                closeMathKeyboard();
            } else {
                openMathKeyboard();
            }
        }

        if (kbOpenBtn) {
            kbOpenBtn.addEventListener('click', toggleMathKeyboard);
        }
        if (kbCloseBtn) {
            kbCloseBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                closeMathKeyboard();
            });
        }

        // Close on Escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && kbBackdrop && kbBackdrop.classList.contains('show')) {
                closeMathKeyboard();
            }
        });

        // ----------------------------------------------------
        // DRAGGABLE FLOATING PANEL (POINTER EVENTS & 10px MARGIN CLAMP)
        // ----------------------------------------------------
        if (kbHeader && kbContainer) {
            let isDragging = false;
            let startPointerX = 0;
            let startPointerY = 0;
            let initialPanelLeft = 0;
            let initialPanelTop = 0;

            kbHeader.addEventListener('pointerdown', (e) => {
                // Do not trigger dragging when clicking buttons or inputs inside header
                if (e.target.closest('button, input, select, textarea, a, .kb-close-btn')) {
                    return;
                }

                isDragging = true;
                kbHeader.classList.add('dragging');

                const rect = kbContainer.getBoundingClientRect();
                startPointerX = e.clientX;
                startPointerY = e.clientY;
                initialPanelLeft = rect.left;
                initialPanelTop = rect.top;

                // Lock position styles to absolute coordinates
                kbContainer.style.position = 'fixed';
                kbContainer.style.left = rect.left + 'px';
                kbContainer.style.top = rect.top + 'px';
                kbContainer.style.right = 'auto';
                kbContainer.style.bottom = 'auto';
                kbContainer.style.transform = 'none';

                try {
                    kbHeader.setPointerCapture(e.pointerId);
                } catch(err) {}
            });

            kbHeader.addEventListener('pointermove', (e) => {
                if (!isDragging) return;

                const deltaX = e.clientX - startPointerX;
                const deltaY = e.clientY - startPointerY;

                let newLeft = initialPanelLeft + deltaX;
                let newTop = initialPanelTop + deltaY;

                // Enforce Strict 10px Viewport Margin Constraints
                const margin = 10;
                const panelWidth = kbContainer.offsetWidth || 640;
                const panelHeight = kbContainer.offsetHeight || 400;

                const minLeft = margin;
                const maxLeft = Math.max(margin, window.innerWidth - panelWidth - margin);

                const minTop = margin;
                const maxTop = Math.max(margin, window.innerHeight - panelHeight - margin);

                const boundedLeft = Math.max(minLeft, Math.min(newLeft, maxLeft));
                const boundedTop = Math.max(minTop, Math.min(newTop, maxTop));

                kbContainer.style.left = boundedLeft + 'px';
                kbContainer.style.top = boundedTop + 'px';
            });

            const stopDragging = (e) => {
                if (!isDragging) return;
                isDragging = false;
                kbHeader.classList.remove('dragging');
                try {
                    kbHeader.releasePointerCapture(e.pointerId);
                } catch(err) {}
            };

            kbHeader.addEventListener('pointerup', stopDragging);
            kbHeader.addEventListener('pointercancel', stopDragging);
        }

        // Tab Navigation Logic
        const tabBtns = document.querySelectorAll('.kb-tab-btn');
        const panels = document.querySelectorAll('.kb-panel');

        tabBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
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

        // Core Mathematical Symbol Insertion Function
        function insertSymbol(insertStr, cursorOffset = 0) {
            const input = getActiveInput();
            if (!input) return;

            const val = input.value || "";
            let start = typeof input.selectionStart === 'number' ? input.selectionStart : val.length;
            let end = typeof input.selectionEnd === 'number' ? input.selectionEnd : val.length;

            if (window.undoManager) {
                window.undoManager.saveState(val);
            }

            // Perform insertion at cursor position
            const before = val.substring(0, start);
            const after = val.substring(end);
            input.value = before + insertStr + after;

            // Calculate new cursor position
            const offsetNum = parseInt(cursorOffset, 10) || 0;
            const newPos = start + insertStr.length - offsetNum;

            // Restore focus and set selection range
            input.focus();
            if (typeof input.setSelectionRange === 'function') {
                input.setSelectionRange(newPos, newPos);
            }

            // Update tracked cursor position
            lastSelectionStart = newPos;
            lastSelectionEnd = newPos;

            // Dispatch reactive input and change events
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
        }

        // Prevent Focus Loss & Attach Click Handlers to All Keyboard Buttons
        const allKbBtns = document.querySelectorAll('.math-keyboard .math-kb-btn');
        allKbBtns.forEach(btn => {
            // Prevent button click from taking focus away from input
            btn.addEventListener('pointerdown', (e) => e.preventDefault());
            btn.addEventListener('mousedown', (e) => e.preventDefault());

            if (btn.classList.contains('kb-sys')) {
                return; // Handled separately
            }

            btn.addEventListener('click', (e) => {
                e.preventDefault();
                const insertText = btn.getAttribute('data-insert');
                const cursorOffset = btn.getAttribute('data-cursor-offset') || 0;
                if (insertText !== null && insertText !== undefined) {
                    insertSymbol(insertText, cursorOffset);
                }
            });
        });

        // System Control Buttons
        const sysBackspace = document.getElementById('kb-btn-backspace');
        const sysSpace = document.getElementById('kb-btn-space');
        const sysEnter = document.getElementById('kb-btn-enter');
        const sysClear = document.getElementById('kb-btn-clear');

        // Backspace at Cursor Position
        if (sysBackspace) {
            sysBackspace.addEventListener('click', (e) => {
                e.preventDefault();
                const input = getActiveInput();
                if (!input) return;

                const val = input.value || "";
                let start = typeof input.selectionStart === 'number' ? input.selectionStart : val.length;
                let end = typeof input.selectionEnd === 'number' ? input.selectionEnd : val.length;

                if (window.undoManager) window.undoManager.saveState(val);

                if (start === end && start > 0) {
                    input.value = val.substring(0, start - 1) + val.substring(end);
                    const newPos = start - 1;
                    input.focus();
                    if (typeof input.setSelectionRange === 'function') input.setSelectionRange(newPos, newPos);
                } else if (start !== end) {
                    input.value = val.substring(0, start) + val.substring(end);
                    input.focus();
                    if (typeof input.setSelectionRange === 'function') input.setSelectionRange(start, start);
                }

                input.dispatchEvent(new Event('input', { bubbles: true }));
                input.dispatchEvent(new Event('change', { bubbles: true }));
            });
        }

        // Space
        if (sysSpace) {
            sysSpace.addEventListener('click', (e) => {
                e.preventDefault();
                insertSymbol(' ', 0);
            });
        }

        // Enter: Execute Application Solver Function & Close Keyboard
        if (sysEnter) {
            sysEnter.addEventListener('click', (e) => {
                e.preventDefault();
                const input = getActiveInput();
                if (!input) return;

                const query = (input.value || '').trim();
                if (!query) return;

                // Close keyboard panel for seamless solve UX
                closeMathKeyboard();

                // Trigger application's primary solve action
                const form = input.closest('form');
                const solveBtn = document.getElementById('solve-btn') ||
                                 document.getElementById('hero-solve-btn') ||
                                 document.querySelector('.solver-btn') ||
                                 (form ? form.querySelector('button[type="submit"]') : null);

                if (solveBtn) {
                    solveBtn.click();
                } else if (form) {
                    form.dispatchEvent(new Event('submit', { cancelable: true }));
                } else if (typeof solveProblem === 'function') {
                    solveProblem(query, { saveHistory: true });
                }
            });
        }

        // Clear: Empty Input & Restore Cursor to Start
        if (sysClear) {
            sysClear.addEventListener('click', (e) => {
                e.preventDefault();
                const input = getActiveInput();
                if (input) {
                    if (window.undoManager) window.undoManager.saveState(input.value);
                    input.value = '';
                    input.focus();
                    if (typeof input.setSelectionRange === 'function') input.setSelectionRange(0, 0);
                    input.dispatchEvent(new Event('input', { bubbles: true }));
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                }
            });
        }
    });
})();
