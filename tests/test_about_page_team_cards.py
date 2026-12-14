import pytest
from app import create_app
from config import Config
from database.db import db


class IsolatedTeamTestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


@pytest.fixture
def client():
    app = create_app(IsolatedTeamTestConfig)

    with app.app_context():
        db.create_all()

    with app.test_client() as client:
        yield client

def test_about_page_team_members_presence(client):
    """Verify that all 3 departments, 5 team members, and student IDs exist on the About page."""
    response = client.get('/about')
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    # Department headings
    assert "Frontend Development" in html
    assert "Backend Development" in html
    assert "Security &amp; Documentation" in html or "Security & Documentation" in html

    # 1. Frontend Development
    assert "Sheikh Salman" in html
    assert "246490316195" in html
    assert "Vasaya MahammadTaki" in html
    assert "246490316231" in html

    # 2. Backend Development
    assert "Sondha Jaydev" in html
    assert "246490316209" in html
    assert "Dave Neel" in html
    assert "246490316051" in html

    # 3. Security & Documentation
    assert "Trivedi Darsh" in html
    assert "246490316214" in html

    # Old individual roles removed
    for removed_role in (
        "Founder",
        "Backend Infrastructure Developer",
        "Project Developer",
        "Backend/API",
        "QA &amp; Testing",
    ):
        assert removed_role not in html

def test_about_page_team_cards_layout_classes(client):
    """Verify department team cards render cleanly without circular avatar elements or initials."""
    for path in ('/about', '/settings'):
        response = client.get(path)
        assert response.status_code == 200
        html = response.get_data(as_text=True)

        assert "avatar-circle" not in html
        assert "avatar-circle-sm" not in html
        for initials in (">SS<", ">SJ<", ">VM<", ">DN<", ">TD<"):
            assert initials not in html

    about_html = client.get('/about').get_data(as_text=True)
    assert "team-dept-card" in about_html
    assert "team-dept-title" in about_html
    assert "team-member-list" in about_html
    assert "team-member-item" in about_html

def test_style_css_avatar_card_overflow_rules():
    """Verify that style.css contains robust text wrapping and min-width rules for department cards."""
    with open("static/css/style.css", "r", encoding="utf-8") as f:
        css_content = f.read()

    assert ".team-dept-card" in css_content
    assert "min-width: 0;" in css_content
    assert "overflow-wrap:" in css_content
