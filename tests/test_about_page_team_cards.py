import pytest
from app import create_app
from database.db import db

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    with app.test_client() as client:
        yield client

def test_about_page_team_members_presence(client):
    """Verify that all 5 team members, IDs, roles, and descriptions exist on the About page."""
    response = client.get('/about')
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    # 1. Sheikh Salman
    assert "Sheikh Salman" in html
    assert "246490316195" in html
    assert "Founder" in html
    assert "Project conceptualization and development leadership." in html

    # 2. Sondha Jaydev
    assert "Sondha Jaydev" in html
    assert "246490316209" in html
    assert "Infrastructure Developer" in html
    assert "Database design, queries, data models" in html

    # 3. Vasaya Mahammadtaki
    assert "Vasaya Mahammadtaki" in html
    assert "246490316231" in html
    assert "Project" in html and "Developer" in html
    assert "Frontend layout, user experience, and interactive workspace" in html

    # 4. Dave Neel
    assert "Dave Neel" in html
    assert "246490316051" in html
    assert "Backend/API" in html
    assert "Server-side logic, REST APIs, authentication" in html

    # 5. Trivedi Darsh
    assert "Trivedi Darsh" in html
    assert "246490316214" in html
    assert "QA" in html and "Testing" in html
    assert "Quality assurance, bug verification, and cross-browser" in html

def test_about_page_team_cards_layout_classes(client):
    """Verify that team card HTML elements use avatar-content and avatar-role-badge classes."""
    response = client.get('/about')
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "avatar-card" in html
    assert "avatar-circle" in html
    assert "avatar-content" in html
    assert "avatar-role-badge" in html

def test_style_css_avatar_card_overflow_rules():
    """Verify that style.css contains robust text wrapping and min-width rules for team cards."""
    with open("static/css/style.css", "r", encoding="utf-8") as f:
        css_content = f.read()

    assert ".avatar-content" in css_content
    assert "min-width: 0;" in css_content
    assert ".avatar-role-badge" in css_content or ".avatar-card .badge" in css_content
    assert "white-space: normal" in css_content
    assert "overflow-wrap:" in css_content
