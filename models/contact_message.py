import uuid
from database.db import db
from datetime import datetime, timezone

class ContactMessage(db.Model):
    __tablename__ = 'contact_messages'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.Text, nullable=False)
    email = db.Column(db.Text, nullable=False)
    message = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        created_at_iso = None
        if self.created_at:
            created_at_iso = self.created_at.strftime('%Y-%m-%dT%H:%M:%SZ')

        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "message": self.message,
            "user_id": self.user_id,
            "created_at": created_at_iso
        }
