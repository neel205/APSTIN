import base64
import io
import json
import pytest
from PIL import Image
from pypdf import PdfReader

from app import create_app
from config import Config
from database.db import db
from services.pdf_service import format_math_html, generate_solution_pdf, validate_graph_image


class IsolatedPdfTestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


@pytest.fixture
def app_ctx():
    app = create_app(IsolatedPdfTestConfig)
    with app.app_context():
        db.create_all()
        yield app


@pytest.fixture
def client(app_ctx):
    with app_ctx.test_client() as test_client:
        yield test_client


def _make_sample_png_data_uri(width=750, height=320):
    img = Image.new('RGB', (width, height), color=(37, 99, 235))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    b64 = base64.b64encode(buf.getvalue()).decode('ascii')
    return f"data:image/png;base64,{b64}"


def _extract_pdf_text_and_images(pdf_bytes):
    assert pdf_bytes.startswith(b'%PDF')
    assert len(pdf_bytes) > 500
    reader = PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) >= 1
    full_text = "\n".join((p.extract_text() or "") for p in reader.pages)
    total_images = sum(len(p.images) for p in reader.pages)
    return reader, full_text, total_images


def test_format_math_html_nested_fractions_aligned_text_and_symbols():
    nested = format_math_html(r'\frac{\frac{1}{2}}{x^{2} + 1}', inline_fractions=True)
    assert '1 / 2' in nested
    assert '<sup>2</sup>' in nested

    aligned = format_math_html(r'\begin{aligned} a &= 1, \quad b = 2 \\ c &= 3, \quad d = 4 \end{aligned}')
    assert '<table class="pdf-aligned"' in aligned
    assert '&nbsp;&nbsp;' in aligned

    check = format_math_html(r'\text{Verified: } x_{1} \le \sqrt{x^{2} + 1} \quad \checkmark', inline_fractions=True)
    assert 'Verified:' in check
    assert '<sub>1</sub>' in check
    assert '≤' in check
    assert '√(' in check
    assert '✓' in check


def test_pdf_arithmetic_solution(app_ctx):
    payload = {
        'problem': '125 + 39',
        'category': 'Arithmetic',
        'answer': '164',
        'steps': [
            {
                'step_number': 1,
                'title': 'Align Digits by Place Value',
                'explanation': 'Align numbers by place value.',
                'expression': r'\begin{matrix} & 125 \\ + & 39 \end{matrix}'
            },
            {
                'step_number': 2,
                'title': 'Verification',
                'explanation': 'Result verified.',
                'expression': r'125 + 39 = 164 \quad \checkmark'
            }
        ],
        'execution_time_ms': 4.2,
    }
    pdf_bytes = generate_solution_pdf(payload)
    _, text, _ = _extract_pdf_text_and_images(pdf_bytes)
    assert '125' in text
    assert '164' in text
    assert '✓' in text
    assert '■' not in text


def test_pdf_algebra_fractions_and_roots(app_ctx):
    payload = {
        'problem': 'solve(x^2 + 5x + 6 = 0)',
        'category': 'Algebra',
        'answer': 'x = -3, x = -2',
        'steps': [
            {
                'step_number': 1,
                'title': 'Quadratic Formula',
                'explanation': 'Apply quadratic formula with nested fraction check.',
                'expression': r'x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}'
            },
            {
                'step_number': 2,
                'title': 'Nested Fraction Example',
                'explanation': 'Nested fraction simplification.',
                'expression': r'\frac{\frac{1}{2}}{3} = \frac{1}{6}'
            }
        ],
        'ai_explanation': {'formula_used': 'Quadratic Formula', 'why_it_applies': 'Degree 2 polynomial'},
        'execution_time_ms': 9.1,
    }
    pdf_bytes = generate_solution_pdf(payload)
    _, text, _ = _extract_pdf_text_and_images(pdf_bytes)
    assert '±' in text
    assert '√' in text
    assert 'Quadratic Formula' in text
    assert '■' not in text


def test_pdf_matrix_solution(app_ctx):
    payload = {
        'problem': r'\det\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}',
        'category': 'Matrices',
        'answer': '-2',
        'steps': [
            {
                'step_number': 1,
                'title': 'Identify Matrix Elements',
                'explanation': 'Extract entries.',
                'expression': r'\begin{aligned} a &= 1, \quad b = 2 \\ c &= 3, \quad d = 4 \end{aligned}'
            },
            {
                'step_number': 2,
                'title': 'Evaluate Determinant',
                'explanation': 'Compute ad - bc.',
                'expression': r'(1 \times 4) - (2 \times 3) = 4 - 6 = -2'
            }
        ],
        'execution_time_ms': 6.5,
    }
    pdf_bytes = generate_solution_pdf(payload)
    _, text, _ = _extract_pdf_text_and_images(pdf_bytes)
    assert '×' in text
    assert '-2' in text
    assert r'\begin{aligned}' not in text
    assert r'\begin{bmatrix}' not in text
    assert '■' not in text


