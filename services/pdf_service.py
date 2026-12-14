import base64
import datetime
import html
import io
import json
import logging
import os
import re
import unicodedata
from flask import current_app, has_request_context, render_template
from PIL import Image

logger = logging.getLogger(__name__)
# Silence noisy WeasyPrint / xhtml2pdf internal warnings
logging.getLogger('weasyprint').setLevel(logging.ERROR)
logging.getLogger('xhtml2pdf').setLevel(logging.ERROR)


def _find_unicode_fonts():
    """Discover existing Unicode math-capable TTF fonts on the current host."""
    regular = None
    bold = None

    candidates_regular = []
    candidates_bold = []

    try:
        import matplotlib
        ttf_dir = os.path.join(os.path.dirname(matplotlib.__file__), 'mpl-data', 'fonts', 'ttf')
        candidates_regular.extend([
            os.path.join(ttf_dir, 'DejaVuSans.ttf'),
            os.path.join(ttf_dir, 'STIXGeneral.ttf'),
        ])
        candidates_bold.extend([
            os.path.join(ttf_dir, 'DejaVuSans-Bold.ttf'),
            os.path.join(ttf_dir, 'STIXGeneralBol.ttf'),
        ])
    except Exception:
        pass

    candidates_regular.extend([
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
        r'C:\Windows\Fonts\seguisym.ttf',
        r'C:\Windows\Fonts\arial.ttf',
    ])
    candidates_bold.extend([
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
        r'C:\Windows\Fonts\segoeuib.ttf',
        r'C:\Windows\Fonts\arialbd.ttf',
    ])

    for path in candidates_regular:
        if path and os.path.isfile(path):
            regular = path
            break

    for path in candidates_bold:
        if path and os.path.isfile(path):
            bold = path
            break

    return regular, bold


def _build_xhtml2pdf_font_css():
    """Build @font-face CSS rules for xhtml2pdf only if valid font files exist."""
    reg_path, bold_path = _find_unicode_fonts()
    if not reg_path:
        return ""

    rules = [
        '@font-face {',
        '    font-family: "ApstinUnicode";',
        f'    src: url("{reg_path.replace(os.sep, "/")}");',
        '}',
    ]
    if bold_path:
        rules.extend([
            '@font-face {',
            '    font-family: "ApstinUnicode";',
            f'    src: url("{bold_path.replace(os.sep, "/")}");',
            '    font-weight: bold;',
            '}',
        ])
    rules.append(
        'body, .pdf-problem-title, .pdf-math-display, .pdf-final-answer, .pdf-timestamp, .math-expression, td, th '
        '{ font-family: "ApstinUnicode", sans-serif; }'
    )
    return "\n".join(rules)


def validate_graph_image(raw_graph_img):
    """
    Validate graph image input before embedding into PDF HTML.
    Accepts valid image data URIs (e.g. data:image/png;base64,...) or valid local image files.
    Rejects raw Plotly JSON, empty/sentinel strings, or malformed image payloads.
    """
    if not raw_graph_img or not isinstance(raw_graph_img, str):
        return None

    candidate = raw_graph_img.strip()
    if not candidate or candidate.lower() in ('none', 'null', 'undefined'):
        return None

    # Explicitly reject JSON objects/arrays (e.g., raw Plotly figure JSON stored in DB)
    if candidate.startswith('{') or candidate.startswith('['):
        logger.warning("Rejected non-image JSON payload passed as graph_image to PDF exporter.")
        return None

    if candidate.startswith('data:image/'):
        if ';base64,' not in candidate:
            return None
        header, b64_payload = candidate.split(';base64,', 1)
        mime = header[len('data:'):].lower()
        if mime not in ('image/png', 'image/jpeg', 'image/jpg', 'image/webp', 'image/gif'):
            return None
        try:
            raw_bytes = base64.b64decode(b64_payload.strip(), validate=True)
            if not raw_bytes:
                return None
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img.verify()
            # Re-encode non-PNG raster images to PNG for maximum xhtml2pdf/WeasyPrint compatibility
            if mime != 'image/png':
                with Image.open(io.BytesIO(raw_bytes)) as img:
                    png_buf = io.BytesIO()
                    img.convert('RGBA').save(png_buf, format='PNG')
                    encoded = base64.b64encode(png_buf.getvalue()).decode('ascii')
                    return f"data:image/png;base64,{encoded}"
            return candidate
        except Exception:
            logger.warning("Rejected invalid base64 graph_image in PDF exporter.")
            return None

    # Local image path support (only if file exists and is a valid raster image)
    if os.path.isfile(candidate):
        try:
            with open(candidate, 'rb') as f:
                raw_bytes = f.read()
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img.verify()
            with Image.open(io.BytesIO(raw_bytes)) as img:
                png_buf = io.BytesIO()
                img.convert('RGBA').save(png_buf, format='PNG')
                encoded = base64.b64encode(png_buf.getvalue()).decode('ascii')
                return f"data:image/png;base64,{encoded}"
        except Exception:
            logger.warning("Rejected unreadable local graph_image path in PDF exporter.")
            return None

    return None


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


