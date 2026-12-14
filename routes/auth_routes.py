import logging
from flask import Blueprint, request, render_template, redirect, url_for, jsonify, session
import time
from services.supabase_service import (
    get_supabase_client,
    create_supabase_auth_client,
    get_supabase_auth_settings,
    update_user_profile,
    get_user_profile,
    check_active_email_exists,
)
from services.auth_service import get_current_user, login_required, set_user_session, clear_user_session, get_user_by_token
from utils.helpers import is_valid_email

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)


def _classify_supabase_auth_error(err: Exception, context: str = "login") -> tuple[int, dict]:
    """Maps Supabase GoTrue error codes/messages to accurate, user-safe HTTP responses."""
    code = (getattr(err, "code", "") or "").strip().lower()
    msg = str(err).strip().lower()

    if context == "register":
        if code == "user_already_exists" or "already registered" in msg or "already exists" in msg:
            return 400, {"error": "An account with this email already exists. Please log in instead."}
        if code == "over_email_send_rate_limit" or "rate limit" in msg:
            return 429, {
                "error": "Too many confirmation emails were requested recently. Please wait a bit before registering again or check your inbox for an earlier link."
            }
        if code == "email_address_invalid" or "invalid format" in msg or "unable to validate email" in msg:
            return 400, {"error": "Please enter a valid email address."}
        if code == "weak_password" or "password" in msg:
            return 400, {"error": "Password does not meet security requirements. Please choose a stronger password."}
        if code == "signup_disabled" or "signups not allowed" in msg:
            return 403, {"error": "New registrations are currently disabled."}
        if "error sending confirmation" in msg or "smtp" in msg:
            return 503, {"error": "Verification email service is temporarily unavailable. Please try again shortly."}
        if "timed out" in msg or "connection" in msg or "unreachable" in msg:
            return 503, {"error": "Authentication service is temporarily unavailable. Please try again."}
        return 400, {"error": "Unable to complete registration. Please check your details and try again."}

    if code == "email_not_confirmed" or "email not confirmed" in msg:
        return 400, {
            "error": "Please verify your email address before logging in. Check your inbox or click Resend Confirmation.",
            "need_confirmation": True,
        }
    if code == "over_request_rate_limit" or "rate limit" in msg:
        return 429, {"error": "Too many login attempts. Please wait a moment and try again."}
    if "timed out" in msg or "connection" in msg or "unreachable" in msg:
        return 503, {"error": "Authentication service is temporarily unavailable. Please try again."}
    return 400, {"error": "Invalid email or password."}


def _build_session_user_dict(user_obj, db_profile: dict = None, default_provider: str = "email") -> dict:
    from datetime import datetime, timezone
    db_profile = db_profile or {}
    meta = getattr(user_obj, "user_metadata", {}) or {}
    app_meta = getattr(user_obj, "app_metadata", {}) or {}
    created_at_val = (
        getattr(user_obj, "created_at", None)
        or db_profile.get("created_at")
        or datetime.now(timezone.utc).isoformat()
    )
    return {
        "id": str(user_obj.id),
        "email": getattr(user_obj, "email", None) or db_profile.get("email", ""),
        "full_name": db_profile.get("full_name") or meta.get("full_name") or meta.get("name") or "APSTIN User",
        "avatar_url": db_profile.get("avatar_url") or meta.get("avatar_url") or meta.get("picture") or "",
        "auth_provider": db_profile.get("provider") or db_profile.get("auth_provider") or app_meta.get("provider") or default_provider,
        "created_at": created_at_val,
    }

import re

def validate_password_strength(password: str) -> tuple[bool, str]:
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter (A-Z)."
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter (a-z)."
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number (0-9)."
    if not re.search(r'[!@#$%^&*(),.?":{}|<>\-_+=\[\]\\\/]', password):
        return False, "Password must contain at least one special character."
    return True, ""

_mock_active_users = {}  # {email: user_dict}
_mock_deleted_emails = set()  # set of deleted emails in local mock mode

def is_mock_email_active(email: str) -> bool:
    return email.strip().lower() in _mock_active_users

