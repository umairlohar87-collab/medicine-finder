"""Admin routes protected by @admin_required for catalog, pharmacy, inventory, and expiry monitoring."""

from functools import wraps

from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user

from app.routes._helpers import get_payload, parse_bool, wants_json
from app.services import (
    NotFoundError,
    ValidationError,
    create_medicine,
    create_pharmacy,
    get_all_inventory_rows,
    get_all_medicines_summary,
    get_all_pharmacies_summary,
    get_dashboard_stats,
    get_expiry_alerts,
    update_inventory_entry,
    update_medicine,
    update_pharmacy,
)

admin_bp = Blueprint("admin", __name__)


def _is_authenticated_user() -> bool:
    return bool(session.get("user_id") or current_user.is_authenticated)


def _is_admin_user() -> bool:
    if session.get("role") == "admin":
        return True
    return bool(current_user.is_authenticated and getattr(current_user, "is_admin", False))


def admin_required(view_func):
    """Ensure the caller is authenticated and holds the 'admin' role."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not _is_authenticated_user():
            if wants_json():
                return jsonify({"error": "Authentication required."}), 401
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        if not _is_admin_user():
            if wants_json():
                return jsonify({"error": "Administrator access is required."}), 403
            flash("Administrator access is required to view this section.", "danger")
            return redirect(url_for("main.index"))
        return view_func(*args, **kwargs)

    return wrapped


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Return summary counts and urgent stock/expiry alerts."""
    stats = get_dashboard_stats()
    low_stock_alerts = [
        row
        for row in get_all_inventory_rows()
        if row["stock_status"] in ("Low Stock", "Out of Stock")
    ]
    expiring_alerts = get_expiry_alerts(status_filter="alerts")
    expiry_days = current_app.config.get("EXPIRY_SOON_DAYS", 30)

    if wants_json():
        return jsonify(
            {
                "stats": stats,
                "low_stock_count": len(low_stock_alerts),
                "expiry_alert_count": len(expiring_alerts),
                "expiry_window_days": expiry_days,
            }
        ), 200

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        low_stock_alerts=low_stock_alerts,
        expiring_alerts=expiring_alerts,
        expiry_days=expiry_days,
    )


@admin_bp.route("/medicines", methods=["GET", "POST"])
@admin_required
def medicines():
    """List medicines or add a new medicine to the catalog."""
    if request.method == "POST":
        payload = get_payload()
        rx = parse_bool(payload.get("prescription_required"), default=False)
        try:
            med = create_medicine(
                brand_name=payload.get("brand_name", ""),
                generic_name=payload.get("generic_name", ""),
                category=payload.get("category", ""),
                dosage_form=payload.get("dosage_form", "Tablet"),
                strength=payload.get("strength", "Standard"),
                manufacturer=payload.get("manufacturer", "Generic Pharma"),
                prescription_required=rx,
                description=payload.get("description", ""),
            )
        except ValidationError as exc:
            if wants_json():
                return jsonify({"error": str(exc)}), 400
            flash(str(exc), "warning")
        else:
            if wants_json():
                return jsonify({"message": "Medicine created.", "medicine": med}), 201
            flash(f"Added '{med['brand_name']}' to the catalog.", "success")
            return redirect(url_for("admin.medicines"))

    medicines_list = get_all_medicines_summary(include_inactive=True)
    if wants_json():
        return jsonify({"medicines": medicines_list}), 200
    return render_template("admin/medicines.html", medicines=medicines_list)


@admin_bp.route("/medicines/<int:medicine_id>/edit", methods=["POST"])
@admin_required
def edit_medicine(medicine_id: int):
    """Edit an existing medicine or toggle its soft-delete (is_active) flag."""
    payload = get_payload()
    action = (payload.get("action") or "").strip().lower()

    is_active = None
    if action == "deactivate":
        is_active = False
    elif action == "activate":
        is_active = True
    elif "is_active" in payload:
        is_active = parse_bool(payload.get("is_active"), default=True)

    rx = (
        parse_bool(payload.get("prescription_required"))
        if "prescription_required" in payload
        else None
    )

    try:
        updated = update_medicine(
            medicine_id=medicine_id,
            brand_name=payload.get("brand_name"),
            generic_name=payload.get("generic_name"),
            strength=payload.get("strength"),
            dosage_form=payload.get("dosage_form"),
            category=payload.get("category"),
            manufacturer=payload.get("manufacturer"),
            prescription_required=rx,
            description=payload.get("description"),
            is_active=is_active,
        )
    except NotFoundError as exc:
        if wants_json():
            return jsonify({"error": str(exc)}), 404
        flash(str(exc), "danger")
        return redirect(url_for("admin.medicines"))
    except ValidationError as exc:
        if wants_json():
            return jsonify({"error": str(exc)}), 400
        flash(str(exc), "warning")
        return redirect(url_for("admin.medicines"))

    if wants_json():
        return jsonify({"message": "Medicine updated.", "medicine": updated}), 200
    status_note = "deactivated" if not updated["is_active"] else "updated"
    flash(f"Medicine '{updated['brand_name']}' {status_note}.", "success")
    return redirect(url_for("admin.medicines"))


