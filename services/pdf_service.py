import io
import datetime
import re
import unicodedata
import logging
from flask import render_template

# Silence WeasyPrint info warnings on Windows development environment
logging.getLogger('weasyprint').setLevel(logging.ERROR)

def normalize_math_text(text):
    """Strips accidental character-by-character newlines and normalizes math characters."""
    if not text:
        return ""
    text = str(text).replace("\r\n", "\n")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) > 1 and all(len(l) <= 3 for l in lines):
        text = "".join(lines)
    elif len(lines) > 1 and (sum(len(l) for l in lines) / len(lines)) < 3.5:
        text = "".join(lines)

    text = unicodedata.normalize('NFKC', text)
    text = text.replace('−', '-').replace('–', '-').replace('—', '-')
    return text.strip()

def format_math_html(text):
    if not text:
        return ""
    s = normalize_math_text(text)

    # Strip LaTeX delimiters if present
    s = s.replace('\\[', '').replace('\\]', '').replace('\\(', '').replace('\\)', '')
    s = s.replace('\\mathbf', '').replace('\\text', '')

    # Replace LaTeX fractions \frac{num}{den}
    def repl_frac(m):
        n = format_math_html(m.group(1))
        d = format_math_html(m.group(2))
        return f'<span class="pdf-frac"><span class="pdf-num">{n}</span><span class="pdf-den">{d}</span></span>'

    depth_limit = 0
    while '\\frac{' in s and depth_limit < 5:
        s = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', repl_frac, s)
        depth_limit += 1

    # Replace LaTeX & plain square roots \sqrt{expr} or sqrt(expr)
    def repl_sqrt(m):
        inner = format_math_html(m.group(1))
        return f'<span class="pdf-sqrt"><span class="pdf-rad">√</span><span class="pdf-vinculum">{inner}</span></span>'

    depth_limit = 0
    while '\\sqrt{' in s and depth_limit < 5:
        s = re.sub(r'\\sqrt\{([^{}]+)\}', repl_sqrt, s)
        depth_limit += 1

    s = re.sub(r'sqrt\(([^()]+)\)', repl_sqrt, s)

    # Replace LaTeX matrix environments
    def repl_matrix(m):
        content = m.group(1)
        rows = [r.strip() for r in content.split('\\\\') if r.strip()]
        rows_html = []
        for r in rows:
            cols = [c.strip() for c in r.split('&')]
            cols_html = ''.join(f'<td>{format_math_html(c)}</td>' for c in cols)
            rows_html.append(f'<tr>{cols_html}</tr>')
        return f'<table class="pdf-matrix">{"".join(rows_html)}</table>'

    s = re.sub(r'\\begin\{(?:pmatrix|bmatrix|matrix)\}(.*?)\\end\{(?:pmatrix|bmatrix|matrix)\}', repl_matrix, s, flags=re.DOTALL)

    # Common LaTeX math symbols to HTML Unicode symbols
    s = s.replace('\\pm', '±').replace('\\cdot', '×').replace('\\times', '×').replace('\\div', '÷')
    s = s.replace('\\le', '≤').replace('\\ge', '≥').replace('\\neq', '≠').replace('\\infty', '∞')
    s = s.replace('\\int', '∫').replace('\\iint', '∬').replace('\\iiint', '∭')
    s = s.replace('\\sum', '∑').replace('\\prod', '∏').replace('\\lim', 'lim')
    s = s.replace('\\alpha', 'α').replace('\\beta', 'β').replace('\\gamma', 'γ').replace('\\theta', 'θ').replace('\\pi', 'π')

    # Powers/superscripts: x^2 -> x<sup>2</sup>, x^{10} -> x<sup>10</sup>
    s = re.sub(r'\^(\d+|[a-zA-Z])', r'<sup>\1</sup>', s)
    s = re.sub(r'\^\{([^}]+)\}', r'<sup>\1</sup>', s)
    s = re.sub(r'(?<=[a-zA-Z])(\d+)(?=[^0-9a-zA-Z<>]|$)', r'<sup>\1</sup>', s)

    # Subscripts: x_1 -> x<sub>1</sub>
    s = re.sub(r'_(\d+|[a-zA-Z])', r'<sub>\1</sub>', s)
    s = re.sub(r'_\{([^}]+)\}', r'<sub>\1</sub>', s)

    return f'<span class="math-expression">{s}</span>'

def generate_solution_pdf(data):
    """
    Renders templates/export/solution_pdf.html with solution details and converts it
    to PDF bytes using WeasyPrint (with xhtml2pdf fallback for cross-platform compatibility).
    """
    raw_problem = data.get('problem', '')
    category = data.get('category', 'Mathematics')
    raw_answer = data.get('answer', '')
    steps = data.get('steps', [])
    if isinstance(steps, str):
        import json
        try:
            steps = json.loads(steps)
        except Exception:
            steps = []
            
    formatted_steps = []
    for s in steps:
        if isinstance(s, dict):
            step_copy = dict(s)
            expr = step_copy.get('expression') or step_copy.get('math') or ''
            step_copy['formatted_math'] = format_math_html(expr)
            formatted_steps.append(step_copy)

    problem = format_math_html(raw_problem)
    answer = format_math_html(raw_answer)

    ai_explanation = data.get('ai_explanation', {})
    if isinstance(ai_explanation, str):
        import json
        try:
            ai_explanation = json.loads(ai_explanation)
        except Exception:
            ai_explanation = {}

    execution_time_ms = data.get('execution_time_ms', 0)
    raw_graph_img = data.get('graph_image')
    graph_image = None
    if raw_graph_img and isinstance(raw_graph_img, str) and str(raw_graph_img).strip().lower() not in ('', 'none', 'null', 'undefined'):
        graph_image = str(raw_graph_img).strip()

    # Current timestamp in IST (UTC+05:30)
    ist_tz = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    now_ist = datetime.datetime.now(ist_tz)
    export_time_str = now_ist.strftime('%d %b %Y • %I:%M %p IST')

    import os
    css_path = os.path.join(os.path.dirname(__file__), '..', 'static', 'css', 'pdf.css')
    css_content = ""
    if os.path.exists(css_path):
        with open(css_path, 'r', encoding='utf-8') as f:
            css_content = f.read()

    rendered_html = render_template(
        'export/solution_pdf.html',
        problem=problem,
        category=category,
        answer=answer,
        steps=formatted_steps,
        ai_explanation=ai_explanation,
        execution_time_ms=execution_time_ms,
        graph_image=graph_image,
        export_time=export_time_str,
        css_content=css_content
    )

    pdf_bytes = None

    # Try WeasyPrint first
    try:
        from weasyprint import HTML
        pdf_bytes = HTML(string=rendered_html).write_pdf()
    except Exception as e:
        # Fallback to xhtml2pdf for environments without GTK C libraries
        try:
            from xhtml2pdf import pisa
            out = io.BytesIO()
            pisa_status = pisa.CreatePDF(rendered_html, dest=out)
            if not pisa_status.err:
                pdf_bytes = out.getvalue()
            else:
                raise Exception("xhtml2pdf rendering error")
        except Exception as fallback_err:
            raise Exception(f"Failed to generate PDF: {str(fallback_err)}")

    if not pdf_bytes or len(pdf_bytes) == 0:
        raise Exception("Generated PDF document is empty")

    return pdf_bytes
