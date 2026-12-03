"""Public landing and home page routes."""

from flask import Blueprint, render_template

from app.services.mock_data import get_all_medicines_summary, get_dashboard_stats

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Render the home page with medicine search bar and live catalog stats."""
    stats = get_dashboard_stats()
    featured_medicines = get_all_medicines_summary()
    return render_template(
        "index.html",
        stats=stats,
        featured_medicines=featured_medicines,
    )
