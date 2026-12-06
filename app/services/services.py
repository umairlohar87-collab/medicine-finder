"""Business logic and service layer for Medicine Availability Finder."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

from flask import current_app, has_app_context
from flask_login import UserMixin
import pymysql
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import execute_query, query_all, query_one

DEFAULT_LOW_STOCK_THRESHOLD = 10
DEFAULT_EXPIRY_SOON_DAYS = 30
MEDICAL_SAFETY_DISCLAIMER = (
    "Medical Safety Notice: Alternative medicine data is provided for informational "
    "reference only. Substitution must be confirmed by a qualified healthcare "
    "professional (licensed physician or pharmacist) before use."
)


class ValidationError(ValueError):
    """Raised when input or domain validation rules fail."""


class DuplicateEmailError(ValidationError):
    """Raised when attempting to register an email that already exists."""


class NotFoundError(LookupError):
    """Raised when a requested entity does not exist."""


@dataclass
class User(UserMixin):
    """Authenticated user model backed by the USER table."""

    user_id: int
    full_name: str
    email: str
    password_hash: str
    role: str = "customer"
    created_at: Optional[datetime] = None

    @property
    def id(self) -> int:
        return self.user_id

    def get_id(self) -> str:
        return str(self.user_id)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "created_at": (
                self.created_at.strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(self.created_at, datetime)
                else self.created_at
            ),
        }


# ---------------------------------------------------------------------------
# Configuration & Status Helpers
# ---------------------------------------------------------------------------
def get_low_stock_threshold() -> int:
    """Return configurable low-stock threshold (default 10)."""
    if has_app_context():
        return int(current_app.config.get("LOW_STOCK_THRESHOLD", DEFAULT_LOW_STOCK_THRESHOLD))
    return DEFAULT_LOW_STOCK_THRESHOLD


def get_expiry_soon_days() -> int:
    """Return configurable expiry alert window in days (default 30)."""
    if has_app_context():
        return int(current_app.config.get("EXPIRY_SOON_DAYS", DEFAULT_EXPIRY_SOON_DAYS))
    return DEFAULT_EXPIRY_SOON_DAYS


def compute_stock_status(quantity: int, threshold: Optional[int] = None) -> str:
    """Derive stock status label from numeric quantity."""
    limit = get_low_stock_threshold() if threshold is None else threshold
    if quantity <= 0:
        return "Out of Stock"
    if quantity <= limit:
        return "Low Stock"
    return "Available"


def get_stock_badge_class(status: str) -> str:
    """Map stock status text to CSS badge modifier class."""
    return {
        "Available": "badge-available",
        "Low Stock": "badge-low",
        "Out of Stock": "badge-out",
    }.get(status, "badge-neutral")


def _coerce_date(value: Union[date, datetime, str]) -> date:
    """Convert a date, datetime, or YYYY-MM-DD string into a date object."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return datetime.strptime(value.strip(), "%Y-%m-%d").date()
        except ValueError as exc:
            raise ValidationError("Expiry date must be in YYYY-MM-DD format.") from exc
    raise ValidationError("Invalid expiry date value.")


def compute_expiry_status(
    expiry_date: Union[date, datetime, str],
    soon_days: Optional[int] = None,
) -> str:
    """Classify batch expiry date as Expired, Expiring Soon, or Valid."""
    exp = _coerce_date(expiry_date)
    window = get_expiry_soon_days() if soon_days is None else soon_days
    today = date.today()
    if exp < today:
        return "Expired"
    if exp <= today + timedelta(days=window):
        return "Expiring Soon"
    return "Valid"


def get_expiry_badge_class(status: str) -> str:
    """Map expiry status text to CSS badge modifier class."""
    return {
        "Valid": "badge-available",
        "Expiring Soon": "badge-low",
        "Expired": "badge-out",
    }.get(status, "badge-neutral")


def _to_float(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, Decimal):
        return float(val)
    return float(val)


def _format_timestamp(ts: Any) -> str:
    if isinstance(ts, datetime):
        return ts.strftime("%Y-%m-%d %H:%M")
    return str(ts) if ts is not None else ""


# ---------------------------------------------------------------------------
# User & Authentication Services
# ---------------------------------------------------------------------------
def _row_to_user(row: Optional[Dict[str, Any]]) -> Optional[User]:
    if not row:
        return None
    return User(
        user_id=int(row["user_id"]),
        full_name=row["full_name"],
        email=row["email"],
        password_hash=row["password_hash"],
        role=row["role"],
        created_at=row.get("created_at"),
    )


