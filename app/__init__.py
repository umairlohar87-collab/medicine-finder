"""Flask application factory and extension initialization."""

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template
from flask_login import LoginManager

from app.config import Config
from app.db import init_app as init_db
from app.routes._helpers import wants_json
from app.services import get_user_by_id

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id: str):
    """Load user for Flask-Login session persistence."""
    return get_user_by_id(user_id)


def create_app(config_class=Config) -> Flask:
    """Create and configure the Medicine Finder Flask application."""
    load_dotenv(override=True)

    app = Flask(__name__)
    app.config.from_object(config_class)

    init_db(app)
    login_manager.init_app(app)

    from app.routes import register_blueprints

    register_blueprints(app)

    @app.errorhandler(404)
    def not_found_error(_error):
        if wants_json():
            return jsonify({"error": "Resource not found."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        if wants_json():
            return jsonify({"error": "Internal server error."}), 500
        return render_template("errors/500.html"), 500

    return app
