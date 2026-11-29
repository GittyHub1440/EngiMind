from flask import Blueprint, jsonify, request
from sqlalchemy import text

from app.database import db
from app.services.ingestion import ingest_document

documents_bp = Blueprint("documents", __name__)


@documents_bp.route("/api/v1/documents", methods=["POST"])
def upload_document():

    if "file" not in request.files:
        return jsonify({
            "error": "No file provided"
        }), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({
            "error": "No filename provided"
        }), 400

    try:
        result = ingest_document(file)

        return jsonify(result), 201

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception:
        return jsonify({
            "error": "Document processing failed"
        }), 500


@documents_bp.route("/api/v1/documents", methods=["GET"])
def list_documents():

    result = db.session.execute(
        text("""
            SELECT
                id,
                filename,
                file_type,
                status,
                created_at
            FROM documents
            ORDER BY created_at DESC
        """)
    ).mappings().all()

    documents = [
        {
            **dict(document),
            "created_at": document["created_at"].isoformat()
        }
        for document in result
    ]

    return jsonify(documents), 200