def get_user_by_id(user_id: Any) -> Optional[User]:
    """Fetch a user by numeric primary key."""
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return None
    row = query_one(
        "SELECT user_id, full_name, email, password_hash, role, created_at "
        "FROM `USER` WHERE user_id = %s",
        (uid,),
    )
    return _row_to_user(row)


def get_user_by_email(email: str) -> Optional[User]:
    """Fetch a user by normalized email address."""
    normalized = (email or "").strip().lower()
    if not normalized:
        return None
    row = query_one(
        "SELECT user_id, full_name, email, password_hash, role, created_at "
        "FROM `USER` WHERE LOWER(email) = %s",
        (normalized,),
    )
    return _row_to_user(row)


def register_customer(full_name: str, email: str, password: str) -> User:
    """Register a new customer account with hashed password and unique email."""
    clean_name = (full_name or "").strip()
    clean_email = (email or "").strip().lower()
    clean_password = password or ""

    if len(clean_name) < 2:
        raise ValidationError("Full name must be at least 2 characters long.")
    if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise ValidationError("Please provide a valid email address.")
    if len(clean_password) < 6:
        raise ValidationError("Password must be at least 6 characters long.")

    if get_user_by_email(clean_email) is not None:
        raise DuplicateEmailError("An account with that email already exists.")

    password_hash = generate_password_hash(clean_password)
    try:
        _, new_id = execute_query(
            "INSERT INTO `USER` (full_name, email, password_hash, role) "
            "VALUES (%s, %s, %s, 'customer')",
            (clean_name, clean_email, password_hash),
        )
    except pymysql.err.IntegrityError as exc:
        raise DuplicateEmailError("An account with that email already exists.") from exc

    created = get_user_by_id(new_id)
    if created is None:
        raise RuntimeError("Failed to retrieve newly created user.")
    return created


def authenticate_user(email: str, password: str) -> Optional[User]:
    """Verify email/password credentials and return User on success."""
    if not email or not password:
        return None
    user = get_user_by_email(email)
    if user and check_password_hash(user.password_hash, password):
        return user
    return None


# ---------------------------------------------------------------------------
# Medicine & Customer Comparison Services
# ---------------------------------------------------------------------------
def _build_medicine_summary(row: Dict[str, Any]) -> Dict[str, Any]:
    threshold = get_low_stock_threshold()
    max_qty = int(row.get("max_qty") or 0)
    total_qty = int(row.get("total_qty") or 0)

    if max_qty > threshold:
        overall_status = "Available"
    elif total_qty > 0:
        overall_status = "Low Stock"
    else:
        overall_status = "Out of Stock"

    return {
        "id": int(row["medicine_id"]),
        "medicine_id": int(row["medicine_id"]),
        "medicine_name": row.get("medicine_name") or f"{row['brand_name']} {row['strength']}".strip(),
        "brand_name": row["brand_name"],
        "generic_name": row["generic_name"],
        "strength": row["strength"],
        "dosage_form": row["dosage_form"],
        "category": row["category"],
        "manufacturer": row.get("manufacturer") or "Generic Pharma",
        "prescription_required": bool(row.get("prescription_required", False)),
        "description": row.get("description") or "",
        "is_active": bool(row.get("is_active", True)),
        "available_pharmacies": int(row.get("available_pharmacies") or 0),
        "total_pharmacies": int(row.get("total_pharmacies") or 0),
        "min_price": _to_float(row.get("min_price")),
        "max_price": _to_float(row.get("max_price")),
        "overall_status": overall_status,
        "stock_badge": get_stock_badge_class(overall_status),
    }


_MEDICINE_SUMMARY_SQL = """
    SELECT
        m.medicine_id,
        m.medicine_name,
        m.brand_name,
        m.generic_name,
        m.strength,
        m.dosage_form,
        m.category,
        m.manufacturer,
        m.prescription_required,
        m.description,
        m.is_active,
        COUNT(i.inventory_id) AS total_pharmacies,
        SUM(CASE WHEN i.quantity > 0 THEN 1 ELSE 0 END) AS available_pharmacies,
        COALESCE(MIN(i.price), 0) AS min_price,
        COALESCE(MAX(i.price), 0) AS max_price,
        COALESCE(MAX(i.quantity), 0) AS max_qty,
        COALESCE(SUM(i.quantity), 0) AS total_qty
    FROM `MEDICINE` m
    LEFT JOIN `INVENTORY` i ON m.medicine_id = i.medicine_id
"""


