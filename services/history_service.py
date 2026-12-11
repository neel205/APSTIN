import json
import logging
from datetime import datetime, timezone
from models.history import History
from database.db import db
from services.supabase_service import (
    save_solution_to_supabase,
    get_user_history_from_supabase,
    delete_history_record_from_supabase,
    clear_user_history_from_supabase,
    toggle_favorite_in_supabase
)

logger = logging.getLogger(__name__)

def save_to_history(problem, category, answer, steps, ai_explanation=None, graph_data=None, execution_time_ms=None, user_id=None):
    """
    Saves a completed solution to permanent user cloud history.
    Anonymous users (user_id=None) do NOT create permanent history records.
    """
    if not problem:
        return None

    if not user_id:
        # Anonymous user: do not save to permanent history
        return None

    # Save to Supabase Cloud PostgreSQL
    supa_rec = save_solution_to_supabase(
        user_id=user_id,
        problem=problem,
        category=category,
        answer=answer,
        steps=steps,
        ai_explanation=ai_explanation,
        graph_data=graph_data,
        execution_time_ms=execution_time_ms
    )
    if supa_rec:
        return supa_rec

    # Fallback to local SQLite if Supabase client is unconfigured/offline during development
    try:
        problem_str = str(problem).strip()
        answer_str = str(answer) if answer is not None else None

        latest = History.query.order_by(History.id.desc()).first()
        if latest and latest.problem and latest.problem.strip() == problem_str and str(latest.answer or '') == str(answer_str or ''):
            return latest.to_dict()

        record = History(
            user_id=str(user_id),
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
        logger.error(f"Error saving history to fallback SQLite: {e}")
        return None

def get_all_history(user_id=None):
    """Retrieves solution history records strictly for user_id, sorted by is_favorite DESC, created_at DESC."""
    if not user_id:
        return []

    supa_history = get_user_history_from_supabase(user_id)
    if supa_history is not None and len(supa_history) > 0:
        return supa_history

    # Fallback to SQLite during local testing if Supabase is offline
    records = History.query.filter_by(user_id=str(user_id)).order_by(History.is_favorite.desc(), History.created_at.desc(), History.id.desc()).all()
    results = [r.to_dict() for r in records]

    from datetime import datetime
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

    results.sort(key=lambda x: (0 if x.get("is_favorite") else 1, -_parse_ts(x.get("created_at"))))
    return results

def get_history_by_id(record_id, user_id=None):
    """Fetches a specific history record by ID (UUID string or integer), enforcing user_id if provided."""
    if not record_id:
        return None

    str_id = str(record_id).strip()

    if user_id:
        supa_history = get_user_history_from_supabase(user_id)
        if supa_history:
            for item in supa_history:
                if str(item.get("id")) == str_id:
                    return item

    # Direct database fallback lookup
    try:
        numeric_id = int(str_id)
        if user_id:
            record = History.query.filter_by(id=numeric_id, user_id=str(user_id)).first()
        else:
            record = db.session.get(History, numeric_id)
        if record:
            return record.to_dict()
    except (TypeError, ValueError):
        pass

    # Non-numeric ID search in SQLite fallback
    if user_id:
        records = History.query.filter_by(user_id=str(user_id)).all()
        for r in records:
            if str(r.id) == str_id:
                return r.to_dict()
    else:
        records = History.query.all()
        for r in records:
            if str(r.id) == str_id:
                return r.to_dict()

    return None

def delete_history_record(record_id, user_id=None):
    """Deletes a solution history record matching record_id and user_id."""
    if not user_id or not record_id:
        return False

    str_id = str(record_id).strip()
    supa_deleted = delete_history_record_from_supabase(user_id, str_id)
    if supa_deleted:
        return True

    try:
        numeric_id = int(str_id)
        record = db.session.get(History, numeric_id)
        if record and str(record.user_id) == str(user_id):
            db.session.delete(record)
            db.session.commit()
            return True
    except (TypeError, ValueError):
        pass
    return False

def clear_all_history(user_id=None):
    """Clears all solution history records for user_id."""
    if not user_id:
        return False

    supa_cleared = clear_user_history_from_supabase(user_id)
    if supa_cleared:
        return True

    History.query.filter_by(user_id=str(user_id)).delete()
    db.session.commit()
    return True

def toggle_favorite(record_id, user_id=None):
    """Toggles favorite status for a solution history record matching record_id and user_id."""
    if not user_id or not record_id:
        return None

    str_id = str(record_id).strip()

    supa_updated = toggle_favorite_in_supabase(user_id, str_id)
    if supa_updated:
        return supa_updated

    try:
        numeric_id = int(str_id)
        record = db.session.get(History, numeric_id)
        if record and str(record.user_id) == str(user_id):
            record.is_favorite = not bool(record.is_favorite)
            db.session.commit()
            return record.to_dict()
    except (TypeError, ValueError):
        pass
    return None

def get_statistics(user_id=None):
    """Calculates statistics for user_id's solution history."""
    if not user_id:
        return {
            "total_solved": 0,
            "avg_time_ms": 0,
            "graphs_generated": 0,
            "favorites": 0,
            "most_used_solver": "N/A",
            "success_rate": 100
        }

    records = get_user_history_from_supabase(user_id)
    if not records:
        records = [r.to_dict() for r in History.query.filter_by(user_id=str(user_id)).order_by(History.id.desc()).all()]

    if not records:
        return {
            "total_solved": 0,
            "avg_time_ms": 0,
            "graphs_generated": 0,
            "favorites": 0,
            "most_used_solver": "N/A",
            "success_rate": 100
        }

    total_solved = len(records)
    total_time = sum(r.get("execution_time_ms", 0) or 0 for r in records)
    avg_time = round(total_time / total_solved, 2) if total_solved > 0 else 0
    graphs_generated = sum(1 for r in records if r.get("graph_data"))
    favorites = sum(1 for r in records if r.get("is_favorite"))

    cat_counts = {}
    for r in records:
        c = r.get("category", "General")
        cat_counts[c] = cat_counts.get(c, 0) + 1
        
    most_used = max(cat_counts, key=cat_counts.get) if cat_counts else "N/A"

    return {
        "total_solved": total_solved,
        "avg_time_ms": avg_time,
        "graphs_generated": graphs_generated,
        "favorites": favorites,
        "most_used_solver": most_used,
        "success_rate": 100
    }