def test_pdf_calculus_integrals(app_ctx):
    payload = {
        'problem': 'integrate(x^2)',
        'category': 'Calculus',
        'answer': r'\frac{x^{3}}{3} + C',
        'steps': [
            {
                'step_number': 1,
                'title': 'Power Rule for Integration',
                'explanation': 'Increase exponent by 1 and divide by the new exponent.',
                'expression': r'\int x^n \, dx = \frac{x^{n+1}}{n+1} + C'
            },
            {
                'step_number': 2,
                'title': 'Verification',
                'explanation': 'Differentiate back.',
                'expression': r'\frac{d}{dx}\left(\frac{x^{3}}{3}\right) = x^{2} \quad \checkmark'
            }
        ],
        'execution_time_ms': 7.8,
    }
    pdf_bytes = generate_solution_pdf(payload)
    _, text, _ = _extract_pdf_text_and_images(pdf_bytes)
    assert '∫' in text
    assert '✓' in text
    assert '■' not in text


def test_pdf_long_multipage_solution(app_ctx):
    steps = [
        {
            'step_number': i,
            'title': f'Derivation Step {i}',
            'explanation': f'Detailed transformation for step {i} verifying multi-page pagination.',
            'expression': rf'x_{{{i}}} = \frac{{{i} \cdot \alpha + \beta}}{{{i + 1}}}'
        }
        for i in range(1, 26)
    ]
    payload = {
        'problem': 'Multi-page symbolic derivation test',
        'category': 'Algebra',
        'answer': 'x = 25',
        'steps': steps,
        'execution_time_ms': 15.0,
    }
    pdf_bytes = generate_solution_pdf(payload)
    reader, text, _ = _extract_pdf_text_and_images(pdf_bytes)
    assert len(reader.pages) >= 2
    assert 'Derivation Step 1' in text
    assert 'Derivation Step 25' in text
    assert 'Page 1 of' in text


def test_pdf_without_graph(app_ctx):
    payload = {
        'problem': '2 + 2',
        'category': 'Arithmetic',
        'answer': '4',
        'steps': [{'step_number': 1, 'title': 'Add', 'explanation': 'Sum numbers.', 'expression': '2 + 2 = 4'}],
        'graph_image': None,
    }
    pdf_bytes = generate_solution_pdf(payload)
    _, text, total_images = _extract_pdf_text_and_images(pdf_bytes)
    assert 'VISUALIZATION' not in text.upper()
    assert total_images == 0


def test_pdf_with_valid_png_graph(app_ctx):
    payload = {
        'problem': 'x^2',
        'category': 'Algebra',
        'answer': 'x^2',
        'steps': [{'step_number': 1, 'title': 'Expression', 'explanation': 'Quadratic curve.', 'expression': 'f(x) = x^2'}],
        'graph_image': _make_sample_png_data_uri(750, 320),
    }
    pdf_bytes = generate_solution_pdf(payload)
    _, text, total_images = _extract_pdf_text_and_images(pdf_bytes)
    assert 'VISUALIZATION' in text.upper()
    assert total_images >= 1


def test_pdf_rejects_raw_plotly_json_and_invalid_graph_data(app_ctx):
    plotly_json = json.dumps({'data': [{'x': [1, 2, 3], 'y': [1, 4, 9]}], 'layout': {'title': 'Test'}})
    assert validate_graph_image(plotly_json) is None
    assert validate_graph_image('data:image/png;base64,!!!not-base64!!!') is None
    assert validate_graph_image('data:image/svg+xml;base64,PHN2Zz4=') is None

    payload = {
        'problem': 'x^2',
        'category': 'Algebra',
        'answer': 'x^2',
        'steps': [{'step_number': 1, 'title': 'Expression', 'explanation': 'Quadratic curve.', 'expression': 'x^2'}],
        'graph_image': plotly_json,
    }
    pdf_bytes = generate_solution_pdf(payload)
    _, text, total_images = _extract_pdf_text_and_images(pdf_bytes)
    assert 'VISUALIZATION' not in text.upper()
    assert total_images == 0


def test_export_pdf_route_and_sanitized_failure(client, monkeypatch):
    res_ok = client.post('/api/export/pdf', json={
        'problem': '3 * 7',
        'category': 'Arithmetic',
        'answer': '21',
        'steps': [{'step_number': 1, 'title': 'Multiply', 'explanation': 'Compute product.', 'expression': '3 * 7 = 21'}],
    })
    assert res_ok.status_code == 200
    assert res_ok.content_type == 'application/pdf'
    assert res_ok.data.startswith(b'%PDF')

    # Simulate both engines failing; ensure response does not leak filesystem paths or secrets
    import builtins
    real_import = builtins.__import__

    def _block_pdf_engines(name, *args, **kwargs):
        if name in ('weasyprint', 'xhtml2pdf'):
            raise ImportError(r'C:\secret\internal\path\missing_lib.dll')
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', _block_pdf_engines)
    res_err = client.post('/api/export/pdf', json={
        'problem': '1 + 1',
        'category': 'Arithmetic',
        'answer': '2',
        'steps': [],
    })
    assert res_err.status_code == 500
    err_msg = res_err.get_json().get('error', '')
    assert 'C:\\' not in err_msg
    assert 'missing_lib.dll' not in err_msg