def validate_search_query(query: str) -> str:
    """Validate and trim search query input."""
    cleaned = (query or "").strip()
    if not cleaned:
        raise ValidationError("Please enter a medicine name")
    return cleaned


def search_medicines(query: str) -> List[Dict[str, Any]]:
    """Search active medicines by brand_name, medicine_name, or generic_name."""
    term = validate_search_query(query)
    like_pattern = f"%{term}%"
    rows = query_all(
        _MEDICINE_SUMMARY_SQL
        + """
        WHERE m.is_active = TRUE
          AND (
              LOWER(m.brand_name) LIKE LOWER(%s)
              OR LOWER(m.generic_name) LIKE LOWER(%s)
              OR LOWER(COALESCE(m.medicine_name, '')) LIKE LOWER(%s)
          )
        GROUP BY m.medicine_id
        ORDER BY m.brand_name ASC
        """,
        (like_pattern, like_pattern, like_pattern),
    )
    return [_build_medicine_summary(r) for r in rows]


def get_all_medicines_summary(include_inactive: bool = False) -> List[Dict[str, Any]]:
    """Return medicines with aggregated stock and price summaries."""
    where_clause = "" if include_inactive else "WHERE m.is_active = TRUE "
    rows = query_all(
        _MEDICINE_SUMMARY_SQL
        + where_clause
        + "GROUP BY m.medicine_id ORDER BY m.medicine_id ASC"
    )
    return [_build_medicine_summary(r) for r in rows]


def get_medicine_by_id(medicine_id: int, include_inactive: bool = False) -> Optional[Dict[str, Any]]:
    """Return a single medicine summary by ID, or None if missing/inactive."""
    active_filter = "" if include_inactive else "AND m.is_active = TRUE "
    row = query_one(
        _MEDICINE_SUMMARY_SQL
        + f"WHERE m.medicine_id = %s {active_filter}GROUP BY m.medicine_id",
        (medicine_id,),
    )
    return _build_medicine_summary(row) if row else None


def _enrich_inventory_row(row: Dict[str, Any]) -> Dict[str, Any]:
    exp_date = _coerce_date(row["expiry_date"])
    qty = int(row["quantity"])
    price = _to_float(row["price"])
    stock_status = compute_stock_status(qty)
    expiry_status = compute_expiry_status(exp_date)
    days_remaining = (exp_date - date.today()).days

    return {
        "id": int(row["inventory_id"]),
        "inventory_id": int(row["inventory_id"]),
        "medicine_id": int(row["medicine_id"]),
        "pharmacy_id": int(row["pharmacy_id"]),
        "batch_no": row.get("batch_no") or f"BATCH-{row['inventory_id']:03d}",
        "pack_size": row.get("pack_size") or "",
        "shelf_location": row.get("shelf_location") or "",
        "price": price,
        "quantity": qty,
        "expiry_date": exp_date,
        "expiry_date_str": exp_date.strftime("%Y-%m-%d"),
        "last_updated": _format_timestamp(row.get("last_updated")),
        "stock_status": stock_status,
        "stock_badge": get_stock_badge_class(stock_status),
        "expiry_status": expiry_status,
        "expiry_badge": get_expiry_badge_class(expiry_status),
        "days_remaining": days_remaining,
        "medicine": {
            "id": int(row["medicine_id"]),
            "medicine_id": int(row["medicine_id"]),
            "brand_name": row["brand_name"],
            "generic_name": row["generic_name"],
            "strength": row["strength"],
            "dosage_form": row["dosage_form"],
            "category": row["category"],
            "is_active": bool(row.get("is_active", True)),
        },
        "pharmacy": {
            "id": int(row["pharmacy_id"]),
            "pharmacy_id": int(row["pharmacy_id"]),
            "name": row["pharmacy_name"],
            "pharmacy_name": row["pharmacy_name"],
            "address": row["address"],
            "area": row["area"],
            "city": row["area"],
            "phone": row["phone"],
            "opening_hours": row.get("opening_hours") or "09:00 AM - 10:00 PM",
            "license_no": row.get("license_no") or "",
            "distance_km": _to_float(row.get("distance_km") or 1.0),
        },
    }


