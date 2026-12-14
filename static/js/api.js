async function animateLoadingSteps() {
    const steps = [
        "Detecting Mathematical Category...",
        "Parsing Expression...",
        "Solving Problem...",
        "Generating Step-by-Step Explanation...",
        "Plotting Graph...",
        "Complete"
    ];
    const el = document.getElementById('loading-step');
    for (let i=0; i<steps.length; i++) {
        const spinner = document.getElementById('loading-spinner');
        if (!spinner || spinner.style.display === 'none') break;
        if(el) el.innerText = steps[i];
        await new Promise(r => setTimeout(r, 150));
    }
}

async function solveProblem(query, options = {}) {
    const saveHistory = options.saveHistory === true;
    const loadingSpinner = document.getElementById('loading-spinner');
    const solutionContainer = document.getElementById('solution-container');
    const errorBox = document.getElementById('error-box');
    const graphContainer = document.getElementById('graph-container');
    
    if(!query) return;

    // UI Reset
    solutionContainer.style.display = 'none';
    errorBox.style.display = 'none';
    loadingSpinner.style.display = 'block';
    
    // Reset loading text
    const el = document.getElementById('loading-step');
    if(el) el.innerText = "Analyzing Expression...";

    if(graphContainer) {
        // Dim the graph container slightly to indicate loading state instead of destroying the node
        graphContainer.style.opacity = '0.5';
    }

    try {
        const fetchPromise = fetch('/api/solve', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                query: query,
                save_history: saveHistory
            })
        });

        // Start animation loop concurrently
        animateLoadingSteps();

        // Enforce a minimum delay for the animation to feel premium (~800ms)
        const [response] = await Promise.all([fetchPromise, new Promise(r => setTimeout(r, 800))]);

        const data = await response.json();
        loadingSpinner.style.display = 'none';

        if (response.ok) {
            renderSolution(data);
        } else {
            const errText = data.error || "Invalid mathematical expression.";
            showError(errText);
            if (typeof showToast === 'function') showToast(errText, "error");
        }
    } catch (error) {
        loadingSpinner.style.display = 'none';
        const netErr = "Network error. Could not connect to server.";
        showError(netErr);
        if (typeof showToast === 'function') showToast(netErr, "error");
    }
}

