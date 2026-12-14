import os
import json
import logging
import urllib.request
from flask import current_app
from supabase import create_client, Client, ClientOptions

logger = logging.getLogger(__name__)

_supabase_client = None


def _is_valid_supabase_config(url: str, key: str) -> bool:
    return bool(
        url
        and key
        and "xyzcompany" not in url
        and "your-supabase" not in url
        and "dummy" not in key
    )


def _get_supabase_credentials():
    url = (current_app.config.get("SUPABASE_URL") if current_app else None) or os.environ.get("SUPABASE_URL", "")
    anon_key = (current_app.config.get("SUPABASE_ANON_KEY") if current_app else None) or os.environ.get("SUPABASE_ANON_KEY", "")
    svc_key = (current_app.config.get("SUPABASE_SERVICE_ROLE_KEY") if current_app else None) or os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    return (url or "").rstrip("/"), (anon_key or ""), (svc_key or "")


def get_supabase_client() -> Client:
    """Returns the singleton Supabase service client for database and admin operations."""
    if current_app and current_app.config.get("TESTING"):
        return None

    url, anon_key, svc_key = _get_supabase_credentials()
    key = svc_key or anon_key

    if not _is_valid_supabase_config(url, key):
        return None

    global _supabase_client
    if _supabase_client is None:
        try:
            _supabase_client = create_client(
                url,
                key,
                options=ClientOptions(auto_refresh_token=False, persist_session=False)
            )
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {e}")
            _supabase_client = None
    return _supabase_client


def create_supabase_auth_client() -> Client:
    """
    Creates an isolated, stateless Supabase client for user authentication calls
    (sign_up, sign_in_with_password, resend, OAuth) so shared DB/admin client
    headers are never mutated by per-user JWT sessions.
    """
    if current_app and current_app.config.get("TESTING"):
        return None

    url, anon_key, svc_key = _get_supabase_credentials()
    key = anon_key or svc_key

    if not _is_valid_supabase_config(url, key):
        return None

    try:
        return create_client(
            url,
            key,
            options=ClientOptions(auto_refresh_token=False, persist_session=False)
        )
    except Exception as e:
        logger.error(f"Failed to initialize isolated Supabase auth client: {e}")
        return None