_INVENTORY_JOIN_SQL = """
    SELECT
        i.inventory_id,
        i.medicine_id,
        i.pharmacy_id,
        i.batch_no,
        i.pack_size,
        i.shelf_location,
        i.price,
        i.quantity,
        i.expiry_date,
        i.last_updated,
        m.brand_name,
        m.generic_name,
        m.strength,
        m.dosage_form,
        m.category,
        m.is_active,
        p.pharmacy_name,
        p.address,
        p.area,
        p.phone,
        p.opening_hours,
        p.license_no,
        p.distance_km
    FROM `INVENTORY` i
    INNER JOIN `MEDICINE` m ON i.medicine_id = m.medicine_id
    INNER JOIN `PHARMACY` p ON i.pharmacy_id = p.pharmacy_id
"""


def get_medicine_comparison(medicine_id: int) -> List[Dict[str, Any]]:
    """Return pharmacy stock & price comparison for an active medicine."""
    rows = query_all(
        _INVENTORY_JOIN_SQL
        + """
        WHERE i.medicine_id = %s AND m.is_active = TRUE
        ORDER BY (i.quantity <= 0) ASC, i.price ASC, p.pharmacy_name ASC
        """,
        (medicine_id,),
    )
    return [_enrich_inventory_row(r) for r in rows]


def get_medicine_alternatives(medicine_id: int) -> Dict[str, Any]:
    """Return doctor-approved alternatives along with the mandatory safety disclaimer."""
    rows = query_all(
        """
        SELECT
            a.alternative_id,
            a.medicine_id,
            a.alternative_medicine_id,
            a.alternative_name,
            a.generic_name,
            a.approval_note,
            a.source_or_verified_by,
            tm.brand_name AS target_brand_name,
            tm.strength AS target_strength,
            tm.category AS target_category,
            tm.is_active AS target_is_active,
            COALESCE(MIN(inv.price), 0) AS min_price,
            COALESCE(MAX(inv.quantity), 0) AS max_qty,
            COALESCE(SUM(inv.quantity), 0) AS total_qty
        FROM `ALTERNATIVE` a
        LEFT JOIN `MEDICINE` tm
            ON a.alternative_medicine_id = tm.medicine_id AND tm.is_active = TRUE
        LEFT JOIN `INVENTORY` inv
            ON tm.medicine_id = inv.medicine_id
        WHERE a.medicine_id = %s
        GROUP BY
            a.alternative_id,
            a.medicine_id,
            a.alternative_medicine_id,
            a.alternative_name,
            a.generic_name,
            a.approval_note,
            a.source_or_verified_by,
            tm.brand_name,
            tm.strength,
            tm.category,
            tm.is_active
        ORDER BY a.alternative_id ASC
        """,
        (medicine_id,),
    )

    alternatives: List[Dict[str, Any]] = []
    threshold = get_low_stock_threshold()
    for row in rows:
        target_id = row.get("alternative_medicine_id")
        max_qty = int(row.get("max_qty") or 0)
        total_qty = int(row.get("total_qty") or 0)
        if target_id and row.get("target_is_active"):
            if max_qty > threshold:
                overall_status = "Available"
            elif total_qty > 0:
                overall_status = "Low Stock"
            else:
                overall_status = "Out of Stock"
        else:
            overall_status = "Consult Pharmacist"

        alternatives.append(
            {
                "alternative_id": int(row["alternative_id"]),
                "medicine_id": int(row["medicine_id"]),
                "alternative_medicine_id": int(target_id) if target_id else None,
                "id": int(target_id) if (target_id and row.get("target_is_active")) else None,
                "alternative_name": row["alternative_name"],
                "brand_name": row.get("target_brand_name") or row["alternative_name"],
                "generic_name": row["generic_name"],
                "strength": row.get("target_strength") or "",
                "category": row.get("target_category") or "Verified Therapeutic Alternative",
                "approval_note": row["approval_note"],
                "source_or_verified_by": row["source_or_verified_by"],
                "min_price": _to_float(row.get("min_price")),
                "overall_status": overall_status,
                "stock_badge": get_stock_badge_class(overall_status),
            }
        )

    return {
        "medicine_id": medicine_id,
        "alternatives": alternatives,
        "safety_disclaimer": MEDICAL_SAFETY_DISCLAIMER,
    }