def _extract_brace_arg(s, start_idx):
    """Extract content inside balanced {...} starting at start_idx."""
    if start_idx >= len(s) or s[start_idx] != '{':
        return None, start_idx
    depth = 0
    for idx in range(start_idx, len(s)):
        if s[idx] == '{':
            depth += 1
        elif s[idx] == '}':
            depth -= 1
            if depth == 0:
                return s[start_idx + 1:idx], idx + 1
    return None, start_idx


def _extract_paren_arg(s, start_idx):
    """Extract content inside balanced (...) starting at start_idx."""
    if start_idx >= len(s) or s[start_idx] != '(':
        return None, start_idx
    depth = 0
    for idx in range(start_idx, len(s)):
        if s[idx] == '(':
            depth += 1
        elif s[idx] == ')':
            depth -= 1
            if depth == 0:
                return s[start_idx + 1:idx], idx + 1
    return None, start_idx


def _replace_latex_command(s, cmd, arg_count, repl_fn):
    """Replace all occurrences of \\cmd{...} (with arg_count braced args) using balanced parsing."""
    needle = f'\\{cmd}'
    out = []
    i = 0
    n = len(s)
    while i < n:
        pos = s.find(needle, i)
        if pos == -1:
            out.append(s[i:])
            break
        after_cmd = pos + len(needle)
        # Ensure we didn't match a longer command prefix like \text vs \textbf
        if after_cmd < n and s[after_cmd].isalpha():
            out.append(s[i:after_cmd])
            i = after_cmd
            continue
        cursor = after_cmd
        while cursor < n and s[cursor].isspace():
            cursor += 1
        args = []
        valid = True
        for _ in range(arg_count):
            arg_val, next_cur = _extract_brace_arg(s, cursor)
            if arg_val is None:
                valid = False
                break
            args.append(arg_val)
            cursor = next_cur
            while cursor < n and s[cursor].isspace():
                cursor += 1
        if valid:
            out.append(s[i:pos])
            out.append(repl_fn(*args))
            i = cursor
        else:
            out.append(s[i:after_cmd])
            i = after_cmd
    return "".join(out)


def _needs_parens(expr_str):
    """Return True if a converted math fragment should be wrapped in parentheses for inline fractions."""
    plain = re.sub(r'<[^>]+>', '', expr_str).strip()
    if not plain:
        return False
    if plain.startswith('(') and plain.endswith(')'):
        return False
    return any(op in plain for op in (' ', '+', '-', '*', '/', '×', '÷'))


