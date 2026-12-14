import functools
from flask import request, session, jsonify, redirect, url_for, render_template, current_app
from services.supabase_service import get_user_by_token, get_user_profile

def get_current_user():
    """
    Extracts the authenticated Supabase user profile.
    Checks Flask session first for fast response, then Authorization Bearer header.
    Returns a unified dict profile or None if anonymous.
    """
    # 1. Fast path: If Flask session already contains authenticated user
    if "user" in session and session["user"]:
        return session.get("user")

    # 2. Authorization Bearer header (for API requests) or token in session
    auth_header = request.headers.get("Authorization", "")
    token = None
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1].strip()
    elif "supabase_access_token" in session:
        token = session.get("supabase_access_token")

    if token:
        user_obj = get_user_by_token(token)
        if user_obj:
            meta = getattr(user_obj, "user_metadata", {}) or {}
            app_meta = getattr(user_obj, "app_metadata", {}) or {}

            # Fetch profile from database if available
            db_profile = get_user_profile(user_obj.id) or {}

            from datetime import datetime, timezone
            created_at_val = getattr(user_obj, "created_at", None) or db_profile.get("created_at") or datetime.now(timezone.utc).isoformat()

            user_dict = {
                "id": str(user_obj.id),
                "email": user_obj.email or db_profile.get("email", ""),
                "full_name": db_profile.get("full_name") or meta.get("full_name") or meta.get("name") or "APSTIN User",
                "avatar_url": db_profile.get("avatar_url") or meta.get("avatar_url") or meta.get("picture") or "",
                "auth_provider": db_profile.get("provider") or db_profile.get("auth_provider") or app_meta.get("provider") or "email",
                "created_at": created_at_val
            }
            set_user_session(user_dict, token)
            return user_dict

    return None

def login_required(f):
    """Decorator for backend endpoints & routes requiring verified authentication."""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            if request.path.startswith("/api/"):
                return jsonify({
                    "error": "Authentication required. Please sign in to access your solution history.",
                    "login_required": True
                }), 401
            return redirect(url_for("auth.login", next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def set_user_session(user_dict, access_token=None, refresh_token=None):
    """Stores user details and Supabase JWT tokens in Flask session."""
    clean_user = dict(user_dict) if user_dict else {}
    # Prevent large Base64 avatar strings from overflowing the 4KB browser cookie limit
    if clean_user.get("avatar_url") and len(str(clean_user["avatar_url"])) > 500:
        clean_user["avatar_url"] = ""

    session["user"] = clean_user
    if access_token:
        session["supabase_access_token"] = access_token
    if refresh_token:
        session["supabase_refresh_token"] = refresh_token
    session.permanent = True

def clear_user_session():
    """Clears all authentication details from Flask session."""
    session.pop("user", None)
    session.pop("supabase_access_token", None)
    session.pop("supabase_refresh_token", None)