function formatMatrixExpressionJS(str) {
    if (!str) return "";
    let s = String(str).trim();

    const matrixRegex = /(?:Matrix\s*\(\s*)?(\[\s*\[[\s\S]*?\]\s*\])(?:\s*\))?/g;
    s = s.replace(matrixRegex, function(match, innerGroup) {
        try {
            let jsonStr = innerGroup.replace(/'/g, '"');
            let arr = JSON.parse(jsonStr);
            if (Array.isArray(arr) && Array.isArray(arr[0])) {
                let rows = arr.map(row => row.join(' & ')).join(' \\\\ ');
                return '\\begin{bmatrix} ' + rows + ' \\end{bmatrix}';
            }
        } catch(e) {}
        return match;
    });

    s = s.replace(/\s*\*\s*/g, ' \\times ');
    s = s.replace(/\s*\+\s*/g, ' + ');
    s = s.replace(/\s*-\s*/g, ' - ');
    s = s.replace(/\s*=\s*/g, ' = ');

    return s;
}

function renderSolution(data) {
    window.currentSolutionData = data;
    window.currentHistoryId = data.history_id || null;
    document.getElementById('solution-container').style.display = 'block';
    
    document.getElementById('sol-category').innerText = data.category;

    let probLatex = formatMatrixExpressionJS(data.problem);
    let ansLatex = formatMatrixExpressionJS(data.answer);

    const probEl = document.getElementById('sol-problem');
    probEl.innerHTML = `\\[${probLatex}\\]`;
    probEl.setAttribute('data-raw', data.problem || '');

    const ansEl = document.getElementById('sol-answer');
    ansEl.innerHTML = `\\[${ansLatex}\\]`;
    ansEl.setAttribute('data-raw', data.answer || '');

    const solTimeEl = document.getElementById('sol-time');
    if (solTimeEl) solTimeEl.innerText = data.execution_time_ms;
    
    // AI Explanation Mapping
    if (data.ai_explanation) {
        document.getElementById('ai-formula').innerText = data.ai_explanation.formula_used || 'N/A';
        document.getElementById('ai-why').innerText = data.ai_explanation.why_it_applies || 'N/A';
        document.getElementById('ai-alt').innerText = data.ai_explanation.alternative_formulas || 'N/A';
        document.getElementById('ai-props').innerText = data.ai_explanation.mathematical_properties || 'N/A';
        document.getElementById('ai-practical').innerText = data.ai_explanation.practical_applications || 'N/A';
        document.getElementById('ai-expl').innerText = data.ai_explanation.formula_explanation || 'N/A';
    }
    
    const stepsHtml = data.steps.map((step, idx) => {
        let exprLatex = formatMatrixExpressionJS(step.expression || step.math || "");
        let rawExpr = step.expression || step.math || "";
        let safeRaw = String(rawExpr).replace(/"/g, '&quot;');
        return `
        <div class="step-card slide-up" style="animation-delay: ${idx * 0.1}s;">
            <h6 class="fw-bold text-primary mb-2 d-flex align-items-center">
                <span class="badge bg-primary text-white me-2 shadow-sm">Step ${step.step_number || (idx + 1)}</span>
                ${step.title}
            </h6>
            <p class="text-muted small mb-2 ms-1 border-start border-primary border-2 ps-3 py-1 bg-light-subtle rounded-end">${step.explanation || step.description || ""}</p>
            <div class="math-display ms-1 mt-2 bg-light-subtle rounded p-3 border shadow-sm" data-raw="${safeRaw}">\\[${exprLatex}\\]</div>
        </div>
    `;
    }).join('');
    
    document.getElementById('sol-steps').innerHTML = stepsHtml;

    if (window.MathJax && window.MathJax.typesetPromise) {
        if (window.MathJax.typesetClear) {
            try { window.MathJax.typesetClear(); } catch(e){}
        }
        window.MathJax.typesetPromise().catch(err => console.warn("MathJax typeset info:", err));
    }

    // Graph using Plotly
    const graphContainer = document.getElementById('graph-container');
    if (data.graph_data) {
        try {
            const figure = JSON.parse(data.graph_data);
            
            // Adjust plot template & trace palette based on centralized CSS design tokens
            const currentTheme = document.documentElement.getAttribute('data-theme');
            const styles = getComputedStyle(document.documentElement);
            const paperBg = styles.getPropertyValue('--bg-primary').trim() || (currentTheme === 'dark' ? '#0D1520' : '#F6F8F5');
            const plotBg = styles.getPropertyValue('--bg-secondary').trim() || (currentTheme === 'dark' ? '#142030' : '#EDF3EE');
            const cardBg = styles.getPropertyValue('--bg-card').trim() || (currentTheme === 'dark' ? '#19283B' : '#FFFFFF');
            const textPrimary = styles.getPropertyValue('--text-primary').trim() || (currentTheme === 'dark' ? '#F1F5FA' : '#1D1E18');
            const textSecondary = styles.getPropertyValue('--text-secondary').trim() || (currentTheme === 'dark' ? '#B9C7DC' : '#4B5246');
            const borderColor = styles.getPropertyValue('--border').trim() || (currentTheme === 'dark' ? '#2C435E' : '#C7D8CD');
            const accentColor = styles.getPropertyValue('--accent').trim() || (currentTheme === 'dark' ? '#7389AE' : '#6B8F71');

            const tracePalette = currentTheme === 'dark'
                ? ['#7389AE', '#A7BEE2', '#6CC08E', '#E3C083', '#416788']
                : ['#1D1E18', '#3F5D45', '#6B8F71', '#2F5D50', '#7D5A2B'];

            if (Array.isArray(figure.data)) {
                figure.data.forEach((trace, idx) => {
                    if (trace && trace.line) {
                        trace.line.color = tracePalette[idx % tracePalette.length];
                    }
                });
            }

            figure.layout.paper_bgcolor = paperBg;
            figure.layout.plot_bgcolor = plotBg;
            figure.layout.font = { color: textPrimary, family: 'Inter, sans-serif' };
            figure.layout.title = figure.layout.title || {};
            if (typeof figure.layout.title === 'string') {
                figure.layout.title = { text: figure.layout.title, font: { color: textPrimary, family: 'Playfair Display, Georgia, serif' } };
            } else {
                figure.layout.title.font = { color: textPrimary, family: 'Playfair Display, Georgia, serif' };
            }
            figure.layout.hoverlabel = {
                bgcolor: cardBg,
                bordercolor: accentColor,
                font: { color: textPrimary, family: 'Inter, sans-serif' }
            };
            figure.layout.xaxis = Object.assign({}, figure.layout.xaxis || {}, {
                gridcolor: borderColor,
                zerolinecolor: textSecondary,
                linecolor: borderColor,
                tickfont: { color: textSecondary }
            });
            figure.layout.yaxis = Object.assign({}, figure.layout.yaxis || {}, {
                gridcolor: borderColor,
                zerolinecolor: textSecondary,
                linecolor: borderColor,
                tickfont: { color: textSecondary }
            });
            
            // Remove any background images, logos, or watermarks from graph layout
            figure.layout.images = [];
            if (figure.layout.template && figure.layout.template.layout) {
                figure.layout.template.layout.images = [];
            }
            
            figure.layout.autosize = true;
            
            graphContainer.style.opacity = '1';
            
            // Use Plotly.react instead of destroying innerHTML
            Plotly.react('graph-container', figure.data, figure.layout, {
                responsive: true, 
                displayModeBar: true,
                displaylogo: false,
                modeBarButtonsToRemove: ['lasso2d', 'select2d'],
                modeBarButtonsToAdd: ['zoom2d', 'pan2d', 'resetScale2d', 'toImage']
            });
        } catch(e) {
            console.error("Plotly render error", e);
            graphContainer.style.opacity = '1';
            graphContainer.innerHTML = `<div class="text-center py-5 text-muted h-100 d-flex flex-column justify-content-center">
                <i class="bi bi-exclamation-triangle fs-1 text-warning opacity-50 mb-2"></i>
                <p class="small">Error rendering interactive graph.</p>
            </div>`;
        }
    } else {
        graphContainer.style.opacity = '1';
        graphContainer.innerHTML = `<div class="text-center py-5 text-muted h-100 d-flex flex-column justify-content-center">
            <i class="bi bi-image fs-1 opacity-25 mb-2"></i>
            <p class="small">No graph applicable for this expression.</p>
        </div>`;
    }

    document.getElementById('copy-btn').style.display = 'inline-block';
    
    // Attach export handlers to word and pdf buttons
    const wordBtn = document.getElementById('word-btn');
    if(wordBtn) {
        wordBtn.style.display = 'inline-block';
        wordBtn.onclick = function() { exportWord(); };
    }
    const pdfBtn = document.getElementById('pdf-btn');
    if(pdfBtn) {
        pdfBtn.style.display = 'inline-block';
        pdfBtn.onclick = function() { exportPDF(); };
    }

    if (window.MathJax && window.MathJax.typesetPromise) {
        if (window.MathJax.typesetClear) {
            try { window.MathJax.typesetClear(); } catch(e){}
        }
        window.MathJax.typesetPromise().catch(err => console.warn("MathJax typeset info:", err));
    }
}

function showError(msg) {
    const errorBox = document.getElementById('error-box');
    errorBox.style.display = 'block';
    
    let safeMsg = msg;
    if(msg.includes("SympifyError") || msg.includes("SyntaxError") || msg.includes("parse")) {
        safeMsg = `<div class="d-flex align-items-center">
            <i class="bi bi-exclamation-triangle-fill fs-4 me-3 text-danger"></i>
            <div>
                <strong>We couldn't understand your mathematical expression.</strong><br>
                <span class="small text-muted">Tip: APSTIN understands natural math like <code>3x</code> or <code>x^2</code>. Please double check your syntax.</span>
            </div>
        </div>`;
    } else {
        safeMsg = `<div class="d-flex align-items-center"><i class="bi bi-exclamation-circle-fill me-2"></i> ${msg}</div>`;
    }
    
    errorBox.innerHTML = safeMsg;
    
    const graphContainer = document.getElementById('graph-container');
    if(graphContainer) {
        graphContainer.style.opacity = '1';
        graphContainer.innerHTML = '<div class="text-center py-5 text-muted h-100 d-flex flex-column justify-content-center"><i class="bi bi-x-circle fs-1 text-danger opacity-50 mb-2"></i><p class="small">Error prevented graph generation.</p></div>';
    }
}

function escapeLatex(str) {
    return str; 
}

function cleanMathTextForCopy(text) {
    if (!text) return '';
    let s = String(text).trim();

    // 1. Convert LaTeX bmatrix / pmatrix to clean bracketed rows
    s = s.replace(/\\?begin\{(?:bmatrix|pmatrix)\}([\s\S]*?)\\?end\{(?:bmatrix|pmatrix)\}/g, function(match, body) {
        let rows = body.split(/\\\\|\\newline/).map(r => r.trim()).filter(r => r.length > 0);
        let formattedRows = rows.map(r => {
            let cols = r.split('&').map(c => c.trim());
            return '[ ' + cols.join('   ') + ' ]';
        });
        return '\n' + formattedRows.join('\n') + '\n';
    });

    // 2. Convert LaTeX aligned environment
    s = s.replace(/\\?begin\{aligned\}([\s\S]*?)\\?end\{aligned\}/g, function(match, body) {
        let lines = body.split(/\\\\|\\newline/).map(l => l.trim()).filter(l => l.length > 0);
        let cleaned = lines.map(l => l.replace(/&/g, '').trim());
        return '\n' + cleaned.join('\n') + '\n';
    });

    // 3. Convert fractions \frac{num}{den} -> (num) / (den)
    let prev;
    do {
        prev = s;
        s = s.replace(/\\?frac\{([^{}]+)\}\{([^{}]+)\}/g, '($1) / ($2)');
    } while (s !== prev);

    // 4. Convert square roots \sqrt{expr} -> √(expr)
    s = s.replace(/\\?sqrt\{([^{}]+)\}/g, '√($1)');
    s = s.replace(/\\?sqrt\s*([a-zA-Z0-9]+)/g, '√($1)');

    // 5. Common LaTeX symbols and operators
    s = s.replace(/\\?times\b/g, '×');
    s = s.replace(/\\?cdot\b/g, '·');
    s = s.replace(/\\?pm\b/g, '±');
    s = s.replace(/\\?le\b/g, '≤');
    s = s.replace(/\\?ge\b/g, '≥');
    s = s.replace(/\\?neq\b/g, '≠');
    s = s.replace(/\\?approx\b/g, '≈');
    s = s.replace(/\\?checkmark\b/g, '✓');
    s = s.replace(/\\?quad\b/g, ' ');
    s = s.replace(/\\?qquad\b/g, '  ');
    s = s.replace(/\\?text\{([^}]*)\}/g, '$1');

    // 6. Exponents x^{2} -> x², x^{3} -> x³
    s = s.replace(/\^\{2\}/g, '²').replace(/\^\{3\}/g, '³');
    s = s.replace(/\^2\b/g, '²').replace(/\^3\b/g, '³');

    // 7. Strip leftover LaTeX backslashes before command names or symbols
    s = s.replace(/\\([a-zA-Z]+)/g, '$1');
    s = s.replace(/\\([±×·≤≥≠≈√✓])/g, '$1');

    // 8. Clean horizontal spacing per line while preserving structural linebreaks
    s = s.split('\n').map(line => line.replace(/[ \t]+/g, ' ').trim()).join('\n');

    return s.trim();
}

function buildSolutionCopyText(data) {
    if (!data) return "";

    let lines = [];
    lines.push("# Solution");
    lines.push("");

    if (data.category) {
        lines.push(`Category: ${data.category}`);
    }

    if (data.problem) {
        lines.push(`Problem: ${cleanMathTextForCopy(data.problem)}`);
        lines.push("");
    }

    // AI Insights
    if (data.ai_explanation) {
        const ai = data.ai_explanation;
        let aiLines = [];
        if (ai.formula_used && ai.formula_used !== 'N/A') {
            aiLines.push(`Formula: ${cleanMathTextForCopy(ai.formula_used)}`);
        }
        if (ai.why_it_applies && ai.why_it_applies !== 'N/A') {
            aiLines.push(`Why it applies: ${ai.why_it_applies}`);
        }
        if (ai.formula_explanation && ai.formula_explanation !== 'N/A') {
            aiLines.push(`Explanation: ${ai.formula_explanation}`);
        }
        if (aiLines.length > 0) {
            lines.push("## AI Insights");
            lines.push(...aiLines);
            lines.push("");
        }
    }

    // Steps
    if (data.steps && Array.isArray(data.steps) && data.steps.length > 0) {
        data.steps.forEach((step, idx) => {
            let stepNum = step.step_number || (idx + 1);
            let title = step.title || `Step ${stepNum}`;
            lines.push(`## ${title}`);

            if (step.explanation || step.description) {
                lines.push(step.explanation || step.description);
            }

            let mathExpr = step.expression || step.math || "";
            if (mathExpr) {
                lines.push(cleanMathTextForCopy(mathExpr));
            }
            lines.push("");
        });
    }

    // Final Answer
    if (data.answer) {
        lines.push("## Final Answer");
        lines.push(cleanMathTextForCopy(data.answer));
    }

    return lines.join("\n").trim();
}

function buildSolutionCopyTextFromDOM() {
    let lines = [];
    lines.push("# Solution");
    lines.push("");

    const categoryEl = document.getElementById('sol-category');
    if (categoryEl && categoryEl.innerText.trim()) {
        lines.push(`Category: ${categoryEl.innerText.trim()}`);
    }

    const problemEl = document.getElementById('sol-problem');
    if (problemEl) {
        let probText = problemEl.getAttribute('data-raw') || problemEl.innerText;
        lines.push(`Problem: ${cleanMathTextForCopy(probText)}`);
        lines.push("");
    }

    const stepCards = document.querySelectorAll('.step-card');
    stepCards.forEach((card, idx) => {
        const titleEl = card.querySelector('h6');
        const descEl = card.querySelector('p');
        const mathEl = card.querySelector('.math-display');

        let title = titleEl ? titleEl.innerText.trim() : `Step ${idx + 1}`;
        lines.push(`## ${title}`);

        if (descEl && descEl.innerText.trim()) {
            lines.push(descEl.innerText.trim());
        }

        if (mathEl) {
            let mathText = mathEl.getAttribute('data-raw') || mathEl.innerText;
            lines.push(cleanMathTextForCopy(mathText));
        }
        lines.push("");
    });

    const answerEl = document.getElementById('sol-answer');
    if (answerEl) {
        let ansText = answerEl.getAttribute('data-raw') || answerEl.innerText;
        lines.push("## Final Answer");
        lines.push(cleanMathTextForCopy(ansText));
    }

    return lines.join("\n").trim();
}

async function copySolution() {
    let copyText = "";

    if (window.currentSolutionData) {
        copyText = buildSolutionCopyText(window.currentSolutionData);
    } else {
        copyText = buildSolutionCopyTextFromDOM();
    }

    if (!copyText) {
        if (typeof showToast === 'function') showToast("No solution text available to copy.", "warning");
        return;
    }

    const showCopySuccess = () => {
        if (typeof showToast === 'function') {
            showToast("✓ Solution copied to clipboard", "success");
        }
        const btn = document.getElementById('copy-btn');
        if (btn) {
            const origHtml = btn.innerHTML;
            btn.innerHTML = '<i class="bi bi-check me-1"></i> Copied!';
            btn.classList.replace('btn-outline-primary', 'btn-success');
            setTimeout(() => {
                btn.innerHTML = origHtml;
                btn.classList.replace('btn-success', 'btn-outline-primary');
            }, 2000);
        }
    };

    try {
        await navigator.clipboard.writeText(copyText);
        showCopySuccess();
    } catch (err) {
        console.warn("Navigator clipboard write failed, trying execCommand fallback:", err);
        const textarea = document.createElement('textarea');
        textarea.value = copyText;
        textarea.style.position = 'fixed';
        textarea.style.opacity = '0';
        document.body.appendChild(textarea);
        textarea.select();
        try {
            document.execCommand('copy');
            showCopySuccess();
        } catch (e) {
            if (typeof showToast === 'function') {
                showToast("Failed to copy solution.", "error");
            }
        }
        document.body.removeChild(textarea);
    }
}

async function exportHistoryPDF(btnOrId, maybeId) {
    let btn = null;
    let recordId = null;

    if (btnOrId && typeof btnOrId === 'object' && btnOrId.nodeType === 1) {
        btn = btnOrId;
        recordId = maybeId;
    } else {
        recordId = btnOrId || maybeId;
    }

    if (!recordId || (typeof recordId === 'object' && (recordId instanceof Event || recordId.isTrusted))) {
        if (typeof showToast === 'function') showToast("Invalid history record ID.", "warning");
        return;
    }

    const solIdStr = String(recordId).trim();
    let origHtml = '';
    if (btn) {
        origHtml = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span> Generating PDF...';
    }

    if (typeof showToast === 'function') showToast("Generating PDF report...", "info");

    try {
        const res = await fetch(`/api/history/${encodeURIComponent(solIdStr)}/export/pdf`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.error || `Server returned error ${res.status}`);
        }

        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `APSTIN_Solution_${solIdStr}.pdf`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        if (typeof showToast === 'function') {
            showToast("PDF report downloaded successfully.", "success");
        }
    } catch (err) {
        console.error("History PDF Export Error:", err);
        if (typeof showToast === 'function') {
            showToast("Failed to generate PDF. Please try again.", "error");
        }
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = origHtml;
        }
    }
}