@admin_bp.route("/pharmacies", methods=["GET", "POST"])
@admin_required
def pharmacies():
    """List pharmacies or add a new pharmacy branch."""
    if request.method == "POST":
        payload = get_payload()
        try:
            pharm = create_pharmacy(
                pharmacy_name=payload.get("pharmacy_name") or payload.get("name", ""),
                address=payload.get("address", ""),
                area=payload.get("area") or payload.get("city", ""),
                phone=payload.get("phone", ""),
                opening_hours=payload.get("opening_hours", "09:00 AM - 10:00 PM"),
                license_no=payload.get("license_no", ""),
                distance_km=payload.get("distance_km", 1.0) or 1.0,
            )
        except ValidationError as exc:
            if wants_json():
                return jsonify({"error": str(exc)}), 400
            flash(str(exc), "warning")
        else:
            if wants_json():
                return jsonify({"message": "Pharmacy created.", "pharmacy": pharm}), 201
            flash(f"Added pharmacy '{pharm['pharmacy_name']}'.", "success")
            return redirect(url_for("admin.pharmacies"))

    pharmacies_list = get_all_pharmacies_summary()
    if wants_json():
        return jsonify({"pharmacies": pharmacies_list}), 200
    return render_template("admin/pharmacies.html", pharmacies=pharmacies_list)


@admin_bp.route("/pharmacies/<int:pharmacy_id>/edit", methods=["POST"])
@admin_required
def edit_pharmacy(pharmacy_id: int):
    """Update an existing pharmacy record."""
    payload = get_payload()
    dist_raw = payload.get("distance_km")
    dist_val = float(dist_raw) if dist_raw not in (None, "") else None
    try:
        updated = update_pharmacy(
            pharmacy_id=pharmacy_id,
            pharmacy_name=payload.get("pharmacy_name") or payload.get("name"),
            address=payload.get("address"),
            area=payload.get("area") or payload.get("city"),
            phone=payload.get("phone"),
            opening_hours=payload.get("opening_hours"),
            license_no=payload.get("license_no"),
            distance_km=dist_val,
        )
    except NotFoundError as exc:
        if wants_json():
            return jsonify({"error": str(exc)}), 404
        flash(str(exc), "danger")
        return redirect(url_for("admin.pharmacies"))
    except (ValidationError, ValueError) as exc:
        if wants_json():
            return jsonify({"error": str(exc)}), 400
        flash(str(exc), "warning")
        return redirect(url_for("admin.pharmacies"))

    if wants_json():
        return jsonify({"message": "Pharmacy updated.", "pharmacy": updated}), 200
    flash(f"Updated pharmacy '{updated['pharmacy_name']}'.", "success")
    return redirect(url_for("admin.pharmacies"))


@admin_bp.route("/inventory", methods=["GET", "POST"])
@admin_required
def inventory():
    """Display inventory across all pharmacies and support inline updates."""
    if request.method == "POST":
        return update_inventory()

    status_filter = request.args.get("status", "all")
    pharmacy_filter = request.args.get("pharmacy_id", type=int)

    rows = get_all_inventory_rows(
        status_filter=status_filter,
        pharmacy_id=pharmacy_filter,
    )
    if wants_json():
        return jsonify(
            {
                "count": len(rows),
                "inventory": [{**r, "expiry_date": r["expiry_date_str"]} for r in rows],
            }
        ), 200

    pharmacies_list = get_all_pharmacies_summary()
    return render_template(
        "admin/inventory.html",
        inventory_rows=rows,
        pharmacies=pharmacies_list,
        status_filter=status_filter,
        pharmacy_filter=pharmacy_filter,
    )


@admin_bp.route("/inventory/update", methods=["POST"])
@admin_required
def update_inventory():
    """Update price, quantity, and expiry date for a medicine at a pharmacy."""
    payload = get_payload()
    inv_id_raw = payload.get("inventory_id")
    med_id_raw = payload.get("medicine_id")
    pharm_id_raw = payload.get("pharmacy_id")

    try:
        inv_id = int(inv_id_raw) if inv_id_raw not in (None, "") else None
        med_id = int(med_id_raw) if med_id_raw not in (None, "") else None
        pharm_id = int(pharm_id_raw) if pharm_id_raw not in (None, "") else None
    except ValueError:
        if wants_json():
            return jsonify({"error": "Invalid inventory, medicine, or pharmacy ID."}), 400
        flash("Invalid inventory identifier provided.", "warning")
        return redirect(url_for("admin.inventory"))

    try:
        updated = update_inventory_entry(
            inventory_id=inv_id,
            medicine_id=med_id,
            pharmacy_id=pharm_id,
            price=payload.get("price"),
            quantity=payload.get("quantity"),
            expiry_date=payload.get("expiry_date"),
            batch_no=payload.get("batch_no"),
        )
    except NotFoundError as exc:
        if wants_json():
            return jsonify({"error": str(exc)}), 404
        flash(str(exc), "danger")
        return redirect(url_for("admin.inventory"))
    except ValidationError as exc:
        if wants_json():
            return jsonify({"error": str(exc)}), 400
        flash(str(exc), "warning")
        return redirect(url_for("admin.inventory"))

    if wants_json():
        return jsonify(
            {
                "message": "Inventory updated successfully.",
                "inventory": {**updated, "expiry_date": updated["expiry_date_str"]},
            }
        ), 200
    flash("Inventory entry updated.", "success")
    return redirect(url_for("admin.inventory"))


@admin_bp.route("/expiry-alerts")
@admin_bp.route("/expiry")
@admin_required
def expiry():
    """List expired and near-expiry inventory items sorted by earliest expiry."""
    default_filter = "alerts" if request.path.endswith("/expiry-alerts") else "all"
    status_filter = request.args.get("status", default_filter)
    expiry_rows = get_expiry_alerts(status_filter=status_filter)
    expiry_days = current_app.config.get("EXPIRY_SOON_DAYS", 30)

    if wants_json():
        return jsonify(
            {
                "count": len(expiry_rows),
                "expiry_window_days": expiry_days,
                "alerts": [{**r, "expiry_date": r["expiry_date_str"]} for r in expiry_rows],
            }
        ), 200

    return render_template(
        "admin/expiry.html",
        expiry_rows=expiry_rows,
        status_filter=status_filter,
        expiry_days=expiry_days,
    )
