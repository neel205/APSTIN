import time
from flask import Blueprint, request, jsonify
from models.history import History
from services.parser_service import parse_and_solve
from services.graph_service import generate_graph
from services.history_service import save_to_history, get_all_history, delete_history_record, clear_all_history
from utils.errors import ApstinError

api_bp = Blueprint('api', __name__)

@api_bp.route('/solve', methods=['POST'])
def solve_problem():
    data = request.json or {}
    query = data.get('query', '')
    should_save_history = data.get('save_history', False)
    
    if not query:
        return jsonify({"error": "Empty query"}), 400
        
    start_time = time.time()
    
    try:
        # Solve the problem
        result, category = parse_and_solve(query)
        
        # Generate graph
        graph_data = generate_graph(query)
        
        execution_time_ms = round((time.time() - start_time) * 1000, 2)
        
        history_id = None
        if should_save_history:
            history_record = save_to_history(
                problem=query,
                category=category,
                answer=result.get("answer"),
                steps=result.get("steps"),
                graph_data=graph_data,
                execution_time_ms=execution_time_ms
            )
            history_id = history_record.get("id") if history_record else None
        
        return jsonify({
            "success": True,
            "problem": query,
            "category": category,
            "answer": result.get("answer"),
            "steps": result.get("steps"),
            "ai_explanation": result.get("ai_explanation"),
            "graph_data": graph_data,
            "execution_time_ms": execution_time_ms,
            "history_id": history_id
        })
        
    except ApstinError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "An unexpected error occurred while solving the problem."}), 500

@api_bp.route('/history', methods=['GET'])
def get_history():
    records = get_all_history()
    return jsonify({"history": records})

@api_bp.route('/history/<int:record_id>', methods=['DELETE'])
def delete_history(record_id):
    success = delete_history_record(record_id)
    if success:
        return jsonify({"success": True})
    return jsonify({"error": "Record not found"}), 404

@api_bp.route('/history', methods=['DELETE'])
def clear_history():
    success = clear_all_history()
    return jsonify({"success": success})

@api_bp.route('/history/<int:record_id>/favorite', methods=['POST'])
def favorite_history(record_id):
    from services.history_service import toggle_favorite
    record = toggle_favorite(record_id)
    if record:
        return jsonify({"success": True, "record": record})
    return jsonify({"error": "Record not found"}), 404

@api_bp.route('/stats', methods=['GET'])
def get_stats():
    from services.history_service import get_statistics
    stats = get_statistics()
    return jsonify({"success": True, "stats": stats})