def register_mock_user(email: str, full_name: str) -> dict:
    from datetime import datetime, timezone
    email_clean = email.strip().lower()
    _mock_deleted_emails.discard(email_clean)
    user_dict = {
        "id": f"dev-{hash(email_clean + str(time.time()))}",
        "email": email_clean,
        "full_name": full_name or "APSTIN User",
        "avatar_url": "",
        "auth_provider": "email",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    _mock_active_users[email_clean] = user_dict
    return user_dict

def delete_mock_user(email: str):
    email_clean = email.strip().lower() if email else ""
    if email_clean in _mock_active_users:
        del _mock_active_users[email_clean]
    if email_clean:
        _mock_deleted_emails.add(email_clean)

@auth_bp.route('/register', methods=['GET', 'POST'], strict_slashes=False)
def register():
    if request.method == 'GET':
        if get_current_user():
            return redirect(url_for('main.dashboard'))
        return render_template('register.html')

    data = request.get_json(silent=True) or request.form
    full_name = data.get('full_name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    confirm_password = data.get('confirm_password', '')

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    if not is_valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    if password != confirm_password:
        return jsonify({"error": "Passwords do not match."}), 400

    is_valid, err_msg = validate_password_strength(password)
    if not is_valid:
        return jsonify({"error": err_msg}), 400

    # 1. Check if an active account already exists for this email
    if check_active_email_exists(email) or is_mock_email_active(email):
        return jsonify({"error": "An account with this email already exists. Please log in instead."}), 400

    auth_client = create_supabase_auth_client()
    if auth_client:
        try:
            callback_url = url_for('auth.auth_callback', _external=True)
            res = auth_client.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {
                        "full_name": full_name or "APSTIN User"
                    },
                    "email_redirect_to": callback_url
                }
            })
            if res and res.user:
                identities = getattr(res.user, "identities", None)
                if identities is not None and len(identities) == 0:
                    return jsonify({
                        "error": "An account with this email already exists. Please log in instead or confirm your email."
                    }), 400

                if getattr(res, "session", None):
                    db_profile = get_user_profile(res.user.id) or {}
                    user_dict = _build_session_user_dict(res.user, db_profile, "email")
                    set_user_session(user_dict, res.session.access_token, res.session.refresh_token)
                    return jsonify({
                        "success": True,
                        "need_confirmation": False,
                        "email": email,
                        "user": user_dict,
                        "redirect": url_for('main.dashboard'),
                        "message": "Registration successful."
                    })

                return jsonify({
                    "success": True,
                    "need_confirmation": True,
                    "email": email,
                    "message": "Registration successful. Please check your email to confirm your account."
                })

            return jsonify({"error": "Unable to complete registration right now. Please try again."}), 400
        except Exception as e:
            logger.error(f"Supabase sign_up error ({type(e).__name__}): {e}")
            status_code, payload = _classify_supabase_auth_error(e, context="register")
            return jsonify(payload), status_code

    # Local fallback for development/testing when Supabase is unconfigured
    mock_user = register_mock_user(email, full_name)
    set_user_session(mock_user)
    return jsonify({"success": True, "need_confirmation": True, "email": email})

@auth_bp.route('/login', methods=['GET', 'POST'], strict_slashes=False)
def login():
    raw_next = request.args.get('next', '').strip()
    next_url = raw_next if (raw_next.startswith('/') and not raw_next.startswith('/login') and not raw_next.startswith('/register') and not raw_next.startswith('/logout')) else None

    if request.method == 'GET':
        if get_current_user():
            if next_url:
                return redirect(next_url)
            return redirect(url_for('main.dashboard'))
        return render_template('login.html')

    data = request.get_json(silent=True) or request.form
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    target_redirect = next_url or url_for('main.dashboard')

    auth_client = create_supabase_auth_client()
    if auth_client:
        try:
            res = auth_client.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            if res and res.user and res.session:
                user_obj = res.user
                db_profile = get_user_profile(user_obj.id) or {}
                user_dict = _build_session_user_dict(user_obj, db_profile, "email")
                set_user_session(user_dict, res.session.access_token, res.session.refresh_token)
                return jsonify({"success": True, "user": user_dict, "redirect": target_redirect})
            return jsonify({"error": "Invalid email or password."}), 400
        except Exception as e:
            logger.error(f"Supabase sign_in error ({type(e).__name__}): {e}")
            status_code, payload = _classify_supabase_auth_error(e, context="login")
            if payload.get("need_confirmation"):
                payload["email"] = email
            return jsonify(payload), status_code

    # Local fallback for development testing
    if email in _mock_deleted_emails:
        return jsonify({"error": "Invalid email or password."}), 400

    if not is_mock_email_active(email):
        register_mock_user(email, "APSTIN User")

    mock_user = _mock_active_users[email]
    set_user_session(mock_user)
    return jsonify({"success": True, "user": mock_user, "redirect": target_redirect})

@auth_bp.route('/logout', methods=['GET', 'POST'], strict_slashes=False)
def logout():
    clear_user_session()
    session.pop("oauth_code_verifier", None)
    if request.is_json or request.headers.get('Content-Type') == 'application/json' or request.headers.get('Accept') == 'application/json':
        return jsonify({"success": True, "redirect": url_for('main.index')})
    return redirect(url_for('main.index'))

@auth_bp.route('/profile', methods=['GET', 'POST'], strict_slashes=False)
@login_required
def profile():
    user = get_current_user()
    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form
        full_name = data.get('full_name', '').strip()
        avatar_url = data.get('avatar_url', '').strip()

        updates = {}
        if full_name:
            updates['full_name'] = full_name
            user['full_name'] = full_name
        if avatar_url:
            updates['avatar_url'] = avatar_url
            user['avatar_url'] = avatar_url

        if updates:
            update_user_profile(user['id'], updates)
            set_user_session(user)
            return jsonify({"success": True, "user": user, "message": "Profile updated successfully."})
        return jsonify({"success": True, "user": user})

    return render_template('profile.html', user=user)

