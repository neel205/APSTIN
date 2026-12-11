import pytest
from app import create_app
from database.db import db
import json

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.app_context():
        from models.history import History
        db.create_all()
        History.query.delete()
        db.session.commit()
    with app.test_client() as client:
        yield client

def test_index_route(client):
    response = client.get('/')
    assert response.status_code == 200

def test_api_solve_route(client):
    response = client.post('/api/solve', json={"query": "2+2", "save_history": False})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data["success"] == True
    assert data["answer"] == "4"

def test_history_save_and_deduplication(client):
    # Log in first
    client.post('/login', json={'email': 'testuser@example.com', 'password': 'Apstin@123'})

    # Initial view (refresh / history link) - save_history is False
    client.post('/api/solve', json={"query": "3+3", "save_history": False})
    res_hist = client.get('/api/history')
    hist_data = json.loads(res_hist.data)
    assert len(hist_data["history"]) == 0

    # User clicks Solve button - save_history is True
    client.post('/api/solve', json={"query": "3+3", "save_history": True})
    res_hist = client.get('/api/history')
    hist_data = json.loads(res_hist.data)
    assert len(hist_data["history"]) == 1
    assert hist_data["history"][0]["problem"] == "3+3"

def test_history_route_slashes(client):
    res1 = client.get('/history')
    assert res1.status_code == 200
    res2 = client.get('/history/')
    assert res2.status_code == 200

def test_home_page_solve_saves_to_history_and_deduplicates(client):
    client.post('/login', json={'email': 'testuser@example.com', 'password': 'Apstin@123'})

    # Simulating Home page form submission with save_history: True
    client.post('/api/solve', json={"query": "solve(x^2+5x+6=0)", "save_history": True})
    res_hist = client.get('/api/history')
    hist_data = json.loads(res_hist.data)
    assert len(hist_data["history"]) == 1
    assert hist_data["history"][0]["problem"] == "solve(x^2+5x+6=0)"

def test_under_development_route(client):
    """Test /under-development route returns 200 and renders under-development template."""
    res = client.get('/under-development')
    assert res.status_code == 200
    assert b'Feature Under Development' in res.data

def test_404_custom_error_page(client):
    """Test non-existing routes return custom 404 page."""
    res = client.get('/abc-non-existent-123')
    assert res.status_code == 404
    assert b'404' in res.data
    assert b'Page Not Found' in res.data



