"""Medicine search and pharmacy price/availability comparison routes."""

from flask import Blueprint, abort, render_template, request

from app.services.mock_data import (
    get_alternatives,
    get_medicine_by_id,
    get_medicine_comparison,
    search_medicines,
)

medicine_bp = Blueprint("medicine", __name__)


@medicine_bp.route("/search")
def search():
    """Search medicines by brand name, generic name, or category."""
    query = request.args.get("q", "").strip()
    notice = None
    results = []

    if not query:
        notice = "Please enter a medicine name"
    else:
        results = search_medicines(query)
        if not results:
            notice = "No matching medicine found"

    return render_template(
        "medicine/results.html",
        query=query,
        results=results,
        notice=notice,
    )


@medicine_bp.route("/medicine/<int:medicine_id>")
def detail(medicine_id: int):
    """Display medicine details, 3-pharmacy comparison table, and alternatives."""
    medicine = get_medicine_by_id(medicine_id)
    if medicine is None:
        abort(404)

    comparison = get_medicine_comparison(medicine_id)
    alternatives = get_alternatives(medicine_id)

    return render_template(
        "medicine/detail.html",
        medicine=medicine,
        comparison=comparison,
        alternatives=alternatives,
    )
