"""Blueprint registration for Medicine Finder routes."""

from flask import Flask


def register_blueprints(app: Flask) -> None:
    """Attach all route blueprints to the Flask application."""
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.medicine import medicine_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(medicine_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(admin_bp, url_prefix="/admin")
