import logging
from flask import Blueprint, request, render_template, redirect, url_for, jsonify, session
import time
from services.supabase_service import get_supabase_client, update_user_profile, get_user_profile, check_active_email_exists
from services.auth_service import get_current_user, login_required, set_user_session, clear_user_session, get_user_by_token

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)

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

    if password != confirm_password:
        return jsonify({"error": "Passwords do not match."}), 400

    is_valid, err_msg = validate_password_strength(password)
    if not is_valid:
        return jsonify({"error": err_msg}), 400

    # 1. Check if an active account already exists for this email
    if check_active_email_exists(email) or is_mock_email_active(email):
        return jsonify({"error": "An account with this email already exists. Please log in instead."}), 400

    client = get_supabase_client()
    if client:
        try:
            res = client.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {
                        "full_name": full_name or "APSTIN User"
                    }
                }
            })
            if res and res.user:
                return jsonify({
                    "success": True,
                    "need_confirmation": True,
                    "email": email,
                    "message": "Registration successful. Please check your email to confirm your account."
                })
        except Exception as e:
            err_msg = str(e)
            logger.error(f"Supabase sign_up error: {err_msg}")
            if "already registered" in err_msg.lower() or "already exists" in err_msg.lower():
                return jsonify({"error": "An account with this email already exists. Please log in instead."}), 400
            return jsonify({"error": "Registration failed. Please check your credentials and try again."}), 400

    # Local fallback for development testing when Supabase is unconfigured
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

    client = get_supabase_client()
    if client:
        try:
            res = client.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            if res and res.user and res.session:
                user_obj = res.user
                meta = getattr(user_obj, "user_metadata", {}) or {}
                db_profile = get_user_profile(user_obj.id) or {}

                from datetime import datetime, timezone
                user_dict = {
                    "id": str(user_obj.id),
                    "email": user_obj.email,
                    "full_name": db_profile.get("full_name") or meta.get("full_name") or "APSTIN User",
                    "avatar_url": db_profile.get("avatar_url") or meta.get("avatar_url") or "",
                    "auth_provider": "email",
                    "created_at": getattr(user_obj, "created_at", None) or db_profile.get("created_at") or datetime.now(timezone.utc).isoformat()
                }
                set_user_session(user_dict, res.session.access_token, res.session.refresh_token)
                return jsonify({"success": True, "user": user_dict, "redirect": target_redirect})
        except Exception as e:
            err_msg = str(e).lower()
            logger.error(f"Supabase sign_in error: {err_msg}")
            if "email not confirmed" in err_msg:
                return jsonify({"error": "Please verify your email before logging in."}), 400
            return jsonify({"error": "Invalid email or password."}), 400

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
    client = get_supabase_client()
    if client:
        try:
            client.auth.sign_out()
        except Exception as e:
            logger.warning(f"Error signing out of Supabase: {e}")

    clear_user_session()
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

    client = get_supabase_client()
    if client:
        try:
            client.auth.sign_out()
        except Exception as e:
            logger.warning(f"Error signing out on deletion: {e}")

    clear_user_session()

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

        if access_token or client_user:
            user_obj = get_user_by_token(access_token) if access_token else None
            user_id = str(user_obj.id) if user_obj else (client_user.get("id") or "")
            user_email = user_obj.email if user_obj else (client_user.get("email") or "")

            # If get_user_by_token did not yield user_id, parse JWT payload safely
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
                meta = getattr(user_obj, "user_metadata", {}) if user_obj else (client_user.get("user_metadata") or {})
                app_meta = getattr(user_obj, "app_metadata", {}) if user_obj else (client_user.get("app_metadata") or {})
                db_profile = get_user_profile(user_id) or {}

                from datetime import datetime, timezone
                created_at_val = None
                if user_obj:
                    created_at_val = getattr(user_obj, "created_at", None)
                if not created_at_val:
                    created_at_val = client_user.get("created_at") or db_profile.get("created_at") or datetime.now(timezone.utc).isoformat()

                user_dict = {
                    "id": str(user_id),
                    "email": user_email or db_profile.get("email", ""),
                    "full_name": db_profile.get("full_name") or meta.get("full_name") or meta.get("name") or client_user.get("full_name") or "APSTIN User",
                    "avatar_url": db_profile.get("avatar_url") or meta.get("avatar_url") or meta.get("picture") or client_user.get("avatar_url") or "",
                    "auth_provider": db_profile.get("auth_provider") or app_meta.get("provider") or client_user.get("auth_provider") or "oauth",
                    "created_at": created_at_val
                }
                set_user_session(user_dict, access_token, refresh_token)
                return jsonify({"success": True, "user": user_dict, "redirect": url_for('main.dashboard')})
        return jsonify({"error": "Invalid auth token"}), 400

    return render_template('auth_callback.html')

@auth_bp.route('/resend-confirmation', methods=['POST'])
def resend_confirmation():
    """Resends email confirmation link via Supabase Auth."""
    data = request.get_json(silent=True) or request.form
    email = data.get('email', '').strip().lower()
    if not email:
        return jsonify({"error": "Email address is required."}), 400

    client = get_supabase_client()
    if client:
        try:
            client.auth.resend({
                "type": "signup",
                "email": email
            })
            return jsonify({
                "success": True,
                "message": "Verification email resent successfully. Please check your inbox."
            })
        except Exception as e:
            logger.error(f"Resend confirmation error for {email}: {e}")
            return jsonify({"error": "Failed to resend confirmation email. Please try again later."}), 400

    return jsonify({
        "success": True,
        "message": "Verification email resent successfully. Please check your inbox."
    })
