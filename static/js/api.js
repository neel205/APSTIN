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

function renderSolution(data) {
    document.getElementById('solution-container').style.display = 'block';
    
    document.getElementById('sol-category').innerText = data.category;
    document.getElementById('sol-problem').innerHTML = `\\[${escapeLatex(data.problem)}\\]`;
    document.getElementById('sol-answer').innerHTML = `\\[${data.answer}\\]`;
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
    
    const stepsHtml = data.steps.map((step, idx) => `
        <div class="step-card slide-up" style="animation-delay: ${idx * 0.1}s;">
            <h6 class="fw-bold text-primary mb-2 d-flex align-items-center">
                <span class="badge bg-primary text-white me-2 shadow-sm">Step ${step.step_number || (idx + 1)}</span>
                ${step.title}
            </h6>
            <p class="text-muted small mb-2 ms-1 border-start border-primary border-2 ps-3 py-1 bg-light-subtle rounded-end">${step.explanation || step.description || ""}</p>
            <div class="math-display ms-1 mt-2 bg-light-subtle rounded p-3 border shadow-sm">\\[${step.expression || step.math || ""}\\]</div>
        </div>
    `).join('');
    
    document.getElementById('sol-steps').innerHTML = stepsHtml;

    // Graph using Plotly
    const graphContainer = document.getElementById('graph-container');
    if (data.graph_data) {
        try {
            const figure = JSON.parse(data.graph_data);
            
            // Adjust plot template based on current theme
            const currentTheme = document.documentElement.getAttribute('data-theme');
            if (currentTheme === 'dark') {
                figure.layout.paper_bgcolor = '#0d1117';
                figure.layout.plot_bgcolor = '#0d1117';
                figure.layout.font = { color: '#8b949e' };
                if (figure.layout.xaxis) {
                    figure.layout.xaxis.gridcolor = '#21262d';
                    figure.layout.xaxis.zerolinecolor = '#30363d';
                }
                if (figure.layout.yaxis) {
                    figure.layout.yaxis.gridcolor = '#21262d';
                    figure.layout.yaxis.zerolinecolor = '#30363d';
                }
            } else {
                figure.layout.paper_bgcolor = '#f8fafc';
                figure.layout.plot_bgcolor = '#f8fafc';
            }
            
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
    
    // Attach exportPDF to pdf button
    const pdfBtn = document.getElementById('pdf-btn');
    if(pdfBtn) {
        pdfBtn.style.display = 'inline-block';
        pdfBtn.onclick = exportPDF;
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

function copySolution() {
    const answer = document.getElementById('sol-answer').innerText;
    navigator.clipboard.writeText(answer).then(() => {
        if (typeof showToast === 'function') showToast("Solution copied to clipboard!", "success");
        const btn = document.getElementById('copy-btn');
        const origHtml = btn.innerHTML;
        btn.innerHTML = '<i class="bi bi-check"></i>';
        btn.classList.replace('btn-outline-primary', 'btn-success');
        setTimeout(() => {
            btn.innerHTML = origHtml;
            btn.classList.replace('btn-success', 'btn-outline-primary');
        }, 2000);
    });
}

async function exportPDF(historyId = null) {
    const solContainer = document.getElementById('solution-container');
    if (!historyId && (!solContainer || solContainer.style.display === 'none')) {
        if (typeof showToast === 'function') showToast("No active solution to export.", "warning");
        return;
    }

    if (typeof showToast === 'function') showToast("Generating PDF report...", "info");

    let payload = {};
    if (historyId) {
        payload = { history_id: historyId };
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

        payload = {
            problem: problem,
            category: category,
            answer: answer,
            steps: steps,
            ai_explanation: aiExplanation,
            execution_time_ms: executionTimeMs,
            graph_image: graphImage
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
        a.download = `APSTIN_Solution_Report.pdf`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        if (typeof showToast === 'function') showToast("PDF report downloaded successfully.", "success");
    } catch(err) {
        console.error("Backend PDF Export Error:", err);
        if (typeof showToast === 'function') showToast("Failed to generate PDF.", "error");
    }
}

// History Favorite Toggle Helper
async function toggleFavorite(id) {
    try {
        const res = await fetch(`/api/history/${id}/favorite`, { method: 'POST' });
        if (res.ok) {
            const data = await res.json();
            const isFav = data.is_favorite;
            if (typeof showToast === 'function') {
                showToast(isFav ? "Added to favorites." : "Removed from favorites.", isFav ? "success" : "info");
            }
            if (typeof loadHistory === 'function') loadHistory();
        }
    } catch(e) {
        if (typeof showToast === 'function') showToast("Failed to update favorite status.", "danger");
    }
}
