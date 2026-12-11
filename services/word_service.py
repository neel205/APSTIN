import io
import os
import re
import base64
import datetime
import unicodedata
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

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

def clean_math_text_for_word(text):
    """Converts LaTeX and raw math strings into clean, readable text for Word documents."""
    if not text:
        return ""
    s = normalize_math_text(text)

    # Strip LaTeX delimiters if present
    s = s.replace('\\[', '').replace('\\]', '').replace('\\(', '').replace('\\)', '')
    s = s.replace('\\mathbf', '').replace('\\text', '')

    # Convert LaTeX fractions \frac{num}{den} -> (num) / (den)
    def repl_frac(m):
        n = clean_math_text_for_word(m.group(1))
        d = clean_math_text_for_word(m.group(2))
        return f"({n}) / ({d})"

    depth_limit = 0
    while '\\frac{' in s and depth_limit < 5:
        s = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', repl_frac, s)
        depth_limit += 1

    # Convert LaTeX sqrt
    def repl_sqrt(m):
        inner = clean_math_text_for_word(m.group(1))
        return f"√({inner})"

    depth_limit = 0
    while '\\sqrt{' in s and depth_limit < 5:
        s = re.sub(r'\\sqrt\{([^{}]+)\}', repl_sqrt, s)
        depth_limit += 1

    s = re.sub(r'sqrt\(([^()]+)\)', r'√(\1)', s)

    # Convert matrix environments to bracket text
    def repl_matrix(m):
        content = m.group(1)
        rows = [r.strip() for r in content.split('\\\\') if r.strip()]
        formatted_rows = []
        for r in rows:
            cols = [clean_math_text_for_word(c.strip()) for c in r.split('&')]
            formatted_rows.append("[" + ", ".join(cols) + "]")
        return "[ " + " | ".join(formatted_rows) + " ]"

    s = re.sub(r'\\begin\{(?:pmatrix|bmatrix|matrix)\}(.*?)\\end\{(?:pmatrix|bmatrix|matrix)\}', repl_matrix, s, flags=re.DOTALL)

    # Symbols
    s = s.replace('\\pm', '±').replace('\\cdot', '×').replace('\\times', '×').replace('\\div', '÷')
    s = s.replace('\\le', '≤').replace('\\ge', '≥').replace('\\neq', '≠').replace('\\infty', '∞')
    s = s.replace('\\int', '∫').replace('\\iint', '∬').replace('\\iiint', '∭')
    s = s.replace('\\sum', '∑').replace('\\prod', '∏').replace('\\lim', 'lim')
    s = s.replace('\\alpha', 'α').replace('\\beta', 'β').replace('\\gamma', 'γ').replace('\\theta', 'θ').replace('\\pi', 'π')

    # Unicode Superscripts mapping
    sup_map = str.maketrans("0123456789+-=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ")
    def repl_sup(m):
        val = m.group(1)
        return val.translate(sup_map)

    s = re.sub(r'\^\{([^}]+)\}', repl_sup, s)
    s = re.sub(r'\^(\d+)', repl_sup, s)
    s = re.sub(r'(?<=[a-zA-Z])(\d+)(?=[^0-9a-zA-Z<>]|$)', repl_sup, s)

    # Subscript mapping
    sub_map = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")
    def repl_sub(m):
        val = m.group(1)
        return val.translate(sub_map)

    s = re.sub(r'_\{([^}]+)\}', repl_sub, s)
    s = re.sub(r'_(\d+)', repl_sub, s)

    return s.strip()