def _format_plain_math_fragment(text, inline_fractions=False):
    """Format a raw LaTeX/math fragment (after block environments are handled) into safe HTML."""
    if not text:
        return ""

    s = text

    # Convert \text{...}, \mathbf{...}, \mathrm{...}, \operatorname{...}
    for cmd in ('text', 'mathbf', 'mathrm', 'operatorname'):
        s = _replace_latex_command(
            s, cmd, 1,
            lambda inner: html.escape(inner, quote=False)
        )

    # Convert \frac{num}{den} (supports arbitrary nesting and braced exponents inside)
    def _repl_frac(num_raw, den_raw):
        n_html = format_math_html(num_raw, inline_fractions=inline_fractions, _inner=True)
        d_html = format_math_html(den_raw, inline_fractions=inline_fractions, _inner=True)
        if inline_fractions:
            n_fmt = f'({n_html})' if _needs_parens(n_html) else n_html
            d_fmt = f'({d_html})' if _needs_parens(d_html) else d_html
            return f'<span class="pdf-frac-inline">{n_fmt} / {d_fmt}</span>'
        return f'<span class="pdf-frac"><span class="pdf-num">{n_html}</span><span class="pdf-den">{d_html}</span></span>'

    s = _replace_latex_command(s, 'frac', 2, _repl_frac)

    # Convert \sqrt{expr}
    def _repl_sqrt(inner_raw):
        inner_html = format_math_html(inner_raw, inline_fractions=inline_fractions, _inner=True)
        if inline_fractions:
            return f'√({inner_html})'
        return f'<span class="pdf-sqrt"><span class="pdf-rad">√</span><span class="pdf-vinculum">{inner_html}</span></span>'

    s = _replace_latex_command(s, 'sqrt', 1, _repl_sqrt)

    # Convert plain sqrt(...) with balanced parens
    while 'sqrt(' in s:
        pos = s.find('sqrt(')
        inner_raw, end_idx = _extract_paren_arg(s, pos + 4)
        if inner_raw is None:
            break
        s = s[:pos] + _repl_sqrt(inner_raw) + s[end_idx:]

    # Escape any literal < or > (e.g. inequalities) without touching already-generated tags
    parts = re.split(r'(<[^>]+>)', s)
    escaped_parts = []
    for part in parts:
        if part.startswith('<') and part.endswith('>'):
            escaped_parts.append(part)
        else:
            part = part.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            escaped_parts.append(part)
    s = "".join(escaped_parts)

    # Replace LaTeX delimiters and spacing commands
    s = s.replace('\\left(', '(').replace('\\right)', ')')
    s = s.replace('\\left[', '[').replace('\\right]', ']')
    s = s.replace('\\left|', '|').replace('\\right|', '|')
    s = s.replace('\\left.', '').replace('\\right.', '')
    s = s.replace('\\qquad', '&nbsp;&nbsp;&nbsp;&nbsp;').replace('\\quad', '&nbsp;&nbsp;')
    s = s.replace('\\,', '&nbsp;').replace('\\:', '&nbsp;').replace('\\;', '&nbsp;')

    # Common LaTeX math symbols to HTML Unicode symbols
    symbol_map = [
        ('\\checkmark', '✓'),
        ('\\implies', '⟹'),
        ('\\Rightarrow', '⟹'),
        ('\\iff', '⟺'),
        ('\\Leftrightarrow', '⟺'),
        ('\\rightarrow', '→'),
        ('\\to', '→'),
        ('\\approx', '≈'),
        ('\\equiv', '≡'),
        ('\\pm', '±'),
        ('\\mp', '∓'),
        ('\\cdot', '·'),
        ('\\times', '×'),
        ('\\div', '÷'),
        ('\\leq', '≤'),
        ('\\le', '≤'),
        ('\\geq', '≥'),
        ('\\ge', '≥'),
        ('\\neq', '≠'),
        ('\\ne', '≠'),
        ('\\infty', '∞'),
        ('\\iiint', '∭'),
        ('\\iint', '∬'),
        ('\\int', '∫'),
        ('\\sum', '∑'),
        ('\\prod', '∏'),
        ('\\partial', '∂'),
        ('\\nabla', '∇'),
        ('\\notin', '∉'),
        ('\\in', '∈'),
        ('\\cup', '∪'),
        ('\\cap', '∩'),
        ('\\subset', '⊂'),
        ('\\forall', '∀'),
        ('\\exists', '∃'),
        ('\\alpha', 'α'),
        ('\\beta', 'β'),
        ('\\gamma', 'γ'),
        ('\\delta', 'δ'),
        ('\\theta', 'θ'),
        ('\\phi', 'φ'),
        ('\\lambda', 'λ'),
        ('\\mu', 'μ'),
        ('\\sigma', 'σ'),
        ('\\omega', 'ω'),
        ('\\pi', 'π'),
        ('\\Delta', 'Δ'),
        ('\\Sigma', 'Σ'),
        ('\\Omega', 'Ω'),
        ('\\lim', 'lim'),
        ('\\sin', 'sin'),
        ('\\cos', 'cos'),
        ('\\tan', 'tan'),
        ('\\sec', 'sec'),
        ('\\csc', 'csc'),
        ('\\cot', 'cot'),
        ('\\log', 'log'),
        ('\\ln', 'ln'),
        ('\\exp', 'exp'),
        ('\\det', 'det'),
    ]
    for latex_sym, uni_sym in symbol_map:
        s = s.replace(latex_sym, uni_sym)

    # Superscripts: ^{...} (balanced) and ^x / ^12
    while '^{' in s:
        pos = s.find('^{')
        inner_sup, end_idx = _extract_brace_arg(s, pos + 1)
        if inner_sup is None:
            break
        s = s[:pos] + f'<sup>{inner_sup}</sup>' + s[end_idx:]
    s = re.sub(r'\^(\d+|[a-zA-Z])', r'<sup>\1</sup>', s)

    # Subscripts: _{...} (balanced) and _1 / _i
    while '_{' in s:
        pos = s.find('_{')
        inner_sub, end_idx = _extract_brace_arg(s, pos + 1)
        if inner_sub is None:
            break
        s = s[:pos] + f'<sub>{inner_sub}</sub>' + s[end_idx:]
    s = re.sub(r'_(\d+|[a-zA-Z])', r'<sub>\1</sub>', s)

    # Convert inline variable+power shorthand like x2 -> x<sup>2</sup> outside HTML tags/entities/placeholders
    parts = re.split(r'(<[^>]+>|&[a-zA-Z0-9#]+;|@@APSTINBLOCK:\d+@@)', s)
    for idx in range(len(parts)):
        p = parts[idx]
        if not (p.startswith('<') or (p.startswith('&') and p.endswith(';')) or p.startswith('@@APSTINBLOCK:')):
            parts[idx] = re.sub(r'(?<=[a-zA-Z])(\d+)(?=[^0-9a-zA-Z<>]|$)', r'<sup>\1</sup>', p)
    s = "".join(parts)

    return s


