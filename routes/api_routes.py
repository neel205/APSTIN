import time
from flask import Blueprint, request, jsonify
from models.history import History
from services.parser_service import parse_and_solve
from services.graph_service import generate_graph
from services.history_service import save_to_history, get_all_history, delete_history_record, clear_all_history, toggle_favorite, get_statistics
from services.auth_service import get_current_user, login_required
from utils.errors import ApstinError

api_bp = Blueprint('api', __name__)

@api_bp.route('/solve', methods=['POST'])
def solve_problem():
    data = request.json or {}
    query = data.get('query', '')
    should_save_history = data.get('save_history', True)
    
    if not query:
        return jsonify({"error": "Empty query"}), 400
        
    start_time = time.time()
    user = get_current_user()
    user_id = user.get("id") if user else None
    
    try:
        # Solve the problem
        result, category = parse_and_solve(query)
        
        # Generate graph
        graph_data = generate_graph(query)
        
        execution_time_ms = round((time.time() - start_time) * 1000, 2)
        
        history_id = None
        if should_save_history and user_id:
            history_record = save_to_history(
                problem=query,
                category=category,
                answer=result.get("answer"),
                steps=result.get("steps"),
                ai_explanation=result.get("ai_explanation"),
                graph_data=graph_data,
                execution_time_ms=execution_time_ms,
                user_id=user_id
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
            "history_id": history_id,
            "is_authenticated": bool(user_id)
        })
        
    except ApstinError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "An unexpected error occurred while solving the problem."}), 500

@api_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    user = get_current_user()
    records = get_all_history(user_id=user.get("id"))
    return jsonify({"success": True, "history": records})

@api_bp.route('/history/<record_id>', methods=['DELETE'])
@login_required
def delete_history(record_id):
    user = get_current_user()
    if not user or not user.get("id"):
        return jsonify({"error": "Unauthorized"}), 401
    success = delete_history_record(record_id, user_id=user.get("id"))
    if success:
        return jsonify({"success": True})
    return jsonify({"error": "Record not found"}), 404

@api_bp.route('/history/clear', methods=['POST', 'DELETE'])
@login_required
def clear_history():
    user = get_current_user()
    if not user or not user.get("id"):
        return jsonify({"error": "Unauthorized"}), 401
    success = clear_all_history(user_id=user.get("id"))
    return jsonify({"success": True})

@api_bp.route('/history/<record_id>/favorite', methods=['POST'])
@login_required
def favorite_history(record_id):
    user = get_current_user()
    if not user or not user.get("id"):
        return jsonify({"error": "Unauthorized"}), 401
    record = toggle_favorite(record_id, user_id=user.get("id"))
    if record:
        is_fav = bool(record.get("is_favorite", False))
        msg = "Added to favorites." if is_fav else "Removed from favorites."
        return jsonify({
            "success": True,
            "is_favorite": is_fav,
            "message": msg,
            "record": record
        })
    return jsonify({"error": "Unable to update favorite. Please try again."}), 404

@api_bp.route('/stats', methods=['GET'])
def get_stats():
    user = get_current_user()
    stats = get_statistics(user_id=user.get("id") if user else None)
    return jsonify({"success": True, "stats": stats})

@api_bp.route('/history/<record_id>/export/pdf', methods=['GET', 'POST'])
@login_required
def export_history_pdf(record_id):
    user = get_current_user()
    if not user or not user.get("id"):
        return jsonify({"error": "Authentication required. Please sign in.", "login_required": True}), 401

    str_id = str(record_id).strip()
    from services.history_service import get_history_by_id
    data = get_history_by_id(str_id, user_id=user.get("id"))
    if not data:
        return jsonify({"error": "History record not found."}), 404

    # Allow optional graph_image override if sent in request body
    if request.is_json:
        req_data = request.get_json(silent=True) or {}
        if req_data.get('graph_image'):
            data['graph_image'] = req_data.get('graph_image')

    try:
        from services.pdf_service import generate_solution_pdf
        from flask import Response
        pdf_bytes = generate_solution_pdf(data)

        return Response(
            pdf_bytes,
            mimetype='application/pdf',
            headers={
                'Content-Disposition': f"attachment; filename=APSTIN_Solution_{str_id}.pdf",
                'Content-Type': 'application/pdf'
            }
        )
    except Exception as e:
        print(f"Error generating history PDF for {str_id}: {e}")
        return jsonify({"error": "Failed to generate PDF report."}), 500

@api_bp.route('/history/<record_id>/export/word', methods=['GET', 'POST'])
@login_required
def export_history_word(record_id):
    user = get_current_user()
    if not user or not user.get("id"):
        return jsonify({"error": "Authentication required. Please sign in.", "login_required": True}), 401

    str_id = str(record_id).strip()
    from services.history_service import get_history_by_id
    data = get_history_by_id(str_id, user_id=user.get("id"))
    if not data:
        return jsonify({"error": "History record not found."}), 404

    # Allow optional graph_image override if sent in request body
    if request.is_json:
        req_data = request.get_json(silent=True) or {}
        if req_data.get('graph_image'):
            data['graph_image'] = req_data.get('graph_image')

    try:
        from services.word_service import generate_solution_docx
        from flask import Response
        docx_bytes = generate_solution_docx(data)

        return Response(
            docx_bytes,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            headers={
                'Content-Disposition': f"attachment; filename=APSTIN_Solution_{str_id}.docx",
                'Content-Type': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            }
        )
    except Exception as e:
        print(f"Error generating history Word doc for {str_id}: {e}")
        return jsonify({"error": "Unable to export the Word document. Please try again."}), 500

