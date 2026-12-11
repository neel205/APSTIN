import pytest
from app import create_app

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_word_export_submitted_data(client):
    payload = {
        'problem': 'solve(x^2+5x+6=0)',
        'category': 'Algebra',
        'answer': 'x = -3, x = -2',
        'steps': [
            {'step_number': 1, 'title': 'Identify Equation', 'explanation': 'Quadratic polynomial', 'expression': 'x^2+5x+6=0'}
        ],
        'ai_explanation': {'formula_used': 'Quadratic Formula'},
        'execution_time_ms': 12.4
    }
    response = client.post('/api/export/word', json=payload)
    assert response.status_code == 200
    assert response.content_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    assert len(response.data) > 1000

def test_word_export_solution_id(client):
    client.post('/login', json={'email': 'testuser@example.com', 'password': 'Apstin@123'})
    r_solve = client.post('/api/solve', json={'query': 'solve(x^2+5x+6=0)'})
    assert r_solve.status_code == 200
    hid = r_solve.get_json().get('history_id')
    assert hid is not None

    response = client.post('/api/export/word', json={'solution_id': hid})
    assert response.status_code == 200
    assert response.content_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    assert len(response.data) > 1000

def test_pdf_export_submitted_data(client):
    payload = {
        'problem': 'integrate(x^2)',
        'category': 'Calculus',
        'answer': 'x^3/3',
        'steps': [
            {'step_number': 1, 'title': 'Power Rule for Integration', 'explanation': 'Increase power by 1 and divide by new power', 'expression': '\\int x^2 dx'}
        ],
        'ai_explanation': {'formula_used': 'Power Rule'},
        'execution_time_ms': 8.5
    }
    response = client.post('/api/export/pdf', json=payload)
    assert response.status_code == 200
    assert response.content_type == 'application/pdf'
    assert len(response.data) > 500

def test_pdf_export_solution_id(client):
    client.post('/login', json={'email': 'pdftestuser@example.com', 'password': 'Apstin@123'})
    r_solve = client.post('/api/solve', json={'query': 'diff(x^4)'})
    assert r_solve.status_code == 200
    hid = r_solve.get_json().get('history_id')
    assert hid is not None

    response = client.post('/api/export/pdf', json={'solution_id': hid})
    assert response.status_code == 200
    assert response.content_type == 'application/pdf'
    assert len(response.data) > 500

def test_history_pdf_export_dedicated_endpoint(client):
    """Test GET and POST /api/history/<id>/export/pdf with valid authenticated user."""
    email = 'hist_pdf_user@example.com'
    client.post('/register', json={'full_name': 'Hist PDF User', 'email': email, 'password': 'Apstin@123', 'confirm_password': 'Apstin@123'})
    client.post('/login', json={'email': email, 'password': 'Apstin@123'})

    solve_res = client.post('/api/solve', json={'query': 'solve(x^2 - 16 = 0)'})
    assert solve_res.status_code == 200
    hid = solve_res.get_json().get('history_id')
    assert hid is not None

    # Test POST
    res_post = client.post(f'/api/history/{hid}/export/pdf')
    assert res_post.status_code == 200
    assert res_post.content_type == 'application/pdf'
    assert 'attachment;' in res_post.headers.get('Content-Disposition', '')
    assert f'APSTIN_Solution_{hid}.pdf' in res_post.headers.get('Content-Disposition', '')
    assert len(res_post.data) > 500

    # Test GET
    res_get = client.get(f'/api/history/{hid}/export/pdf')
    assert res_get.status_code == 200
    assert res_get.content_type == 'application/pdf'
    assert len(res_get.data) > 500

def test_history_word_export_dedicated_endpoint(client):
    """Test GET and POST /api/history/<id>/export/word and verify document contents."""
    email = 'hist_word_user@example.com'
    client.post('/register', json={'full_name': 'Hist Word User', 'email': email, 'password': 'Apstin@123', 'confirm_password': 'Apstin@123'})
    client.post('/login', json={'email': email, 'password': 'Apstin@123'})

    solve_res = client.post('/api/solve', json={'query': 'solve(x^2 + 5x + 6 = 0)'})
    assert solve_res.status_code == 200
    hid = solve_res.get_json().get('history_id')
    assert hid is not None

    # Test POST
    res_post = client.post(f'/api/history/{hid}/export/word')
    assert res_post.status_code == 200
    assert res_post.content_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    assert 'attachment;' in res_post.headers.get('Content-Disposition', '')
    assert f'APSTIN_Solution_{hid}.docx' in res_post.headers.get('Content-Disposition', '')
    assert len(res_post.data) > 1000

    # Verify docx content contains problem and answer
    import docx
    import io
    doc = docx.Document(io.BytesIO(res_post.data))
    full_text = " ".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    assert "solve(x^2 + 5x + 6 = 0)" in full_text or "x² + 5x + 6 = 0" in full_text
    assert "-3" in full_text or "-2" in full_text

def test_history_export_unauthenticated(client):
    """Unauthenticated export requests must return 401."""
    pdf_res = client.post('/api/history/1/export/pdf')
    assert pdf_res.status_code == 401

    word_res = client.post('/api/history/1/export/word')
    assert word_res.status_code == 401

def test_history_export_nonexistent_id(client):
    """Exporting non-existent history record must return 404."""
    client.post('/login', json={'email': 'nonexist_tester@example.com', 'password': 'Apstin@123'})

    pdf_res = client.post('/api/history/999999/export/pdf')
    assert pdf_res.status_code == 404

    word_res = client.post('/api/history/999999/export/word')
    assert word_res.status_code == 404

def test_history_export_user_isolation(client):
    """User B must never be able to export User A's history record."""
    user_a = 'isolated_a@example.com'
    user_b = 'isolated_b@example.com'
    password = 'Apstin@123'

    # User A creates a solution
    client.post('/register', json={'full_name': 'User A', 'email': user_a, 'password': password, 'confirm_password': password})
    client.post('/login', json={'email': user_a, 'password': password})
    solve_a = client.post('/api/solve', json={'query': 'integrate(x^3)'})
    hid_a = solve_a.get_json().get('history_id')
    assert hid_a is not None

    # User B logs in and attempts to export User A's history record
    client.post('/register', json={'full_name': 'User B', 'email': user_b, 'password': password, 'confirm_password': password})
    client.post('/login', json={'email': user_b, 'password': password})

    # Export attempts must fail with 404
    pdf_attempt = client.post(f'/api/history/{hid_a}/export/pdf')
    assert pdf_attempt.status_code == 404

    word_attempt = client.post(f'/api/history/{hid_a}/export/word')
    assert word_attempt.status_code == 404
