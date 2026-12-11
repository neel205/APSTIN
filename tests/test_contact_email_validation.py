import pytest
from app import create_app
from database.db import db
from models.contact_message import ContactMessage
from utils.helpers import is_valid_email

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    with app.test_client() as client:
        yield client

def test_is_valid_email_helper():
    """Verify that is_valid_email accepts valid email addresses and rejects invalid ones."""
    valid_emails = [
        "example@gmail.com",
        "john.doe@gmail.com",
        "student123@college.edu",
        "user_name@example.com"
    ]
    for email in valid_emails:
        assert is_valid_email(email) is True, f"Expected '{email}' to be valid"

    invalid_emails = [
        "example",
        "example@",
        "@gmail.com",
        "example@gmail",
        "example gmail.com",
        "example,com",
        "example@@gmail.com",
        "",
        "   "
    ]
    for email in invalid_emails:
        assert is_valid_email(email) is False, f"Expected '{email}' to be invalid"

def test_contact_page_html_attributes(client):
    """Verify that /contact route renders the form with all required HTML email input attributes."""
    response = client.get('/contact')
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert 'id="userEmail"' in html
    assert 'name="email"' in html
    assert 'type="email"' in html
    assert 'placeholder="name@example.com"' in html
    assert 'required' in html
    assert 'for="userEmail"' in html
    assert 'Please enter a valid email address.' in html

def test_guest_user_contact_message_storage(client):
    """Verify guest user contact message submission and database storage with user_id = None."""
    response = client.post('/api/contact', json={
        "name": "Guest Tester",
        "email": "guest@example.com",
        "message": "I have a feature request for APSTIN."
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert "Message sent successfully." in data["message"]

    # Verify record in database
    msg = ContactMessage.query.filter_by(email="guest@example.com").first()
    assert msg is not None
    assert msg.name == "Guest Tester"
    assert msg.email == "guest@example.com"
    assert msg.message == "I have a feature request for APSTIN."
    assert msg.user_id is None
    assert msg.created_at is not None

def test_authenticated_user_contact_message_storage(client):
    """Verify logged-in user contact message submission saves the authenticated user_id."""
    with client.session_transaction() as sess:
        sess["user"] = {
            "id": "usr-123456-uuid",
            "email": "loggeduser@example.com",
            "full_name": "Logged User"
        }

    response = client.post('/api/contact', json={
        "name": "Logged User",
        "email": "loggeduser@example.com",
        "message": "Reporting a bug in matrix solver."
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True

    # Verify record in database has user_id populated
    msg = ContactMessage.query.filter_by(email="loggeduser@example.com").first()
    assert msg is not None
    assert msg.name == "Logged User"
    assert msg.email == "loggeduser@example.com"
    assert msg.message == "Reporting a bug in matrix solver."
    assert msg.user_id == "usr-123456-uuid"

def test_contact_form_validation_missing_fields(client):
    """Verify that contact form submission rejects missing required fields."""
    # Missing name
    res1 = client.post('/api/contact', json={
        "name": "",
        "email": "valid@example.com",
        "message": "Valid message"
    })
    assert res1.status_code == 400

    # Missing email
    res2 = client.post('/api/contact', json={
        "name": "Valid Name",
        "email": "",
        "message": "Valid message"
    })
    assert res2.status_code == 400

    # Missing message
    res3 = client.post('/api/contact', json={
        "name": "Valid Name",
        "email": "valid@example.com",
        "message": ""
    })
    assert res3.status_code == 400

def test_contact_form_submission_invalid_emails(client):
    """Verify that contact form submission rejects invalid emails with status code 400."""
    invalid_emails = [
        "example",
        "example@",
        "@gmail.com",
        "example@gmail",
        "example,com",
        "example@@gmail.com"
    ]
    for email in invalid_emails:
        response = client.post('/api/contact', json={
            "name": "Test User",
            "email": email,
            "message": "Testing invalid email"
        })
        assert response.status_code == 400
        data = response.get_json()
        assert "Please enter a valid email address." in data["error"]