async function exportHistoryWord(btnOrId, maybeId) {
    let btn = null;
    let recordId = null;

    if (btnOrId && typeof btnOrId === 'object' && btnOrId.nodeType === 1) {
        btn = btnOrId;
        recordId = maybeId;
    } else {
        recordId = btnOrId || maybeId;
    }

    if (!recordId || (typeof recordId === 'object' && (recordId instanceof Event || recordId.isTrusted))) {
        if (typeof showToast === 'function') showToast("Invalid history record ID.", "warning");
        return;
    }

    const solIdStr = String(recordId).trim();
    let origHtml = '';
    if (btn) {
        origHtml = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span> Generating Word...';
    }

    if (typeof showToast === 'function') showToast("Generating Word document...", "info");

    try {
        const res = await fetch(`/api/history/${encodeURIComponent(solIdStr)}/export/word`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.error || `Server returned error ${res.status}`);
        }

        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `APSTIN_Solution_${solIdStr}.docx`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        if (typeof showToast === 'function') {
            showToast("Word document exported successfully.", "success");
        }
    } catch (err) {
        console.error("History Word Export Error:", err);
        if (typeof showToast === 'function') {
            showToast("Unable to export the Word document. Please try again.", "error");
        }
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = origHtml;
        }
    }
}

async function exportPDF(solutionId = null) {
    // If a solution ID is passed (e.g. from history), delegate directly to exportHistoryPDF
    if (solutionId && typeof solutionId !== 'object' && !(solutionId instanceof Event) && !solutionId.isTrusted) {
        return exportHistoryPDF(null, solutionId);
    }

    // Active Workspace solution export
    const solContainer = document.getElementById('solution-container');
    if (!window.currentSolutionData && (!solContainer || solContainer.style.display === 'none')) {
        if (typeof showToast === 'function') showToast("No active solution to export.", "warning");
        return;
    }

    const pdfBtn = document.getElementById('pdf-btn');
    let origHtml = '';
    if (pdfBtn) {
        origHtml = pdfBtn.innerHTML;
        pdfBtn.disabled = true;
        pdfBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span> Generating PDF...';
    }

    if (typeof showToast === 'function') showToast("Generating PDF report...", "info");

    let graphImage = null;
    const graphPlotEl = document.getElementById('graph-container');
    if (graphPlotEl && window.Plotly && graphPlotEl.getElementsByClassName('js-plotly-plot').length > 0) {
        try {
            const plotDiv = graphPlotEl.getElementsByClassName('js-plotly-plot')[0];
            graphImage = await Plotly.toImage(plotDiv, { format: 'png', width: 750, height: 320 });
        } catch(err) {
            console.warn("Plotly graph snapshot error:", err);
        }
    }

    let payload = {};
    if (window.currentSolutionData) {
        payload = Object.assign({}, window.currentSolutionData);
        if (graphImage) payload.graph_image = graphImage;
    } else {
        const category = document.getElementById('sol-category')?.innerText || 'Mathematics';
        const problem = document.getElementById('sol-problem')?.innerText || '';
        const answer = document.getElementById('sol-answer')?.innerText || '';

        const stepCards = document.querySelectorAll('#sol-steps .step-card');
        const steps = [];
        stepCards.forEach((card, idx) => {
            const titleEl = card.querySelector('h6');
            const title = titleEl ? titleEl.innerText.replace(/^Step\s+\d+/, '').trim() : `Step ${idx+1}`;
            const explanationEl = card.querySelector('p');
            const mathEl = card.querySelector('.math-display');
            steps.push({
                step_number: idx + 1,
                title: title,
                explanation: explanationEl ? explanationEl.innerText.trim() : '',
                expression: mathEl ? mathEl.innerText.trim() : ''
            });
        });

        const aiExplanation = {
            formula_used: document.getElementById('ai-formula')?.innerText || '',
            why_it_applies: document.getElementById('ai-why')?.innerText || '',
            alternative_formulas: document.getElementById('ai-alt')?.innerText || ''
        };

        const executionTimeMs = parseFloat(document.getElementById('sol-time')?.innerText || '0');

        payload = {
            problem: problem,
            category: category,
            answer: answer,
            steps: steps,
            ai_explanation: aiExplanation,
            execution_time_ms: executionTimeMs,
            graph_image: graphImage,
            history_id: window.currentHistoryId
        };
    }

    try {
        const res = await fetch('/api/export/pdf', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.error || "Failed to generate PDF.");
        }

        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        const docId = window.currentHistoryId || 'Report';
        a.download = `APSTIN_Solution_${docId}.pdf`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        if (typeof showToast === 'function') showToast("PDF report downloaded successfully.", "success");
    } catch(err) {
        console.error("Backend PDF Export Error:", err);
        if (typeof showToast === 'function') showToast("Failed to generate PDF.", "error");
    } finally {
        if (pdfBtn) {
            pdfBtn.disabled = false;
            pdfBtn.innerHTML = origHtml;
        }
    }
}