# ---------------------------------------------------------------------------
# Admin Dashboard, Catalog, Pharmacy, Inventory & Expiry Services
# ---------------------------------------------------------------------------
def get_dashboard_stats() -> Dict[str, int]:
    """Return aggregate KPI counts for the admin and home dashboards."""
    threshold = get_low_stock_threshold()
    soon_days = get_expiry_soon_days()

    med_row = query_one(
        "SELECT COUNT(*) AS total_active_medicines FROM `MEDICINE` WHERE is_active = TRUE"
    ) or {}
    pharm_row = query_one("SELECT COUNT(*) AS total_pharmacies FROM `PHARMACY`") or {}
    inv_row = query_one(
        """
        SELECT
            COUNT(*) AS total_inventory,
            SUM(CASE WHEN i.quantity > %s THEN 1 ELSE 0 END) AS available_items,
            SUM(CASE WHEN i.quantity BETWEEN 1 AND %s THEN 1 ELSE 0 END) AS low_stock_items,
            SUM(CASE WHEN i.quantity = 0 THEN 1 ELSE 0 END) AS out_of_stock_items,
            SUM(CASE WHEN i.quantity <= %s THEN 1 ELSE 0 END) AS low_or_out_stock,
            SUM(CASE WHEN i.expiry_date < CURDATE() THEN 1 ELSE 0 END) AS expired_items,
            SUM(CASE WHEN i.expiry_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL %s DAY) THEN 1 ELSE 0 END) AS near_expiry_items,
            SUM(CASE WHEN i.expiry_date <= DATE_ADD(CURDATE(), INTERVAL %s DAY) THEN 1 ELSE 0 END) AS expiring_soon
        FROM `INVENTORY` i
        INNER JOIN `MEDICINE` m ON i.medicine_id = m.medicine_id
        WHERE m.is_active = TRUE
        """,
        (threshold, threshold, threshold, soon_days, soon_days),
    ) or {}

    return {
        "total_medicines": int(med_row.get("total_active_medicines") or 0),
        "total_pharmacies": int(pharm_row.get("total_pharmacies") or 0),
        "total_inventory": int(inv_row.get("total_inventory") or 0),
        "available_items": int(inv_row.get("available_items") or 0),
        "low_stock_items": int(inv_row.get("low_stock_items") or 0),
        "out_of_stock_items": int(inv_row.get("out_of_stock_items") or 0),
        "low_or_out_stock": int(inv_row.get("low_or_out_stock") or 0),
        "expired_items": int(inv_row.get("expired_items") or 0),
        "near_expiry_items": int(inv_row.get("near_expiry_items") or 0),
        "expiring_soon": int(inv_row.get("expiring_soon") or 0),
    }


def create_medicine(
    brand_name: str,
    generic_name: str,
    category: str,
    dosage_form: str = "Tablet",
    strength: str = "Standard",
    manufacturer: str = "Generic Pharma",
    prescription_required: bool = False,
    description: str = "",
) -> Dict[str, Any]:
    """Create a new medicine entry after validating required fields."""
    b_name = (brand_name or "").strip()
    g_name = (generic_name or "").strip()
    cat = (category or "").strip()
    d_form = (dosage_form or "Tablet").strip() or "Tablet"
    str_val = (strength or "Standard").strip() or "Standard"
    mfg = (manufacturer or "Generic Pharma").strip() or "Generic Pharma"
    desc = (description or "").strip() or f"{b_name} ({g_name}) {str_val} {d_form}."

    if not b_name or not g_name or not cat:
        raise ValidationError("Brand name, generic name, and category are required.")

    med_name = f"{b_name} {str_val}".strip()
    _, new_id = execute_query(
        """
        INSERT INTO `MEDICINE` (
            medicine_name, brand_name, generic_name, strength, dosage_form, category,
            manufacturer, prescription_required, description, is_active
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)
        """,
        (med_name, b_name, g_name, str_val, d_form, cat, mfg, bool(prescription_required), desc),
    )
    med = get_medicine_by_id(new_id, include_inactive=True)
    if med is None:
        raise RuntimeError("Failed to retrieve newly created medicine.")
    return med


