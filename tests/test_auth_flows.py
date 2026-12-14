from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest

from app import create_app


@pytest.fixture
def live_like_app():
    """Creates a Flask app instance with an in-memory SQLite DB and TESTING=False for Supabase auth mocking."""
    app = create_app()
    app.config["TESTING"] = False
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SECRET_KEY"] = "test-isolated-secret-key"
    return app


def _make_fake_user(uid="uid-test-1", email="isolated@example.com", full_name="Isolated User", identities=None, provider="email"):
    if identities is None:
        identities = [{"id": uid}]
    return SimpleNamespace(
        id=uid,
        email=email,
        user_metadata={"full_name": full_name},
        app_metadata={"provider": provider},
        created_at="2026-12-14T00:00:00Z",
        identities=identities,
    )


def test_new_user_registration_and_error_classification(live_like_app):
    """Test new user registration, invalid email rejection, and accurate Supabase error mapping."""
    mock_auth_client = MagicMock()
    mock_auth_client.auth.sign_up.return_value = SimpleNamespace(
        user=_make_fake_user(),
        session=None,
    )

    with live_like_app.test_client() as client:
        with patch("routes.auth_routes.check_active_email_exists", return_value=False), \
             patch("routes.auth_routes.create_supabase_auth_client", return_value=mock_auth_client):
            res = client.post("/register", json={
                "full_name": "Isolated User",
                "email": "isolated@example.com",
                "password": "StrongPassword@123",
                "confirm_password": "StrongPassword@123",
            })
            assert res.status_code == 200
            data = res.get_json()
            assert data["success"] is True
            assert data["need_confirmation"] is True

            # Invalid email format should return 400
            bad_email_res = client.post("/register", json={
                "full_name": "Bad Email",
                "email": "not-an-email",
                "password": "StrongPassword@123",
                "confirm_password": "StrongPassword@123",
            })
            assert bad_email_res.status_code == 400
            assert "valid email" in bad_email_res.get_json()["error"].lower()

            # Supabase rate-limit exception should NOT display misleading credentials error
            rate_err = Exception("email rate limit exceeded")
            rate_err.code = "over_email_send_rate_limit"
            mock_auth_client.auth.sign_up.side_effect = rate_err
            rate_res = client.post("/register", json={
                "full_name": "Rate Limited",
                "email": "ratelimit@example.com",
                "password": "StrongPassword@123",
                "confirm_password": "StrongPassword@123",
            })
            assert rate_res.status_code == 429
            assert "credentials" not in rate_res.get_json()["error"].lower()
            assert "too many confirmation emails" in rate_res.get_json()["error"].lower()


def test_duplicate_email_registration_handled(live_like_app):
    """Duplicate email is rejected whether detected in profiles or via empty Supabase identities."""
    with live_like_app.test_client() as client:
        with patch("routes.auth_routes.check_active_email_exists", return_value=True):
            res = client.post("/register", json={
                "full_name": "Duplicate User",
                "email": "dup@example.com",
                "password": "StrongPassword@123",
                "confirm_password": "StrongPassword@123",
            })
            assert res.status_code == 400
            assert "already exists" in res.get_json()["error"].lower()

        mock_auth_client = MagicMock()
        mock_auth_client.auth.sign_up.return_value = SimpleNamespace(
            user=_make_fake_user(identities=[]),
            session=None,
        )
        with patch("routes.auth_routes.check_active_email_exists", return_value=False), \
             patch("routes.auth_routes.create_supabase_auth_client", return_value=mock_auth_client):
            res2 = client.post("/register", json={
                "full_name": "Duplicate User",
                "email": "dup2@example.com",
                "password": "StrongPassword@123",
                "confirm_password": "StrongPassword@123",
            })
            assert res2.status_code == 400
            assert "already exists" in res2.get_json()["error"].lower()