async function exportWord(solutionId = null) {
    // If a solution ID is passed (e.g. from history), delegate directly to exportHistoryWord
    if (solutionId && typeof solutionId !== 'object' && !(solutionId instanceof Event) && !solutionId.isTrusted) {
        return exportHistoryWord(null, solutionId);
    }

    // Active Workspace solution export
    const solContainer = document.getElementById('solution-container');
    if (!window.currentSolutionData && (!solContainer || solContainer.style.display === 'none')) {
        if (typeof showToast === 'function') showToast("No active solution to export.", "warning");
        return;
    }

    const wordBtn = document.getElementById('word-btn');
    let origHtml = '';
    if (wordBtn) {
        origHtml = wordBtn.innerHTML;
        wordBtn.disabled = true;
        wordBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span> Generating Word...';
    }

    if (typeof showToast === 'function') showToast("Generating Word document...", "info");

    let graphImage = null;
    const graphPlotEl = document.getElementById('graph-container');
    if (graphPlotEl && window.Plotly && graphPlotEl.getElementsByClassName('js-plotly-plot').length > 0) {
        try {
            const plotDiv = graphPlotEl.getElementsByClassName('js-plotly-plot')[0];
            graphImage = await Plotly.toImage(plotDiv, { format: 'png', width: 750, height: 320 });
        } catch(err) {
            console.warn("Plotly graph snapshot error:", err);
        }
    }

    let payload = {};
    if (window.currentSolutionData) {
        payload = Object.assign({}, window.currentSolutionData);
        if (graphImage) payload.graph_image = graphImage;
    } else {
        const category = document.getElementById('sol-category')?.innerText || 'Mathematics';
        const problem = document.getElementById('sol-problem')?.innerText || '';
        const answer = document.getElementById('sol-answer')?.innerText || '';

        const stepCards = document.querySelectorAll('#sol-steps .step-card');
        const steps = [];
        stepCards.forEach((card, idx) => {
            const titleEl = card.querySelector('h6');
            const title = titleEl ? titleEl.innerText.replace(/^Step\s+\d+/, '').trim() : `Step ${idx+1}`;
            const explanationEl = card.querySelector('p');
            const mathEl = card.querySelector('.math-display');
            steps.push({
                step_number: idx + 1,
                title: title,
                explanation: explanationEl ? explanationEl.innerText.trim() : '',
                expression: mathEl ? mathEl.innerText.trim() : ''
            });
        });

        const aiExplanation = {
            formula_used: document.getElementById('ai-formula')?.innerText || '',
            why_it_applies: document.getElementById('ai-why')?.innerText || '',
            alternative_formulas: document.getElementById('ai-alt')?.innerText || ''
        };

        const executionTimeMs = parseFloat(document.getElementById('sol-time')?.innerText || '0');

        payload = {
            problem: problem,
            category: category,
            answer: answer,
            steps: steps,
            ai_explanation: aiExplanation,
            execution_time_ms: executionTimeMs,
            graph_image: graphImage,
            history_id: window.currentHistoryId
        };
    }

    try {
        const res = await fetch('/api/export/word', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.error || "Unable to export the Word document. Please try again.");
        }

        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;

        const nowStr = new Date().toISOString().split('T')[0];
        const docId = window.currentHistoryId || nowStr;
        a.download = `APSTIN_Solution_${docId}.docx`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        if (typeof showToast === 'function') showToast("Word document exported successfully.", "success");
    } catch(err) {
        console.error("Backend Word Export Error:", err);
        if (typeof showToast === 'function') showToast("Unable to export the Word document. Please try again.", "error");
    } finally {
        if (wordBtn) {
            wordBtn.disabled = false;
            wordBtn.innerHTML = origHtml;
        }
    }
}