def set_cell_background(cell, fill_hex):
    """Sets cell background color in docx table using XML shading."""
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets internal padding/margins for a table cell."""
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def generate_solution_docx(data):
    """Generates a professional Word document (.docx) from solution data."""
    doc = docx.Document()

    # Page Setup: A4 Portrait, 0.8 inch margins
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    # Base Style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    # Document Header Branding
    p_header = doc.add_paragraph()
    r_brand = p_header.add_run("APSTIN\n")
    r_brand.font.size = Pt(24)
    r_brand.font.bold = True
    r_brand.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)

    r_sub = p_header.add_run("Arithmetic Problem-Solving Tool for Intelligent Numbers")
    r_sub.font.size = Pt(10.5)
    r_sub.font.italic = True
    r_sub.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    p_header.paragraph_format.space_after = Pt(14)

    # Document Title & Category Meta Table
    raw_problem = data.get('problem', '')
    category = data.get('category', 'Mathematics')
    raw_answer = data.get('answer', '')

    ist_tz = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    now_ist = datetime.datetime.now(ist_tz)
    export_time_str = now_ist.strftime('%d %b %Y • %I:%M %p IST')

    meta_table = doc.add_table(rows=1, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_table.autofit = False

    cell_left = meta_table.cell(0, 0)
    cell_right = meta_table.cell(0, 1)
    cell_left.width = Inches(4.5)
    cell_right.width = Inches(2.17)

    p_meta_title = cell_left.paragraphs[0]
    r_title = p_meta_title.add_run("Mathematical Solution Report")
    r_title.font.size = Pt(14)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    p_meta_right = cell_right.paragraphs[0]
    p_meta_right.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_cat = p_meta_right.add_run(f"Category: {category}\n")
    r_cat.font.size = Pt(10)
    r_cat.font.bold = True
    r_cat.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)

    r_time = p_meta_right.add_run(export_time_str)
    r_time.font.size = Pt(9)
    r_time.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    # Problem Statement Section
    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    p_prob_lbl = doc.add_paragraph()
    r_plbl = p_prob_lbl.add_run("PROBLEM STATEMENT")
    r_plbl.font.size = Pt(9.5)
    r_plbl.font.bold = True
    r_plbl.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
    p_prob_lbl.paragraph_format.space_after = Pt(4)

    prob_table = doc.add_table(rows=1, cols=1)
    prob_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell_prob = prob_table.cell(0, 0)
    cell_prob.width = Inches(6.67)
    set_cell_background(cell_prob, "F8FAFC")
    set_cell_margins(cell_prob, top=140, bottom=140, left=180, right=180)

    p_prob_val = cell_prob.paragraphs[0]
    p_prob_val.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_prob = p_prob_val.add_run(clean_math_text_for_word(raw_problem))
    r_prob.font.size = Pt(15)
    r_prob.font.bold = True
    r_prob.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    # Step-by-Step Educational Derivation
    steps = data.get('steps', [])
    if isinstance(steps, str):
        import json
        try:
            steps = json.loads(steps)
        except Exception:
            steps = []

    if steps:
        p_step_hdr = doc.add_paragraph()
        p_step_hdr.paragraph_format.space_before = Pt(18)
        p_step_hdr.paragraph_format.space_after = Pt(8)
        r_sh = p_step_hdr.add_run("STEP-BY-STEP EDUCATIONAL DERIVATION")
        r_sh.font.size = Pt(10.5)
        r_sh.font.bold = True
        r_sh.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

        for idx, step in enumerate(steps):
            if not isinstance(step, dict):
                continue

            step_num = step.get('step_number') or (idx + 1)
            step_title = step.get('title') or f"Step {step_num}"
            step_expl = step.get('explanation') or step.get('description') or ""
            step_expr = step.get('expression') or step.get('math') or ""

            step_table = doc.add_table(rows=1, cols=1)
            step_table.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell_step = step_table.cell(0, 0)
            cell_step.width = Inches(6.67)
            set_cell_background(cell_step, "FFFFFF")
            set_cell_margins(cell_step, top=140, bottom=140, left=180, right=180)

            p_stitle = cell_step.paragraphs[0]
            r_sbadge = p_stitle.add_run(f"Step {step_num} — ")
            r_sbadge.font.size = Pt(11)
            r_sbadge.font.bold = True
            r_sbadge.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)

            r_stitle_text = p_stitle.add_run(step_title)
            r_stitle_text.font.size = Pt(11)
            r_stitle_text.font.bold = True
            r_stitle_text.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
            p_stitle.paragraph_format.space_after = Pt(4)

            if step_expl:
                p_expl = cell_step.add_paragraph()
                r_expl = p_expl.add_run(step_expl)
                r_expl.font.size = Pt(10)
                r_expl.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
                p_expl.paragraph_format.space_after = Pt(6)

            if step_expr:
                p_expr = cell_step.add_paragraph()
                p_expr.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_expr_box = cell_step.add_table(rows=1, cols=1)
                p_expr_box.alignment = WD_TABLE_ALIGNMENT.CENTER
                c_eb = p_expr_box.cell(0, 0)
                c_eb.width = Inches(6.2)
                set_cell_background(c_eb, "F8FAFC")
                set_cell_margins(c_eb, top=80, bottom=80, left=120, right=120)

                p_eb_val = c_eb.paragraphs[0]
                p_eb_val.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r_mexpr = p_eb_val.add_run(clean_math_text_for_word(step_expr))
                r_mexpr.font.size = Pt(12)
                r_mexpr.font.bold = True
                r_mexpr.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

            doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # Final Answer Box
    p_fa_space = doc.add_paragraph()
    p_fa_space.paragraph_format.space_before = Pt(12)

    final_table = doc.add_table(rows=1, cols=1)
    final_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell_final = final_table.cell(0, 0)
    cell_final.width = Inches(6.67)
    set_cell_background(cell_final, "F0FDF4")
    set_cell_margins(cell_final, top=160, bottom=160, left=200, right=200)

    p_flbl = cell_final.paragraphs[0]
    p_flbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_fl = p_flbl.add_run("✓ FINAL ANSWER")
    r_fl.font.size = Pt(10)
    r_fl.font.bold = True
    r_fl.font.color.rgb = RGBColor(0x15, 0x80, 0x3D)
    p_flbl.paragraph_format.space_after = Pt(4)

    p_fval = cell_final.add_paragraph()
    p_fval.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_fv = p_fval.add_run(clean_math_text_for_word(raw_answer))
    r_fv.font.size = Pt(18)
    r_fv.font.bold = True
    r_fv.font.color.rgb = RGBColor(0x16, 0x65, 0x34)

    # AI Insights Section (if available)
    ai_exp = data.get('ai_explanation', {})
    if isinstance(ai_exp, str):
        import json
        try:
            ai_exp = json.loads(ai_exp)
        except Exception:
            ai_exp = {}

    if isinstance(ai_exp, dict) and any(ai_exp.values()):
        doc.add_paragraph().paragraph_format.space_after = Pt(12)

        p_ai_lbl = doc.add_paragraph()
        r_ail = p_ai_lbl.add_run("AI SOLUTION INSIGHTS & STATISTICS")
        r_ail.font.size = Pt(10)
        r_ail.font.bold = True
        r_ail.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
        p_ai_lbl.paragraph_format.space_after = Pt(6)

        ai_table = doc.add_table(rows=0, cols=2)
        ai_table.alignment = WD_TABLE_ALIGNMENT.CENTER

        rows_to_add = [
            ("Formula Used", ai_exp.get('formula_used')),
            ("Why It Applies", ai_exp.get('why_it_applies')),
            ("Alternative Formulas", ai_exp.get('alternative_formulas')),
            ("Processing Time", f"{data.get('execution_time_ms')} ms" if data.get('execution_time_ms') else None)
        ]

        for label, val in rows_to_add:
            if not val or str(val).strip().lower() in ('none', 'null', 'undefined', 'n/a'):
                continue
            row_cells = ai_table.add_row().cells
            row_cells[0].width = Inches(2.0)
            row_cells[1].width = Inches(4.67)

            set_cell_background(row_cells[0], "F8FAFC")
            set_cell_margins(row_cells[0], top=80, bottom=80, left=120, right=120)
            set_cell_margins(row_cells[1], top=80, bottom=80, left=120, right=120)

            p_l = row_cells[0].paragraphs[0]
            r_l = p_l.add_run(label + ":")
            r_l.font.size = Pt(9.5)
            r_l.font.bold = True
            r_l.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

            p_v = row_cells[1].paragraphs[0]
            r_v = p_v.add_run(clean_math_text_for_word(str(val)))
            r_v.font.size = Pt(9.5)
            r_v.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    # Visualization Section (if graph_image exists)
    raw_graph_img = data.get('graph_image')
    if raw_graph_img and isinstance(raw_graph_img, str) and str(raw_graph_img).strip().lower() not in ('', 'none', 'null', 'undefined'):
        try:
            img_data = None
            if raw_graph_img.startswith('data:image'):
                b64_str = raw_graph_img.split(',', 1)[1]
                img_data = base64.b64decode(b64_str)
            elif os.path.exists(raw_graph_img):
                with open(raw_graph_img, 'rb') as f:
                    img_data = f.read()

            if img_data:
                doc.add_paragraph().paragraph_format.space_after = Pt(14)
                p_vis_lbl = doc.add_paragraph()
                r_vis = p_vis_lbl.add_run("VISUALIZATION")
                r_vis.font.size = Pt(10)
                r_vis.font.bold = True
                r_vis.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
                p_vis_lbl.paragraph_format.space_after = Pt(6)

                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run_img = p_img.add_run()
                run_img.add_picture(io.BytesIO(img_data), width=Inches(6.0))
        except Exception as err:
            print(f"Error adding graph image to Word document: {err}")

    # Document Footer
    doc.add_paragraph().paragraph_format.space_after = Pt(20)
    p_ftr = doc.add_paragraph()
    p_ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_ftr = p_ftr.add_run("Generated by APSTIN v2.0 Premium Mathematical Engine")
    r_ftr.font.size = Pt(9)
    r_ftr.font.italic = True
    r_ftr.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    # Save document to memory stream
    out_stream = io.BytesIO()
    doc.save(out_stream)
    return out_stream.getvalue()
