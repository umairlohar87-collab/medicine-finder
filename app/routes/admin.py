"""Admin dashboard, catalog, pharmacy, inventory, and expiry monitoring routes."""

from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.services.mock_data import (
    add_mock_medicine,
    get_all_inventory_rows,
    get_all_medicines_summary,
    get_all_pharmacies_summary,
    get_dashboard_stats,
    get_expiry_rows,
    update_mock_inventory,
)

admin_bp = Blueprint("admin", __name__)


def admin_required(view_func):
    """Ensure the authenticated user holds the admin role."""

    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            flash("Administrator access is required to view this section.", "danger")
            return redirect(url_for("main.index"))
        return view_func(*args, **kwargs)

    return wrapped


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Render the admin overview with 5 KPI stat cards and urgent alerts."""
    stats = get_dashboard_stats()
    low_stock_alerts = [
        row
        for row in get_all_inventory_rows()
        if row["stock_status"] in ("Low Stock", "Out of Stock")
    ]
    expiring_alerts = [
        row
        for row in get_expiry_rows()
        if row["expiry_status"] in ("Expired", "Expiring Soon")
    ]
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        low_stock_alerts=low_stock_alerts,
        expiring_alerts=expiring_alerts,
    )


@admin_bp.route("/medicines", methods=["GET", "POST"])
@admin_required
def medicines():
    """Display medicines catalog and support mock medicine creation (FR-09)."""
    if request.method == "POST":
        brand_name = request.form.get("brand_name", "").strip()
        generic_name = request.form.get("generic_name", "").strip()
        category = request.form.get("category", "").strip()
        dosage_form = request.form.get("dosage_form", "Tablet").strip()
        strength = request.form.get("strength", "").strip()
        manufacturer = request.form.get("manufacturer", "").strip()
        rx = request.form.get("prescription_required") == "on"

        if not brand_name or not generic_name or not category:
            flash("Brand name, generic name, and category are required.", "warning")
        else:
            add_mock_medicine(
                brand_name=brand_name,
                generic_name=generic_name,
                category=category,
                dosage_form=dosage_form or "Tablet",
                strength=strength or "Standard",
                manufacturer=manufacturer or "Generic Pharma",
                prescription_required=rx,
            )
            flash(f"Added '{brand_name}' to mock catalog.", "success")
            return redirect(url_for("admin.medicines"))

    medicines_list = get_all_medicines_summary()
    return render_template("admin/medicines.html", medicines=medicines_list)


@admin_bp.route("/pharmacies")
@admin_required
def pharmacies():
    """Display registered pharmacies and their inventory summary (FR-10)."""
    pharmacies_list = get_all_pharmacies_summary()
    return render_template("admin/pharmacies.html", pharmacies=pharmacies_list)


@admin_bp.route("/inventory", methods=["GET", "POST"])
@admin_required
def inventory():
    """Display inventory across all pharmacies with stock badges and mock stock edits (FR-11)."""
    if request.method == "POST":
        try:
            inv_id = int(request.form.get("inventory_id", "0"))
            qty = int(request.form.get("quantity", "0"))
            price = float(request.form.get("price", "0"))
        except ValueError:
            flash("Please provide valid numeric values for quantity and price.", "warning")
        else:
            updated = update_mock_inventory(inv_id, qty, price)
            if updated:
                flash("Inventory entry updated in mock session.", "success")
            else:
                flash("Inventory entry not found.", "danger")
        return redirect(url_for("admin.inventory"))

    status_filter = request.args.get("status", "all")
    pharmacy_filter = request.args.get("pharmacy_id", type=int)

    rows = get_all_inventory_rows(
        status_filter=status_filter,
        pharmacy_id=pharmacy_filter,
    )
    pharmacies_list = get_all_pharmacies_summary()
    return render_template(
        "admin/inventory.html",
        inventory_rows=rows,
        pharmacies=pharmacies_list,
        status_filter=status_filter,
        pharmacy_filter=pharmacy_filter,
    )


@admin_bp.route("/expiry")
@admin_required
def expiry():
    """Display batch expiry monitoring table sorted by soonest expiry (FR-12)."""
    status_filter = request.args.get("status", "all")
    expiry_rows = get_expiry_rows(status_filter=status_filter)
    return render_template(
        "admin/expiry.html",
        expiry_rows=expiry_rows,
        status_filter=status_filter,
    )
