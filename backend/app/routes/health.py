from flask import Blueprint, jsonify
from sqlalchemy import text
from app.database import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/api/v1/health", methods=["GET"])
def health_check():

    try:
        db.session.execute(text("SELECT 1"))

        return jsonify({
            "status": "healthy",
            "application": "EngiMind",
            "database": "connected"
        }), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "unhealthy",
            "application": "EngiMind",
            "database": "disconnected"
        }), 503