@auth_bp.route('/delete-account', methods=['POST'])
@login_required
def delete_account():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = user.get("id")
    from services.supabase_service import delete_user_account_from_supabase, get_supabase_client

    delete_user_account_from_supabase(user_id)
    delete_mock_user(user.get("email", ""))

    clear_user_session()
    session.pop("oauth_code_verifier", None)

    return jsonify({
        "success": True,
        "message": "Your account and solution history have been permanently deleted.",
        "redirect": url_for('main.index')
    })


@auth_bp.route('/auth/callback', methods=['GET', 'POST'])
def auth_callback():
    """Handles OAuth redirects (Google/Apple) and email confirmation callbacks."""
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        access_token = data.get('access_token')
        refresh_token = data.get('refresh_token')
        client_user = data.get('user') or {}
        supabase_active = get_supabase_client() is not None

        if supabase_active:
            if not access_token:
                return jsonify({"error": "Missing authentication access token."}), 401
            user_obj = get_user_by_token(access_token)
            if not user_obj:
                return jsonify({"error": "Invalid or expired authentication token."}), 401
            db_profile = get_user_profile(user_obj.id) or {}
            user_dict = _build_session_user_dict(user_obj, db_profile, "oauth")
            set_user_session(user_dict, access_token, refresh_token)
            return jsonify({"success": True, "user": user_dict, "redirect": url_for('main.dashboard')})

        # Offline / TESTING fallback when Supabase is disabled
        if access_token or client_user:
            user_id = str(client_user.get("id") or "")
            user_email = client_user.get("email") or ""

            if not user_id and access_token:
                try:
                    import base64, json
                    parts = access_token.split(".")
                    if len(parts) >= 2:
                        payload_b64 = parts[1] + "=="
                        payload_json = base64.urlsafe_b64decode(payload_b64.encode('utf-8')).decode('utf-8')
                        payload = json.loads(payload_json)
                        user_id = str(payload.get("sub") or "")
                        user_email = payload.get("email") or user_email
                except Exception as jwt_err:
                    logger.warning(f"JWT decode fallback warning: {jwt_err}")

            if user_id:
                meta = client_user.get("user_metadata") or {}
                app_meta = client_user.get("app_metadata") or {}
                from datetime import datetime, timezone
                created_at_val = client_user.get("created_at") or datetime.now(timezone.utc).isoformat()
                user_dict = {
                    "id": str(user_id),
                    "email": user_email,
                    "full_name": meta.get("full_name") or meta.get("name") or client_user.get("full_name") or "APSTIN User",
                    "avatar_url": meta.get("avatar_url") or meta.get("picture") or client_user.get("avatar_url") or "",
                    "auth_provider": app_meta.get("provider") or client_user.get("auth_provider") or "oauth",
                    "created_at": created_at_val
                }
                set_user_session(user_dict, access_token, refresh_token)
                return jsonify({"success": True, "user": user_dict, "redirect": url_for('main.dashboard')})
        return jsonify({"error": "Invalid auth token"}), 400

    # GET callback handling for OAuth errors or server-initiated PKCE code exchange
    oauth_error = request.args.get("error_description") or request.args.get("error")
    if oauth_error:
        return redirect(url_for("auth.login", oauth_error=oauth_error))

    auth_code = request.args.get("code")
    code_verifier = session.pop("oauth_code_verifier", None)
    if auth_code and code_verifier:
        auth_client = create_supabase_auth_client()
        if auth_client:
            try:
                res = auth_client.auth.exchange_code_for_session({
                    "auth_code": auth_code,
                    "code_verifier": code_verifier
                })
                if res and res.user and res.session:
                    db_profile = get_user_profile(res.user.id) or {}
                    user_dict = _build_session_user_dict(res.user, db_profile, "oauth")
                    set_user_session(user_dict, res.session.access_token, res.session.refresh_token)
                    return redirect(url_for("main.dashboard"))
            except Exception as e:
                logger.error(f"Server PKCE callback exchange error: {e}")
                return redirect(url_for("auth.login", oauth_error="Authentication could not be completed. Please try again."))

    return render_template('auth_callback.html')

@auth_bp.route('/resend-confirmation', methods=['POST'])
def resend_confirmation():
    """Resends email confirmation link via Supabase Auth."""
    data = request.get_json(silent=True) or request.form
    email = data.get('email', '').strip().lower()
    if not email:
        return jsonify({"error": "Email address is required."}), 400

    auth_client = create_supabase_auth_client()
    if auth_client:
        try:
            callback_url = url_for('auth.auth_callback', _external=True)
            auth_client.auth.resend({
                "type": "signup",
                "email": email,
                "options": {"email_redirect_to": callback_url}
            })
            return jsonify({
                "success": True,
                "message": "Verification email resent successfully. Please check your inbox."
            })
        except Exception as e:
            logger.error(f"Resend confirmation error for {email}: {e}")
            msg = str(e).lower()
            if "rate limit" in msg:
                return jsonify({"error": "Too many confirmation emails sent recently. Please wait a bit before trying again."}), 429
            return jsonify({"error": "Failed to resend confirmation email. Please try again later."}), 400

    return jsonify({
        "success": True,
        "message": "Verification email resent successfully. Please check your inbox."
    })