@api_bp.route('/export/pdf', methods=['POST'])
@api_bp.route('/export/pdf/<record_id>', methods=['GET', 'POST'])
def export_pdf_endpoint(record_id=None):
    user = get_current_user()
    user_id = user.get("id") if user else None
    data = {}

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        raw_sol_id = data.get('solution_id') if 'solution_id' in data else data.get('history_id')
        sol_id = str(raw_sol_id).strip() if raw_sol_id is not None else None

        if sol_id:
            from services.history_service import get_history_by_id
            db_data = get_history_by_id(sol_id, user_id=user_id) if user_id else get_history_by_id(sol_id)
            if db_data:
                if data.get('graph_image'):
                    db_data['graph_image'] = data.get('graph_image')
                data = db_data
            else:
                return jsonify({"error": "Solution not found."}), 404
        else:
            print("PDF export using submitted solution data")
    elif record_id:
        from services.history_service import get_history_by_id
        data = get_history_by_id(str(record_id).strip(), user_id=user_id) if user_id else get_history_by_id(str(record_id).strip())
        if not data:
            return jsonify({"error": "Solution not found."}), 404

    if not data or (not data.get('problem') and not data.get('answer') and not data.get('steps')):
        print("PDF Export rejected 400 - missing required content. Data received:", data)
        return jsonify({"error": "Solution ID or valid solution content is required for export."}), 400

    try:
        from services.pdf_service import generate_solution_pdf
        pdf_bytes = generate_solution_pdf(data)

        from flask import Response
        doc_id = data.get('id') or (str(record_id) if record_id else 'Report')
        return Response(
            pdf_bytes,
            mimetype='application/pdf',
            headers={
                'Content-Disposition': f"attachment; filename=APSTIN_Solution_{doc_id}.pdf",
                'Content-Type': 'application/pdf'
            }
        )
    except Exception as e:
        print(f"Backend PDF export error: {e}")
        return jsonify({"error": f"Failed to generate PDF: {str(e)}"}), 500

@api_bp.route('/export/word', methods=['POST'])
@api_bp.route('/export/word/<record_id>', methods=['GET', 'POST'])
def export_word_endpoint(record_id=None):
    user = get_current_user()
    user_id = user.get("id") if user else None
    data = {}

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        raw_sol_id = data.get('solution_id') if 'solution_id' in data else data.get('history_id')
        sol_id = str(raw_sol_id).strip() if raw_sol_id is not None else None

        if sol_id:
            from services.history_service import get_history_by_id
            db_data = get_history_by_id(sol_id, user_id=user_id) if user_id else get_history_by_id(sol_id)
            if db_data:
                if data.get('graph_image'):
                    db_data['graph_image'] = data.get('graph_image')
                data = db_data
            else:
                return jsonify({"error": "Solution not found."}), 404
        else:
            print("Word export using submitted solution data")
    elif record_id:
        from services.history_service import get_history_by_id
        data = get_history_by_id(str(record_id).strip(), user_id=user_id) if user_id else get_history_by_id(str(record_id).strip())
        if not data:
            return jsonify({"error": "Solution not found."}), 404

    if not data or (not data.get('problem') and not data.get('answer') and not data.get('steps')):
        print("Word Export rejected 400 - missing required content. Data received:", data)
        return jsonify({"error": "Solution ID or valid solution content is required for export."}), 400

    try:
        from services.word_service import generate_solution_docx
        docx_bytes = generate_solution_docx(data)

        from flask import Response
        import datetime
        date_str = datetime.date.today().strftime('%Y-%m-%d')
        doc_id = data.get('id') or (str(record_id) if record_id else date_str)
        filename = f"APSTIN_Solution_{doc_id}.docx"

        return Response(
            docx_bytes,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            headers={
                'Content-Disposition': f"attachment; filename={filename}",
                'Content-Type': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            }
        )
    except Exception as e:
        print(f"Backend Word export error: {e}")
        return jsonify({"error": "Unable to export the Word document. Please try again."}), 500


@api_bp.route('/contact', methods=['POST'])
def contact_api():
    data = request.get_json(silent=True) or request.form or {}
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip()
    message = (data.get('message') or '').strip()

    from services.contact_service import save_contact_message
    user = get_current_user()
    user_id = user.get("id") if user else None

    try:
        record = save_contact_message(
            name=name,
            email=email,
            message=message,
            user_id=user_id
        )
        if record:
            return jsonify({
                "success": True,
                "message": "Message sent successfully."
            })
        return jsonify({"error": "Failed to send message. Please try again."}), 500
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        return jsonify({"error": "Failed to send message. Please try again."}), 500
