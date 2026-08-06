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
            showError(data.error || "An unknown error occurred.");
        }
    } catch (error) {
        loadingSpinner.style.display = 'none';
        showError("Network error. Could not connect to the server.");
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
        showToast("Success", "Solution copied to clipboard!", "success");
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

function exportPDF() {
    if(typeof html2pdf === 'undefined') {
        showToast("Error", "PDF Export library not loaded.", "danger");
        return;
    }
    showToast("Info", "Generating Professional PDF...", "info");
    const element = document.getElementById('print-area');
    // Hide buttons during export
    const noPrintElements = document.querySelectorAll('.no-print');
    noPrintElements.forEach(el => el.style.display = 'none');
    
    const opt = {
        margin:       0.5,
        filename:     'APSTIN_Solution.pdf',
        image:        { type: 'jpeg', quality: 0.98 },
        html2canvas:  { scale: 2, useCORS: true },
        jsPDF:        { unit: 'in', format: 'letter', orientation: 'portrait' }
    };
    
    html2pdf().set(opt).from(element).save().then(() => {
        showToast("Success", "PDF Exported Successfully!", "success");
        noPrintElements.forEach(el => el.style.display = '');
    });
}

// Global Toast System
function showToast(title, message, type='primary') {
    const container = document.getElementById('toast-container');
    if(!container) return;
    
    const icons = {
        'success': 'bi-check-circle-fill text-success',
        'danger': 'bi-exclamation-triangle-fill text-danger',
        'info': 'bi-info-circle-fill text-info',
        'primary': 'bi-bell-fill text-primary'
    };
    
    const toast = document.createElement('div');
    toast.className = 'apstin-toast';
    toast.innerHTML = `
        <i class="bi ${icons[type]} fs-4"></i>
        <div>
            <strong class="d-block text-white">${title}</strong>
            <span class="small text-muted">${message}</span>
        </div>
    `;
    
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100%)';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// History Functions (Basic definitions to avoid undefined errors)
async function loadHistory() { /* Implementation moved to history page specific scripts if needed, or kept generic */ }
async function deleteHistory(id) { /* implementation */ }
async function clearHistory() { /* implementation */ }
async function toggleFavorite(id) {
    try {
        const res = await fetch(`/api/history/${id}/favorite`, { method: 'POST' });
        if(res.ok) {
            showToast("Success", "Favorite status updated.", "success");
            loadHistory();
        }
    } catch(e) {
        showToast("Error", "Could not update favorite.", "danger");
    }
}