def test_valid_login_session_persistence_protected_pages_and_logout(live_like_app):
    """Verify login, invalid password, session persistence, protected page access, and logout."""
    mock_auth_client = MagicMock()
    user_obj = _make_fake_user(uid="uid-login-1", email="validuser@example.com", full_name="Valid User")
    session_obj = SimpleNamespace(access_token="valid-access-jwt", refresh_token="valid-refresh-jwt")

    with live_like_app.test_client() as client:
        # Protected pages before login
        assert client.get("/profile", follow_redirects=False).status_code == 302
        assert client.get("/api/history").status_code == 401

        # Invalid password handling
        inv_err = Exception("Invalid login credentials")
        inv_err.code = "invalid_credentials"
        mock_auth_client.auth.sign_in_with_password.side_effect = inv_err
        with patch("routes.auth_routes.create_supabase_auth_client", return_value=mock_auth_client):
            bad_login = client.post("/login", json={"email": "validuser@example.com", "password": "WrongPassword@1"})
            assert bad_login.status_code == 400
            assert bad_login.get_json()["error"] == "Invalid email or password."

        # Unconfirmed email handling
        unconf_err = Exception("Email not confirmed")
        unconf_err.code = "email_not_confirmed"
        mock_auth_client.auth.sign_in_with_password.side_effect = unconf_err
        with patch("routes.auth_routes.create_supabase_auth_client", return_value=mock_auth_client):
            unconf_login = client.post("/login", json={"email": "validuser@example.com", "password": "StrongPassword@123"})
            assert unconf_login.status_code == 400
            assert unconf_login.get_json()["need_confirmation"] is True

        # Valid login
        mock_auth_client.auth.sign_in_with_password.side_effect = None
        mock_auth_client.auth.sign_in_with_password.return_value = SimpleNamespace(user=user_obj, session=session_obj)
        with patch("routes.auth_routes.create_supabase_auth_client", return_value=mock_auth_client), \
             patch("routes.auth_routes.get_user_profile", return_value={"full_name": "Valid User", "provider": "email"}):
            ok_login = client.post("/login", json={"email": "validuser@example.com", "password": "StrongPassword@123"})
            assert ok_login.status_code == 200
            assert ok_login.get_json()["success"] is True

        # Session persistence across requests & protected page access
        prof_res = client.get("/profile", follow_redirects=False)
        assert prof_res.status_code == 200
        assert "Valid User" in prof_res.get_data(as_text=True)

        # Logout clears session & restores protection
        logout_res = client.post("/logout", headers={"Content-Type": "application/json"})
        assert logout_res.status_code == 200
        assert logout_res.get_json()["success"] is True
        assert client.get("/profile", follow_redirects=False).status_code == 302
        assert client.get("/api/history").status_code == 401


def test_social_login_options_removed_and_callback_preserved(live_like_app):
    """Verify Google/Apple login options and OAuth initiation routes are removed while /auth/callback still works."""
    with live_like_app.test_client() as client:
        for path in ("/login", "/register"):
            res = client.get(path)
            assert res.status_code == 200
            html = res.get_data(as_text=True)
            assert "Continue with Google" not in html
            assert "Continue with Apple" not in html
            assert "handleSocialAuth" not in html
            assert "bi-apple" not in html
            assert ">OR<" not in html

        # Removed OAuth initiation routes
        assert client.get("/auth/oauth/google").status_code == 404
        assert client.get("/auth/oauth/apple").status_code == 404

        # Callback with valid verified token establishes session (e.g. email confirmation)
        confirmed_user = _make_fake_user(uid="uid-email", email="email@example.com", full_name="Email User", provider="email")
        with patch("routes.auth_routes.get_supabase_client", return_value=MagicMock()), \
             patch("routes.auth_routes.get_user_by_token", return_value=confirmed_user), \
             patch("routes.auth_routes.get_user_profile", return_value={"full_name": "Email User", "provider": "email"}):
            cb_ok = client.post("/auth/callback", json={"access_token": "verified-jwt", "refresh_token": "refresh-jwt"})
            assert cb_ok.status_code == 200
            cb_data = cb_ok.get_json()
            assert cb_data["success"] is True
            assert cb_data["user"]["auth_provider"] == "email"

        # Callback rejects unverified token when Supabase is active
        with patch("routes.auth_routes.get_supabase_client", return_value=MagicMock()), \
             patch("routes.auth_routes.get_user_by_token", return_value=None):
            cb_bad = client.post("/auth/callback", json={"access_token": "forged-jwt", "user": {"id": "attacker"}})
            assert cb_bad.status_code == 401
