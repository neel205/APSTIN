import uuid
import logging
from datetime import datetime, timezone
from database.db import db
from models.contact_message import ContactMessage
from services.supabase_service import save_contact_message_to_supabase
from utils.helpers import is_valid_email

logger = logging.getLogger(__name__)

def save_contact_message(name: str, email: str, message: str, user_id: str = None) -> dict:
    """
    Validates contact message fields and saves to Supabase contact_messages table.
    Falls back to local SQLite storage if Supabase is unavailable (e.g. testing / offline execution).
    """
    name_clean = (name or '').strip()
    email_clean = (email or '').strip().lower()
    message_clean = (message or '').strip()

    if not name_clean:
        raise ValueError("Name is required.")

    if not email_clean or not is_valid_email(email_clean):
        raise ValueError("Please enter a valid email address.")

    if not message_clean:
        raise ValueError("Message is required.")

    # 1. Try saving to Supabase cloud table first
    try:
        supa_res = save_contact_message_to_supabase(
            name=name_clean,
            email=email_clean,
            message=message_clean,
            user_id=user_id
        )
        if supa_res:
            return supa_res
    except Exception as e:
        logger.error(f"Failed to save contact message to Supabase: {e}")

    # 2. Fallback to local SQLite storage (for testing / offline execution)
    try:
        msg_id = str(uuid.uuid4())
        record = ContactMessage(
            id=msg_id,
            name=name_clean,
            email=email_clean,
            message=message_clean,
            user_id=str(user_id) if user_id else None,
            created_at=datetime.now(timezone.utc)
        )
        db.session.add(record)
        db.session.commit()
        return record.to_dict()
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to save contact message locally: {e}")
        raise RuntimeError("Unable to save contact message. Please try again.")