def update_medicine(
    medicine_id: int,
    brand_name: Optional[str] = None,
    generic_name: Optional[str] = None,
    strength: Optional[str] = None,
    dosage_form: Optional[str] = None,
    category: Optional[str] = None,
    manufacturer: Optional[str] = None,
    prescription_required: Optional[bool] = None,
    description: Optional[str] = None,
    is_active: Optional[bool] = None,
) -> Dict[str, Any]:
    """Update medicine fields or toggle soft-delete status (`is_active`)."""
    existing = get_medicine_by_id(medicine_id, include_inactive=True)
    if existing is None:
        raise NotFoundError(f"Medicine #{medicine_id} not found.")

    new_brand = existing["brand_name"] if brand_name is None else brand_name.strip()
    new_generic = existing["generic_name"] if generic_name is None else generic_name.strip()
    new_strength = existing["strength"] if strength is None else strength.strip()
    new_form = existing["dosage_form"] if dosage_form is None else dosage_form.strip()
    new_category = existing["category"] if category is None else category.strip()
    new_mfg = existing["manufacturer"] if manufacturer is None else manufacturer.strip()
    new_rx = (
        existing["prescription_required"]
        if prescription_required is None
        else bool(prescription_required)
    )
    new_desc = existing["description"] if description is None else description.strip()
    new_active = existing["is_active"] if is_active is None else bool(is_active)

    if not new_brand or not new_generic or not new_category:
        raise ValidationError("Brand name, generic name, and category cannot be empty.")

    execute_query(
        """
        UPDATE `MEDICINE`
        SET brand_name = %s,
            generic_name = %s,
            strength = %s,
            dosage_form = %s,
            category = %s,
            manufacturer = %s,
            prescription_required = %s,
            description = %s,
            is_active = %s
        WHERE medicine_id = %s
        """,
        (
            new_brand,
            new_generic,
            new_strength or "Standard",
            new_form or "Tablet",
            new_category,
            new_mfg or "Generic Pharma",
            new_rx,
            new_desc,
            new_active,
            medicine_id,
        ),
    )
    updated = get_medicine_by_id(medicine_id, include_inactive=True)
    if updated is None:
        raise RuntimeError("Failed to retrieve updated medicine.")
    return updated


def get_all_pharmacies_summary() -> List[Dict[str, Any]]:
    """Return all pharmacies enriched with inventory counts."""
    threshold = get_low_stock_threshold()
    rows = query_all(
        """
        SELECT
            p.pharmacy_id,
            p.pharmacy_name,
            p.address,
            p.area,
            p.phone,
            p.opening_hours,
            p.license_no,
            p.distance_km,
            COUNT(i.inventory_id) AS total_items,
            SUM(CASE WHEN i.quantity > 0 THEN 1 ELSE 0 END) AS in_stock_items,
            SUM(CASE WHEN i.quantity <= %s THEN 1 ELSE 0 END) AS alert_items
        FROM `PHARMACY` p
        LEFT JOIN `INVENTORY` i ON p.pharmacy_id = i.pharmacy_id
        GROUP BY p.pharmacy_id
        ORDER BY p.pharmacy_id ASC
        """,
        (threshold,),
    )
    return [
        {
            "id": int(r["pharmacy_id"]),
            "pharmacy_id": int(r["pharmacy_id"]),
            "name": r["pharmacy_name"],
            "pharmacy_name": r["pharmacy_name"],
            "address": r["address"],
            "area": r["area"],
            "city": r["area"],
            "phone": r["phone"],
            "opening_hours": r.get("opening_hours") or "09:00 AM - 10:00 PM",
            "license_no": r.get("license_no") or "",
            "distance_km": _to_float(r.get("distance_km") or 1.0),
            "total_items": int(r.get("total_items") or 0),
            "in_stock_items": int(r.get("in_stock_items") or 0),
            "alert_items": int(r.get("alert_items") or 0),
        }
        for r in rows
    ]


def get_pharmacy_by_id(pharmacy_id: int) -> Optional[Dict[str, Any]]:
    """Return a single pharmacy record by ID."""
    row = query_one(
        "SELECT pharmacy_id, pharmacy_name, address, area, phone, opening_hours, license_no, distance_km "
        "FROM `PHARMACY` WHERE pharmacy_id = %s",
        (pharmacy_id,),
    )
    if not row:
        return None
    return {
        "id": int(row["pharmacy_id"]),
        "pharmacy_id": int(row["pharmacy_id"]),
        "name": row["pharmacy_name"],
        "pharmacy_name": row["pharmacy_name"],
        "address": row["address"],
        "area": row["area"],
        "city": row["area"],
        "phone": row["phone"],
        "opening_hours": row.get("opening_hours") or "09:00 AM - 10:00 PM",
        "license_no": row.get("license_no") or "",
        "distance_km": _to_float(row.get("distance_km") or 1.0),
    }