// History Favorite Toggle Helper
async function toggleFavorite(id) {
    if (!id || (typeof id !== 'string' && typeof id !== 'number')) {
        if (typeof showToast === 'function') showToast("Unable to update favorite. Please try again.", "error");
        return null;
    }
    const solIdStr = String(id).trim();
    try {
        const res = await fetch(`/api/history/${encodeURIComponent(solIdStr)}/favorite`, { method: 'POST' });
        if (res.ok) {
            const data = await res.json();
            const isFav = data.is_favorite !== undefined ? Boolean(data.is_favorite) : (data.record && Boolean(data.record.is_favorite));
            if (typeof showToast === 'function') {
                const msg = isFav ? "Added to favorites." : "Removed from favorites.";
                showToast(msg, isFav ? "success" : "info");
            }
            return isFav;
        } else {
            if (typeof showToast === 'function') {
                showToast("Unable to update favorite. Please try again.", "error");
            }
            return null;
        }
    } catch(e) {
        console.error("Favorite toggle error:", e);
        if (typeof showToast === 'function') {
            showToast("Unable to update favorite. Please try again.", "error");
        }
        return null;
    }
}

// Automatic Responsive Window Resize Listener for Graph Visualizations
window.addEventListener('resize', () => {
    const graphContainer = document.getElementById('graph-container');
    if (graphContainer && window.Plotly && graphContainer.getElementsByClassName('js-plotly-plot').length > 0) {
        try {
            Plotly.Plots.resize(graphContainer);
        } catch(e) {
            console.warn("Plotly auto-resize info:", e);
        }
    }
});
