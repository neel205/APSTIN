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
    # Simulating Home page form submission with save_history: True
    client.post('/api/solve', json={"query": "solve(x^2+5x+6=0)", "save_history": True})
    res_hist = client.get('/api/history')
    hist_data = json.loads(res_hist.data)
    assert len(hist_data["history"]) == 1
    assert hist_data["history"][0]["problem"] == "solve(x^2+5x+6=0)"

    # Refresh or repeat submit with identical problem - deduplication prevents new record
    client.post('/api/solve', json={"query": "solve(x^2+5x+6=0)", "save_history": True})
    res_hist2 = client.get('/api/history')
    hist_data2 = json.loads(res_hist2.data)
    assert len(hist_data2["history"]) == 1



