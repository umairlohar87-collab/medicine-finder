"""Blueprint registration for Medicine Availability Finder."""

from flask import Flask


def register_blueprints(app: Flask) -> None:
    """Attach all route blueprints to the Flask application."""
    from app.routes.admin_routes import admin_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.customer_routes import main_bp, medicine_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(medicine_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
