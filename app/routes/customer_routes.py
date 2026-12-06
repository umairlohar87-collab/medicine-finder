"""Customer-facing routes for home catalog, medicine search, and pharmacy comparison."""

from flask import Blueprint, abort, jsonify, render_template, request

from app.routes._helpers import wants_json
from app.services import (
    ValidationError,
    get_all_medicines_summary,
    get_dashboard_stats,
    get_medicine_alternatives,
    get_medicine_by_id,
    get_medicine_comparison,
    search_medicines,
)

main_bp = Blueprint("main", __name__)
medicine_bp = Blueprint("medicine", __name__)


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


@medicine_bp.route("/search")
def search():
    """Validate search input and return matching active medicines."""
    raw_query = request.args.get("q", "")
    query = raw_query.strip()
    notice = None
    results = []

    try:
        results = search_medicines(raw_query)
        if not results:
            notice = "No matching medicine found"
    except ValidationError as exc:
        notice = str(exc)
        if wants_json():
            return jsonify({"query": query, "results": [], "message": notice}), 400

    if wants_json():
        return jsonify(
            {
                "query": query,
                "count": len(results),
                "results": results,
                "message": notice,
            }
        ), 200

    return render_template(
        "medicine/results.html",
        query=query,
        results=results,
        notice=notice,
    )


@medicine_bp.route("/medicine/<int:medicine_id>")
def detail(medicine_id: int):
    """Return medicine details, 3-pharmacy comparison, and doctor-approved alternatives."""
    medicine = get_medicine_by_id(medicine_id)
    if medicine is None:
        if wants_json():
            return jsonify({"error": f"Medicine #{medicine_id} not found."}), 404
        abort(404)

    comparison = get_medicine_comparison(medicine_id)
    alt_bundle = get_medicine_alternatives(medicine_id)

    if wants_json():
        serialized_comparison = [
            {**row, "expiry_date": row["expiry_date_str"]} for row in comparison
        ]
        return jsonify(
            {
                "medicine": medicine,
                "comparison": serialized_comparison,
                "alternatives": alt_bundle["alternatives"],
                "safety_disclaimer": alt_bundle["safety_disclaimer"],
            }
        ), 200

    return render_template(
        "medicine/detail.html",
        medicine=medicine,
        comparison=comparison,
        alternatives=alt_bundle["alternatives"],
        safety_disclaimer=alt_bundle["safety_disclaimer"],
    )
