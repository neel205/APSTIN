import json
from models.history import History
from database.db import db
from datetime import datetime

def save_to_history(problem, category, answer, steps, graph_data=None, execution_time_ms=None):
    try:
        if not problem:
            return None
            
        problem_str = str(problem).strip()
        answer_str = str(answer) if answer is not None else None

        # Duplicate Check: compare with the most recent history record
        latest = History.query.order_by(History.id.desc()).first()
        if latest and latest.problem and latest.problem.strip() == problem_str and str(latest.answer or '') == str(answer_str or ''):
            return latest.to_dict()

        from datetime import datetime, timezone
        record = History(
            problem=problem_str,
            category=category,
            answer=answer,
            steps=json.dumps(steps) if steps else None,
            graph_data=graph_data,
            execution_time_ms=execution_time_ms,
            created_at=datetime.now(timezone.utc)
        )
        db.session.add(record)
        db.session.commit()
        return record.to_dict()
    except Exception as e:
        db.session.rollback()
        print(f"Error saving history: {e}")
        return None

def get_all_history():
    records = History.query.order_by(History.id.desc()).all()
    return [r.to_dict() for r in records]

def get_history_by_id(record_id):
    record = History.query.get(record_id)
    if record:
        return record.to_dict()
    return None

def delete_history_record(record_id):
    record = History.query.get(record_id)
    if record:
        db.session.delete(record)
        db.session.commit()
        return True
    return False

def clear_all_history():
    History.query.delete()
    db.session.commit()
    return True

def toggle_favorite(record_id):
    record = History.query.get(record_id)
    if record:
        record.is_favorite = not record.is_favorite
        db.session.commit()
        return record.to_dict()
    return None

def get_statistics():
    from sqlalchemy import func
    total_solved = db.session.query(func.count(History.id)).scalar() or 0
    avg_time = db.session.query(func.avg(History.execution_time_ms)).scalar() or 0
    graphs_generated = db.session.query(func.count(History.id)).filter(History.graph_data.isnot(None)).scalar() or 0
    favorites = db.session.query(func.count(History.id)).filter(History.is_favorite == True).scalar() or 0
    
    most_freq_cat = db.session.query(History.category, func.count(History.category).label('count')) \
        .group_by(History.category) \
        .order_by(db.text('count DESC')).first()
        
    return {
        "total_solved": total_solved,
        "avg_time_ms": round(avg_time, 2) if avg_time else 0,
        "graphs_generated": graphs_generated,
        "favorites": favorites,
        "most_used_solver": most_freq_cat[0] if most_freq_cat else "N/A",
        "success_rate": 100 # Internal logic parser handles errors before DB
    }
