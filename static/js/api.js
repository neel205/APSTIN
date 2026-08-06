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

async function exportPDF() {
    if (typeof html2pdf === 'undefined') {
        if (typeof showToast === 'function') showToast("PDF Export library failed to load.", "danger");
        return;
    }

    const solContainer = document.getElementById('solution-container');
    if (!solContainer || solContainer.style.display === 'none') {
        if (typeof showToast === 'function') showToast("No active solution to export.", "warning");
        return;
    }

    if (typeof showToast === 'function') showToast("Generating PDF report...", "info");

    // Gather solution content elements
    const category = document.getElementById('sol-category')?.innerText || 'Mathematics';
    const problemHtml = document.getElementById('sol-problem')?.innerHTML || '';
    const answerHtml = document.getElementById('sol-answer')?.innerHTML || '';
    const stepsHtml = document.getElementById('sol-steps')?.innerHTML || '';

    // IST date & time string
    const now = new Date();
    const istTimeStr = now.toLocaleDateString('en-IN', { timeZone: 'Asia/Kolkata', day: '2-digit', month: 'short', year: 'numeric' }) + 
        ' • ' + now.toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit', hour12: true }) + ' IST';

    // Capture Plotly graph snapshot if present
    let graphImgHtml = '';
    const graphPlotEl = document.getElementById('graph-container');
    if (graphPlotEl && window.Plotly && graphPlotEl.getElementsByClassName('js-plotly-plot').length > 0) {
        try {
            const plotDiv = graphPlotEl.getElementsByClassName('js-plotly-plot')[0];
            const dataUrl = await Plotly.toImage(plotDiv, { format: 'png', width: 730, height: 320 });
            graphImgHtml = `
                <div style="margin-top: 24px; page-break-inside: avoid;">
                    <h4 style="color: #1e293b; font-size: 13px; text-transform: uppercase; font-weight: 700; border-bottom: 2px solid #e2e8f0; padding-bottom: 6px; margin-bottom: 12px; letter-spacing: 0.05em;">Visual Graph Plot</h4>
                    <div style="text-align: center; border: 1px solid #cbd5e1; border-radius: 12px; padding: 12px; background: #fafafa;">
                        <img src="${dataUrl}" style="max-width: 100%; height: auto; display: block; margin: 0 auto; border-radius: 8px;" />
                    </div>
                </div>
            `;
        } catch(err) {
            console.warn("Graph image export info:", err);
        }
    }

    // Temporary print-optimized element (mounted in top layer with z-index: 99999 for perfect html2canvas capture)
    const reportWrapper = document.createElement('div');
    reportWrapper.id = 'pdf-report-export-temp';
    reportWrapper.style.position = 'fixed';
    reportWrapper.style.left = '0';
    reportWrapper.style.top = '0';
    reportWrapper.style.width = '794px'; // Standard A4 width at 96 DPI
    reportWrapper.style.zIndex = '99999';
    reportWrapper.style.background = '#ffffff';
    reportWrapper.style.color = '#0f172a';
    reportWrapper.style.fontFamily = "'Inter', system-ui, -apple-system, sans-serif";
    reportWrapper.style.padding = '32px';
    reportWrapper.style.boxSizing = 'border-box';
    reportWrapper.style.boxShadow = '0 0 50px rgba(0,0,0,0.5)';

    reportWrapper.innerHTML = `
        <style>
            #pdf-report-export-temp .mjx-container { margin: 0.4em 0 !important; color: #0f172a !important; font-size: 110% !important; }
            #pdf-report-export-temp .step-card { background: #ffffff !important; border: 1px solid #cbd5e1 !important; border-radius: 12px !important; padding: 16px !important; margin-bottom: 16px !important; page-break-inside: avoid; box-shadow: 0 2px 4px rgba(0,0,0,0.02) !important; }
            #pdf-report-export-temp .badge { background: #2563eb !important; color: #ffffff !important; padding: 4px 10px !important; border-radius: 6px !important; font-size: 11px !important; }
            #pdf-report-export-temp .math-display { background: #f8fafc !important; border: 1px solid #e2e8f0 !important; border-radius: 8px !important; padding: 12px !important; margin-top: 8px !important; text-align: center !important; color: #0f172a !important; }
            #pdf-report-export-temp .text-muted { color: #475569 !important; }
            #pdf-report-export-temp .text-primary { color: #2563eb !important; }
            #pdf-report-export-temp h6 { color: #0f172a !important; }
        </style>

        <!-- Document Header -->
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 2.5px solid #2563eb; padding-bottom: 16px; margin-bottom: 24px;">
            <div>
                <div style="display: flex; align-items: center; gap: 10px;">
                    <img src="/static/images/logo.png" style="height: 36px; width: auto;" alt="Logo" onerror="this.style.display='none'">
                    <span style="font-size: 26px; font-weight: 800; color: #2563eb; letter-spacing: -0.5px;">APSTIN</span>
                </div>
                <div style="font-size: 13px; font-weight: 600; color: #64748b; margin-top: 2px;">Mathematical Solution Report</div>
            </div>
            <div style="text-align: right;">
                <div style="background: #eff6ff; color: #1d4ed8; font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 20px; display: inline-block; margin-bottom: 4px; border: 1px solid #bfdbfe;">${category}</div>
                <div style="font-size: 11px; color: #64748b; font-family: monospace;">${istTimeStr}</div>
            </div>
        </div>

        <!-- Problem Statement -->
        <div style="background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 12px; padding: 20px; text-align: center; margin-bottom: 24px; page-break-inside: avoid;">
            <div style="font-size: 11px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px;">Problem Statement</div>
            <div style="font-size: 22px; font-weight: 700; color: #0f172a;">${problemHtml}</div>
        </div>

        <!-- Step-by-Step Educational Solution -->
        <div style="margin-bottom: 24px;">
            <div style="font-size: 13px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 14px; border-bottom: 1px solid #e2e8f0; padding-bottom: 4px;">Step-by-Step Educational Derivation</div>
            <div>${stepsHtml}</div>
        </div>

        <!-- Final Result -->
        <div style="background: #f0fdf4; border: 2px solid #22c55e; border-radius: 12px; padding: 20px; text-align: center; margin-bottom: 24px; page-break-inside: avoid;">
            <div style="font-size: 11px; font-weight: 800; color: #15803d; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px;">✓ Final Result</div>
            <div style="font-size: 24px; font-weight: 800; color: #166534;">${answerHtml}</div>
        </div>

        <!-- Graph Section -->
        ${graphImgHtml}

        <!-- Report Footer -->
        <div style="margin-top: 32px; border-top: 1px solid #e2e8f0; padding-top: 12px; display: flex; justify-content: space-between; font-size: 11px; color: #94a3b8; font-family: monospace;">
            <span>Generated by APSTIN v2.0 Premium Mathematical Engine</span>
            <span>https://github.com/jaydevsondha03/APSTIN</span>
        </div>
    `;

    document.body.appendChild(reportWrapper);

    // Typeset MathJax in temp report if available
    if (window.MathJax && window.MathJax.typesetPromise) {
        try {
            await window.MathJax.typesetPromise([reportWrapper]);
        } catch(e) {
            console.warn("MathJax report typeset info:", e);
        }
    }

    // Wait for images to load
    const imgs = Array.from(reportWrapper.querySelectorAll('img'));
    await Promise.all(imgs.map(img => {
        if (img.complete) return Promise.resolve();
        return new Promise(resolve => {
            img.onload = resolve;
            img.onerror = resolve;
        });
    }));

    // Allow slight delay for rendering reflow
    await new Promise(r => setTimeout(r, 150));

    // Debug Logging Diagnostics
    console.log("PDF Export Debug Diagnostics:", {
        selectedElement: reportWrapper,
        innerHTMLLength: reportWrapper.innerHTML.length,
        innerTextLength: reportWrapper.innerText.length,
        clientWidth: reportWrapper.clientWidth,
        clientHeight: reportWrapper.clientHeight,
        childCount: reportWrapper.children.length,
        mathJaxFinished: typeof window.MathJax !== 'undefined'
    });

    // Verify container non-emptiness before export
    if (!reportWrapper || reportWrapper.clientHeight === 0 || reportWrapper.innerText.trim().length === 0) {
        if (reportWrapper && reportWrapper.parentNode) reportWrapper.parentNode.removeChild(reportWrapper);
        if (typeof showToast === 'function') showToast("Failed to export PDF because no solution content was found.", "error");
        return;
    }

    const opt = {
        margin:       [0.4, 0.4, 0.4, 0.4],
        filename:     `APSTIN_Solution_${Date.now()}.pdf`,
        image:        { type: 'jpeg', quality: 0.98 },
        html2canvas:  { scale: 2, useCORS: true, logging: false, backgroundColor: '#ffffff', windowWidth: 1024 },
        jsPDF:        { unit: 'in', format: 'a4', orientation: 'portrait' },
        pagebreak:    { mode: ['avoid-all', 'css', 'legacy'] }
    };

    try {
        await html2pdf().set(opt).from(reportWrapper).save();
        if (typeof showToast === 'function') showToast("PDF report exported successfully.", "success");
    } catch(err) {
        console.error("PDF export error:", err);
        if (typeof showToast === 'function') showToast("Failed to export PDF because no solution content was found.", "error");
    } finally {
        if (reportWrapper && reportWrapper.parentNode) {
            reportWrapper.parentNode.removeChild(reportWrapper);
        }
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
