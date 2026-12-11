from database.db import db
from datetime import datetime, timezone

class History(db.Model):
    __tablename__ = 'history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(100), nullable=True)
    problem = db.Column(db.String(500), nullable=False)
    category = db.Column(db.String(50), nullable=True)
    answer = db.Column(db.Text, nullable=False)
    steps = db.Column(db.Text, nullable=True)  # Store JSON as string
    graph_data = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    execution_time_ms = db.Column(db.Float, nullable=True)
    is_favorite = db.Column(db.Boolean, default=False)

    def to_dict(self):
        import json
        steps_list = []
        if self.steps:
            try:
                steps_list = json.loads(self.steps)
            except:
                pass
        
        created_at_iso = None
        if self.created_at:
            created_at_iso = self.created_at.strftime('%Y-%m-%dT%H:%M:%SZ')

        return {
            "id": self.id,
            "problem": self.problem,
            "category": self.category,
            "answer": self.answer,
            "steps": steps_list,
            "graph_data": self.graph_data,
            "created_at": created_at_iso,
            "execution_time_ms": self.execution_time_ms,
            "is_favorite": self.is_favorite
        }