def create_pharmacy(
    pharmacy_name: str,
    address: str,
    area: str,
    phone: str,
    opening_hours: str = "09:00 AM - 10:00 PM",
    license_no: str = "",
    distance_km: float = 1.0,
) -> Dict[str, Any]:
    """Create a new pharmacy record."""
    name = (pharmacy_name or "").strip()
    addr = (address or "").strip()
    area_val = (area or "").strip()
    phone_val = (phone or "").strip()

    if not name or not addr or not area_val or not phone_val:
        raise ValidationError("Pharmacy name, address, area, and phone are required.")

    try:
        dist = float(distance_km)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Distance must be a valid number.") from exc
    if dist < 0:
        raise ValidationError("Distance cannot be negative.")

    _, new_id = execute_query(
        """
        INSERT INTO `PHARMACY` (
            pharmacy_name, address, area, phone, opening_hours, license_no, distance_km
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            name,
            addr,
            area_val,
            phone_val,
            (opening_hours or "09:00 AM - 10:00 PM").strip(),
            (license_no or "").strip(),
            dist,
        ),
    )
    created = get_pharmacy_by_id(new_id)
    if created is None:
        raise RuntimeError("Failed to retrieve newly created pharmacy.")
    return created


def update_pharmacy(
    pharmacy_id: int,
    pharmacy_name: Optional[str] = None,
    address: Optional[str] = None,
    area: Optional[str] = None,
    phone: Optional[str] = None,
    opening_hours: Optional[str] = None,
    license_no: Optional[str] = None,
    distance_km: Optional[float] = None,
) -> Dict[str, Any]:
    """Update an existing pharmacy record."""
    existing = get_pharmacy_by_id(pharmacy_id)
    if existing is None:
        raise NotFoundError(f"Pharmacy #{pharmacy_id} not found.")

    name = existing["pharmacy_name"] if pharmacy_name is None else pharmacy_name.strip()
    addr = existing["address"] if address is None else address.strip()
    area_val = existing["area"] if area is None else area.strip()
    phone_val = existing["phone"] if phone is None else phone.strip()
    hours = existing["opening_hours"] if opening_hours is None else opening_hours.strip()
    lic = existing["license_no"] if license_no is None else license_no.strip()
    dist = existing["distance_km"] if distance_km is None else float(distance_km)

    if not name or not addr or not area_val or not phone_val:
        raise ValidationError("Pharmacy name, address, area, and phone cannot be empty.")
    if dist < 0:
        raise ValidationError("Distance cannot be negative.")

    execute_query(
        """
        UPDATE `PHARMACY`
        SET pharmacy_name = %s,
            address = %s,
            area = %s,
            phone = %s,
            opening_hours = %s,
            license_no = %s,
            distance_km = %s
        WHERE pharmacy_id = %s
        """,
        (name, addr, area_val, phone_val, hours, lic, dist, pharmacy_id),
    )
    updated = get_pharmacy_by_id(pharmacy_id)
    if updated is None:
        raise RuntimeError("Failed to retrieve updated pharmacy.")
    return updated


def get_all_inventory_rows(
    status_filter: Optional[str] = None,
    pharmacy_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Return enriched inventory rows filtered optionally by stock status or pharmacy."""
    conditions = ["m.is_active = TRUE"]
    params: List[Any] = []

    if pharmacy_id:
        conditions.append("i.pharmacy_id = %s")
        params.append(int(pharmacy_id))

    threshold = get_low_stock_threshold()
    if status_filter == "Available":
        conditions.append("i.quantity > %s")
        params.append(threshold)
    elif status_filter == "Low Stock":
        conditions.append("i.quantity BETWEEN 1 AND %s")
        params.append(threshold)
    elif status_filter == "Out of Stock":
        conditions.append("i.quantity = 0")

    where_sql = "WHERE " + " AND ".join(conditions)
    rows = query_all(
        _INVENTORY_JOIN_SQL
        + f" {where_sql} ORDER BY m.medicine_id ASC, p.pharmacy_id ASC",
        tuple(params),
    )
    return [_enrich_inventory_row(r) for r in rows]


def update_inventory_entry(
    inventory_id: Optional[int] = None,
    medicine_id: Optional[int] = None,
    pharmacy_id: Optional[int] = None,
    price: Any = None,
    quantity: Any = None,
    expiry_date: Any = None,
    batch_no: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate and update (or upsert) inventory price, quantity, and expiry date."""
    try:
        parsed_price = float(price)
        parsed_qty = int(quantity)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Quantity must be an integer and price must be numeric.") from exc

    if parsed_price < 0:
        raise ValidationError("Price cannot be negative.")
    if parsed_qty < 0:
        raise ValidationError("Quantity cannot be negative.")

    parsed_expiry: Optional[date] = None
    if expiry_date is not None and str(expiry_date).strip() != "":
        parsed_expiry = _coerce_date(expiry_date)

    if inventory_id is not None:
        existing = query_one(
            "SELECT inventory_id, expiry_date, batch_no FROM `INVENTORY` WHERE inventory_id = %s",
            (int(inventory_id),),
        )
        if existing is None:
            raise NotFoundError(f"Inventory entry #{inventory_id} not found.")

        final_expiry = parsed_expiry or _coerce_date(existing["expiry_date"])
        final_batch = (batch_no or "").strip() or existing["batch_no"]
        execute_query(
            """
            UPDATE `INVENTORY`
            SET price = %s,
                quantity = %s,
                expiry_date = %s,
                batch_no = %s,
                last_updated = CURRENT_TIMESTAMP
            WHERE inventory_id = %s
            """,
            (parsed_price, parsed_qty, final_expiry, final_batch, int(inventory_id)),
        )
        updated_row = query_one(
            _INVENTORY_JOIN_SQL + " WHERE i.inventory_id = %s",
            (int(inventory_id),),
        )
        if updated_row is None:
            raise RuntimeError("Failed to fetch updated inventory record.")
        return _enrich_inventory_row(updated_row)

    if medicine_id is None or pharmacy_id is None:
        raise ValidationError("Provide inventory_id or both medicine_id and pharmacy_id.")
    if parsed_expiry is None:
        raise ValidationError("Expiry date is required when creating or upserting inventory.")

    med = get_medicine_by_id(int(medicine_id), include_inactive=True)
    if med is None:
        raise NotFoundError(f"Medicine #{medicine_id} not found.")
    pharm = get_pharmacy_by_id(int(pharmacy_id))
    if pharm is None:
        raise NotFoundError(f"Pharmacy #{pharmacy_id} not found.")

    final_batch = (batch_no or "").strip() or f"B-{int(medicine_id):02d}{int(pharmacy_id):02d}"
    execute_query(
        """
        INSERT INTO `INVENTORY` (medicine_id, pharmacy_id, batch_no, price, quantity, expiry_date, last_updated)
        VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
        ON DUPLICATE KEY UPDATE
            price = VALUES(price),
            quantity = VALUES(quantity),
            expiry_date = VALUES(expiry_date),
            batch_no = VALUES(batch_no),
            last_updated = CURRENT_TIMESTAMP
        """,
        (int(medicine_id), int(pharmacy_id), final_batch, parsed_price, parsed_qty, parsed_expiry),
    )
    updated_row = query_one(
        _INVENTORY_JOIN_SQL + " WHERE i.medicine_id = %s AND i.pharmacy_id = %s",
        (int(medicine_id), int(pharmacy_id)),
    )
    if updated_row is None:
        raise RuntimeError("Failed to fetch upserted inventory record.")
    return _enrich_inventory_row(updated_row)


def get_expiry_alerts(status_filter: Optional[str] = "all") -> List[Dict[str, Any]]:
    """Query expired and near-expiry (<= configured days) or filtered inventory items."""
    soon_days = get_expiry_soon_days()
    conditions = ["m.is_active = TRUE"]
    params: List[Any] = []

    if status_filter == "Expired":
        conditions.append("i.expiry_date < CURDATE()")
    elif status_filter == "Expiring Soon":
        conditions.append("i.expiry_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL %s DAY)")
        params.append(soon_days)
    elif status_filter == "Valid":
        conditions.append("i.expiry_date > DATE_ADD(CURDATE(), INTERVAL %s DAY)")
        params.append(soon_days)
    elif status_filter == "alerts":
        conditions.append("i.expiry_date <= DATE_ADD(CURDATE(), INTERVAL %s DAY)")
        params.append(soon_days)

    where_sql = "WHERE " + " AND ".join(conditions)
    rows = query_all(
        _INVENTORY_JOIN_SQL + f" {where_sql} ORDER BY i.expiry_date ASC, p.pharmacy_name ASC",
        tuple(params),
    )
    return [_enrich_inventory_row(r) for r in rows]
