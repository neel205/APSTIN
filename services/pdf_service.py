import io
import datetime
from flask import render_template

def generate_solution_pdf(data):
    """
    Renders templates/export/solution_pdf.html with solution details and converts it
    to PDF bytes using WeasyPrint (with xhtml2pdf fallback for cross-platform compatibility).
    """
    problem = data.get('problem', '')
    category = data.get('category', 'Mathematics')
    answer = data.get('answer', '')
    steps = data.get('steps', [])
    if isinstance(steps, str):
        import json
        try:
            steps = json.loads(steps)
        except Exception:
            steps = []
            
    ai_explanation = data.get('ai_explanation', {})
    if isinstance(ai_explanation, str):
        import json
        try:
            ai_explanation = json.loads(ai_explanation)
        except Exception:
            ai_explanation = {}

    execution_time_ms = data.get('execution_time_ms', 0)
    graph_image = data.get('graph_image')  # base64 data URL or image path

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
        steps=steps,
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
