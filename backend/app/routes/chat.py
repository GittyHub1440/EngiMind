
from flask import Blueprint, jsonify, request, current_app

from app.services.rag import generate_answer
from app.database import db


chat_bp = Blueprint("chat", __name__)


@chat_bp.route("/api/v1/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid JSON request"
        }), 400

    question = data.get("question", "")
    top_k = data.get("top_k", 5)

    if not isinstance(question, str) or not question.strip():
        return jsonify({
            "error": "Question cannot be empty"
        }), 400

    if type(top_k) is not int or not 1 <= top_k <= 50:
        return jsonify({
            "error": "top_k must be an integer between 1 and 50"
        }), 400

    try:

        result = generate_answer(
            question=question.strip(),
            top_k=top_k
        )

        return jsonify({
            "question": question.strip(),
            **result
        }), 200

    except Exception:

        db.session.rollback()

        current_app.logger.exception("RAG generation failed")

        return jsonify({
            "error": "Unable to generate an answer"
        }), 500