def format_math_html(text, inline_fractions=False, _inner=False):
    """
    Convert LaTeX and raw mathematical expressions into HTML compatible with
    both WeasyPrint and xhtml2pdf.
    """
    if not text:
        return ""

    s = normalize_math_text(text)
    s = s.replace('\\[', '').replace('\\]', '').replace('\\(', '').replace('\\)', '')

    # Extract block environments (\begin{matrix/pmatrix/bmatrix} and \begin{aligned})
    # before running inline escaping so `&` and `\\` row/column delimiters are preserved.
    placeholders = {}
    counter = 0

    def _stash_matrix(m):
        nonlocal counter
        content = m.group(1)
        rows = [r.strip() for r in content.split('\\\\') if r.strip()]
        rows_html = []
        for r in rows:
            cols = [c.strip() for c in r.split('&')]
            cols_html = ''.join(
                f'<td>{format_math_html(c, inline_fractions=inline_fractions, _inner=True)}</td>'
                for c in cols
            )
            rows_html.append(f'<tr>{cols_html}</tr>')
        token = f'@@APSTINBLOCK:{counter}@@'
        counter += 1
        placeholders[token] = f'<table class="pdf-matrix" cellpadding="6" cellspacing="0">{"".join(rows_html)}</table>'
        return token

    def _stash_aligned(m):
        nonlocal counter
        content = m.group(1)
        rows = [r.strip() for r in content.split('\\\\') if r.strip()]
        rows_html = []
        for r in rows:
            cols = [c.strip() for c in r.split('&')]
            if len(cols) > 1:
                cols_html = ''.join(
                    f'<td class="pdf-aligned-cell">{format_math_html(c, inline_fractions=inline_fractions, _inner=True)}</td>'
                    for c in cols
                )
            else:
                cols_html = f'<td class="pdf-aligned-cell">{format_math_html(cols[0], inline_fractions=inline_fractions, _inner=True)}</td>'
            rows_html.append(f'<tr>{cols_html}</tr>')
        token = f'@@APSTINBLOCK:{counter}@@'
        counter += 1
        placeholders[token] = f'<table class="pdf-aligned" cellpadding="3" cellspacing="0">{"".join(rows_html)}</table>'
        return token

    s = re.sub(
        r'\\begin\{(?:pmatrix|bmatrix|matrix)\}(.*?)\\end\{(?:pmatrix|bmatrix|matrix)\}',
        _stash_matrix,
        s,
        flags=re.DOTALL
    )
    s = re.sub(
        r'\\begin\{aligned\*?\}(.*?)\\end\{aligned\*?\}',
        _stash_aligned,
        s,
        flags=re.DOTALL
    )

    formatted = _format_plain_math_fragment(s, inline_fractions=inline_fractions)
    for token, block_html in placeholders.items():
        formatted = formatted.replace(token, block_html)

    if _inner:
        return formatted
    return f'<span class="math-expression">{formatted}</span>'


