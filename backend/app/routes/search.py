
from flask import Blueprint, jsonify, request, current_app

from app.database import db
from app.services.retrieval import semantic_search


search_bp = Blueprint("search", __name__)


@search_bp.route("/api/v1/search", methods=["POST"])
def search():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid JSON request"
        }), 400

    query = data.get("query", "")
    top_k = data.get("top_k", 5)

    if not isinstance(query, str) or not query.strip():
        return jsonify({
            "error": "Query cannot be empty"
        }), 400

    if type(top_k) is not int or not 1 <= top_k <= 50:
        return jsonify({
            "error": "top_k must be an integer between 1 and 50"
        }), 400

    try:

        results = semantic_search(
            query=query.strip(),
            top_k=top_k
        )

        return jsonify({
            "query": query.strip(),
            "total_results": len(results),
            "results": results
        }), 200

    except Exception:

        db.session.rollback()

        current_app.logger.exception("Semantic search failed")

        return jsonify({
            "error": "Semantic search failed"
        }), 500
