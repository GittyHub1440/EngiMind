from flask import Flask, jsonify

from app.config import Config
from app.database import db

from app.routes.health import health_bp
from app.routes.documents import documents_bp
from app.routes.search import search_bp
from app.routes.chat import chat_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    app.register_blueprint(health_bp)
    app.register_blueprint(documents_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(chat_bp)

    @app.errorhandler(413)
    def file_too_large(error):
        return jsonify({
            "error": "File exceeds the 20 MB upload limit"
        }), 413
    
    return app