def _prepare_template_context(data, inline_fractions=False, pdf_engine='weasyprint'):
    """Prepare sanitized template variables and CSS for the target PDF renderer."""
    raw_problem = data.get('problem', '')
    category = data.get('category', 'Mathematics') or 'Mathematics'
    raw_answer = data.get('answer', '')

    steps = data.get('steps', [])
    if isinstance(steps, str):
        try:
            steps = json.loads(steps)
        except Exception:
            steps = []

    formatted_steps = []
    if isinstance(steps, list):
        for s in steps:
            if isinstance(s, dict):
                step_copy = dict(s)
                expr = step_copy.get('expression') or step_copy.get('math') or ''
                step_copy['formatted_math'] = format_math_html(expr, inline_fractions=inline_fractions)
                formatted_steps.append(step_copy)

    problem = format_math_html(raw_problem, inline_fractions=inline_fractions)
    answer = format_math_html(raw_answer, inline_fractions=inline_fractions)

    ai_explanation = data.get('ai_explanation', {})
    if isinstance(ai_explanation, str):
        try:
            ai_explanation = json.loads(ai_explanation)
        except Exception:
            ai_explanation = {}
    if not isinstance(ai_explanation, dict):
        ai_explanation = {}

    execution_time_ms = data.get('execution_time_ms', 0)
    graph_image = validate_graph_image(data.get('graph_image'))

    ist_tz = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    now_ist = datetime.datetime.now(ist_tz)
    export_time_str = now_ist.strftime('%d %b %Y • %I:%M %p IST')

    css_path = os.path.join(os.path.dirname(__file__), '..', 'static', 'css', 'pdf.css')
    css_content = ""
    if os.path.isfile(css_path):
        with open(css_path, 'r', encoding='utf-8') as f:
            css_content = f.read()

    if pdf_engine == 'xhtml2pdf':
        extra_css = "\n".join([
            _build_xhtml2pdf_font_css(),
            '@page {',
            '    size: a4 portrait;',
            '    margin: 1.5cm 1.5cm 1.8cm 1.5cm;',
            '    @frame footer_frame {',
            '        -pdf-frame-content: footer_content;',
            '        left: 1.5cm;',
            '        right: 1.5cm;',
            '        bottom: 0.5cm;',
            '        height: 0.8cm;',
            '    }',
            '}',
        ])
        css_content = css_content + "\n" + extra_css
    else:
        css_content = css_content + "\n" + (
            '@page {\n'
            '    @bottom-left { content: "APSTIN Mathematical Solution Report"; font-size: 8.5pt; color: #64748b; }\n'
            '    @bottom-right { content: "Page " counter(page) " of " counter(pages); font-size: 8.5pt; color: #64748b; }\n'
            '}'
        )

    template_vars = dict(
        problem=problem,
        category=category,
        answer=answer,
        steps=formatted_steps,
        ai_explanation=ai_explanation,
        execution_time_ms=execution_time_ms,
        graph_image=graph_image,
        export_time=export_time_str,
        css_content=css_content,
        pdf_engine=pdf_engine,
    )
    if has_request_context():
        return render_template('export/solution_pdf.html', **template_vars)
    template = current_app.jinja_env.get_template('export/solution_pdf.html')
    return template.render(**template_vars)


def generate_solution_pdf(data):
    """
    Render templates/export/solution_pdf.html to PDF bytes using WeasyPrint first,
    falling back to xhtml2pdf when WeasyPrint or its native GTK dependencies are unavailable.
    """
    if not isinstance(data, dict):
        raise ValueError("Invalid solution data for PDF export.")

    pdf_bytes = None
    weasy_err = None

    # 1. Primary renderer: WeasyPrint
    try:
        from weasyprint import HTML
        rendered_html = _prepare_template_context(data, inline_fractions=False, pdf_engine='weasyprint')
        pdf_bytes = HTML(string=rendered_html).write_pdf()
        if pdf_bytes and pdf_bytes.startswith(b'%PDF'):
            return pdf_bytes
    except Exception as exc:
        weasy_err = exc
        logger.warning("WeasyPrint unavailable or failed (%s); falling back to xhtml2pdf.", exc)

    # 2. Windows-compatible fallback renderer: xhtml2pdf
    try:
        from xhtml2pdf import pisa
        rendered_html = _prepare_template_context(data, inline_fractions=True, pdf_engine='xhtml2pdf')
        out = io.BytesIO()
        pisa_status = pisa.CreatePDF(rendered_html, dest=out, encoding='utf-8')
        if pisa_status.err:
            raise RuntimeError(f"xhtml2pdf reported {pisa_status.err} rendering error(s).")
        pdf_bytes = out.getvalue()
    except Exception as fallback_err:
        logger.error("Both WeasyPrint (%s) and xhtml2pdf (%s) failed.", weasy_err, fallback_err)
        raise RuntimeError("PDF generation is currently unavailable. Please try again later.")

    if not pdf_bytes or len(pdf_bytes) == 0 or not pdf_bytes.startswith(b'%PDF'):
        logger.error("PDF output validation failed: empty or missing %PDF header.")
        raise RuntimeError("Generated PDF document was invalid or empty.")

    return pdf_bytes