def get_supabase_auth_settings(timeout: int = 5) -> dict:
    """Fetches public Supabase GoTrue auth provider settings without exposing secrets."""
    if current_app and current_app.config.get("TESTING"):
        return {}

    url, anon_key, svc_key = _get_supabase_credentials()
    key = anon_key or svc_key
    if not _is_valid_supabase_config(url, key):
        return {}

    try:
        req = urllib.request.Request(
            f"{url}/auth/v1/settings",
            headers={"apikey": key},
            method="GET"
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        logger.warning(f"Could not fetch Supabase auth settings: {e}")
        return {}

def get_user_by_token(access_token: str):
    """Verifies a Supabase JWT access token and returns user details if valid."""
    if not access_token:
        return None

    client = get_supabase_client()
    if client:
        try:
            res = client.auth.get_user(access_token)
            if res and res.user:
                return res.user
        except Exception as e:
            logger.warning(f"Supabase token verification failed: {e}")
    return None

def get_user_profile(user_id: str) -> dict:
    """Fetches user profile details from Supabase profiles table."""
    client = get_supabase_client()
    if client and user_id:
        try:
            res = client.table("profiles").select("*").eq("id", user_id).execute()
            if res and res.data and len(res.data) > 0:
                return res.data[0]
        except Exception as e:
            logger.error(f"Error fetching profile for {user_id}: {e}")
    return None

def update_user_profile(user_id: str, updates: dict) -> dict:
    """Updates user profile details (full_name, avatar_url)."""
    client = get_supabase_client()
    if client and user_id:
        try:
            res = client.table("profiles").update(updates).eq("id", user_id).execute()
            if res and res.data and len(res.data) > 0:
                return res.data[0]
        except Exception as e:
            logger.error(f"Error updating profile for {user_id}: {e}")
    return None

def save_solution_to_supabase(user_id: str, problem: str, category: str, answer: str, steps: list, ai_explanation=None, graph_data=None, execution_time_ms=None) -> dict:
    """Saves a completed math solution to Supabase solution_history for user_id."""
    if not user_id or not problem:
        return None

    client = get_supabase_client()
    if not client:
        return None

    # Idempotency / Duplicate Check: check user's latest solution record
    try:
        latest = client.table("solution_history").select("*").eq("user_id", user_id).order("created_at", desc=True).limit(1).execute()
        if latest and latest.data and len(latest.data) > 0:
            last_rec = latest.data[0]
            if last_rec.get("problem", "").strip() == str(problem).strip() and str(last_rec.get("answer") or "") == str(answer or ""):
                return last_rec
    except Exception:
        pass

    try:
        payload = {
            "user_id": user_id,
            "problem": str(problem).strip(),
            "category": str(category),
            "answer": str(answer) if answer is not None else None,
            "steps": steps if isinstance(steps, (list, dict)) else json.loads(steps) if (isinstance(steps, str) and steps) else [],
            "ai_explanation": ai_explanation if isinstance(ai_explanation, (list, dict)) else json.loads(ai_explanation) if (isinstance(ai_explanation, str) and ai_explanation) else None,
            "graph_image": graph_data,
            "execution_time_ms": int(execution_time_ms) if execution_time_ms is not None else None,
            "is_favorite": False
        }
        res = client.table("solution_history").insert(payload).execute()
        if res and res.data and len(res.data) > 0:
            return res.data[0]
    except Exception as e:
        logger.error(f"Error inserting solution_history in Supabase: {e}")
    return None

def get_user_history_from_supabase(user_id: str) -> list:
    """Retrieves all solution_history records for user_id from Supabase, sorted by is_favorite DESC, created_at DESC."""
    client = get_supabase_client()
    if client and user_id:
        try:
            res = client.table("solution_history").select("*").eq("user_id", str(user_id)).order("is_favorite", desc=True).order("created_at", desc=True).execute()
            if res and res.data is not None:
                from datetime import datetime, timezone
                def _parse_ts(val):
                    if not val:
                        return 0.0
                    if isinstance(val, (int, float)):
                        return float(val)
                    try:
                        clean = str(val).replace("Z", "+00:00").replace(" ", "T")
                        return datetime.fromisoformat(clean).timestamp()
                    except Exception:
                        return 0.0

                # Normalize is_favorite to strict boolean and enforce deterministic sorting
                for item in res.data:
                    item["is_favorite"] = bool(item.get("is_favorite") or False)
                res.data.sort(key=lambda x: (0 if x.get("is_favorite") else 1, -_parse_ts(x.get("created_at"))))
                return res.data
        except Exception as e:
            logger.error(f"Error fetching solution_history for {user_id}: {e}")
    return []

def delete_history_record_from_supabase(user_id: str, record_id) -> bool:
    """Deletes a solution_history record matching record_id and user_id."""
    client = get_supabase_client()
    if client and user_id and record_id:
        try:
            res = client.table("solution_history").delete().eq("id", str(record_id)).eq("user_id", str(user_id)).execute()
            return True
        except Exception as e:
            logger.error(f"Error deleting history record {record_id}: {e}")
    return False

def clear_user_history_from_supabase(user_id: str) -> bool:
    """Deletes all solution_history records for user_id."""
    client = get_supabase_client()
    if client and user_id:
        try:
            client.table("solution_history").delete().eq("user_id", str(user_id)).execute()
            return True
        except Exception as e:
            logger.error(f"Error clearing history for {user_id}: {e}")
    return False

def toggle_favorite_in_supabase(user_id: str, record_id) -> dict:
    """Toggles is_favorite boolean for a solution_history record matching record_id and user_id."""
    client = get_supabase_client()
    if not client or not user_id or not record_id:
        return None
    try:
        # Fetch current favorite state for this user's record
        curr = client.table("solution_history").select("id, is_favorite").eq("id", str(record_id)).eq("user_id", str(user_id)).execute()
        if curr and curr.data and len(curr.data) > 0:
            current_is_fav = bool(curr.data[0].get("is_favorite") or False)
            new_state = not current_is_fav

            # Update Supabase and select back updated record
            res = client.table("solution_history").update({
                "is_favorite": new_state
            }).eq("id", str(record_id)).eq("user_id", str(user_id)).select("id, user_id, problem, category, answer, is_favorite, created_at").execute()

            if res and res.data and len(res.data) > 0:
                updated_record = res.data[0]
                updated_record["is_favorite"] = bool(updated_record.get("is_favorite"))
                return updated_record
    except Exception as e:
        logger.error(f"Error toggling favorite for record {record_id}: {e}")
    return None

def check_active_email_exists(email: str) -> bool:
    """
    Checks if an email currently belongs to an ACTIVE profile in Supabase PostgreSQL.
    Returns True if active profile exists, False if not found (or if previously deleted).
    """
    if not email:
        return False
    client = get_supabase_client()
    if client:
        try:
            res = client.table("profiles").select("id").eq("email", email.strip().lower()).execute()
            if res and res.data and len(res.data) > 0:
                return True
        except Exception as e:
            logger.error(f"Error checking active email {email}: {e}")
    return False

def delete_user_account_from_supabase(user_id: str) -> bool:
    """Permanently deletes user profile, solution history, and Supabase Auth account."""
    if not user_id:
        return False

    # 1. Purge local SQLite DB solution history
    try:
        from models.history import History
        from database.db import db
        History.query.filter_by(user_id=user_id).delete()
        db.session.commit()
    except Exception as db_err:
        logger.warning(f"Local DB history delete note for {user_id}: {db_err}")

    client = get_supabase_client()
    if client:
        try:
            client.table("solution_history").delete().eq("user_id", user_id).execute()
            client.table("profiles").delete().eq("id", user_id).execute()

            # Delete Supabase Auth user if admin API is supported
            try:
                if hasattr(client.auth, 'admin') and hasattr(client.auth.admin, 'delete_user'):
                    client.auth.admin.delete_user(user_id)
            except Exception as admin_err:
                logger.warning(f"Admin delete user warning for {user_id}: {admin_err}")
            return True
        except Exception as e:
            logger.error(f"Error deleting account data for {user_id}: {e}")
    return True

def save_contact_message_to_supabase(name: str, email: str, message: str, user_id: str = None) -> dict:
    """
    Saves a contact message to Supabase `contact_messages` table.
    Columns: id (UUID), name (text), email (text), message (text), user_id (UUID, nullable), created_at (TIMESTAMPTZ)
    """
    if not name or not email or not message:
        return None

    client = get_supabase_client()
    if not client:
        return None

    try:
        payload = {
            "name": str(name).strip(),
            "email": str(email).strip().lower(),
            "message": str(message).strip(),
            "user_id": str(user_id) if user_id else None
        }
        res = client.table("contact_messages").insert(payload).execute()
        if res and res.data and len(res.data) > 0:
            return res.data[0]
    except Exception as e:
        logger.error(f"Error inserting contact_messages in Supabase: {e}")

    return None
