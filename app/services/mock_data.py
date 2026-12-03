"""In-memory mock dataset and query helpers for Phase 1 frontend development."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

LOW_STOCK_THRESHOLD = 10
EXPIRY_SOON_DAYS = 90


@dataclass
class User(UserMixin):
    """Lightweight user model compatible with Flask-Login."""

    id: int
    full_name: str
    email: str
    password_hash: str
    role: str = "user"

    @property
    def is_admin(self) -> bool:
        return self.role == "admin" or self.email.lower().startswith("admin")


# ---------------------------------------------------------------------------
# Mock Users
# ---------------------------------------------------------------------------
_USERS: List[User] = [
    User(
        id=1,
        full_name="System Administrator",
        email="admin@test.com",
        password_hash=generate_password_hash("admin123"),
        role="admin",
    ),
    User(
        id=2,
        full_name="Ayesha Khan",
        email="user@test.com",
        password_hash=generate_password_hash("user123"),
        role="user",
    ),
]


def get_user_by_id(user_id: int) -> Optional[User]:
    """Return a user matching the given numeric ID, or None."""
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return None
    return next((u for u in _USERS if u.id == uid), None)


def get_user_by_email(email: str) -> Optional[User]:
    """Return a user matching the given email (case-insensitive), or None."""
    normalized = (email or "").strip().lower()
    return next((u for u in _USERS if u.email.lower() == normalized), None)


def authenticate_user(email: str, password: str) -> Optional[User]:
    """Validate credentials and return the User if valid."""
    user = get_user_by_email(email)
    if user and check_password_hash(user.password_hash, password):
        return user
    return None


def register_user(full_name: str, email: str, password: str) -> User:
    """Create a new in-memory mock user; emails starting with 'admin' get admin role."""
    normalized_email = email.strip().lower()
    role = "admin" if normalized_email.startswith("admin") else "user"
    next_id = max((u.id for u in _USERS), default=0) + 1
    user = User(
        id=next_id,
        full_name=full_name.strip(),
        email=normalized_email,
        password_hash=generate_password_hash(password),
        role=role,
    )
    _USERS.append(user)
    return user


# ---------------------------------------------------------------------------
# Mock Catalog: 5 Medicines x 3 Pharmacies = 15 Inventory Rows
# ---------------------------------------------------------------------------
MEDICINES: List[Dict] = [
    {
        "id": 1,
        "brand_name": "Panadol",
        "generic_name": "Paracetamol",
        "category": "Analgesic & Antipyretic",
        "dosage_form": "Tablet",
        "strength": "500 mg",
        "manufacturer": "GSK Consumer Healthcare",
        "prescription_required": False,
        "description": "Fast-acting pain reliever and fever reducer for headaches, muscle aches, and mild fever.",
        "alternative_ids": [3],
    },
    {
        "id": 2,
        "brand_name": "Augmentin",
        "generic_name": "Amoxicillin / Clavulanate",
        "category": "Antibiotic",
        "dosage_form": "Tablet",
        "strength": "625 mg",
        "manufacturer": "GlaxoSmithKline",
        "prescription_required": True,
        "description": "Broad-spectrum penicillin antibiotic used to treat bacterial respiratory, ear, and urinary infections.",
        "alternative_ids": [],
    },
    {
        "id": 3,
        "brand_name": "Brufen",
        "generic_name": "Ibuprofen",
        "category": "Analgesic & Antipyretic",
        "dosage_form": "Tablet",
        "strength": "400 mg",
        "manufacturer": "Abbott Laboratories",
        "prescription_required": False,
        "description": "Non-steroidal anti-inflammatory drug (NSAID) for inflammation, dental pain, and fever.",
        "alternative_ids": [1],
    },
    {
        "id": 4,
        "brand_name": "Glucophage",
        "generic_name": "Metformin Hydrochloride",
        "category": "Antidiabetic",
        "dosage_form": "Tablet",
        "strength": "500 mg",
        "manufacturer": "Merck Healthcare",
        "prescription_required": True,
        "description": "First-line oral antihyperglycemic medication for managing Type 2 diabetes mellitus.",
        "alternative_ids": [],
    },
    {
        "id": 5,
        "brand_name": "Lipitor",
        "generic_name": "Atorvastatin",
        "category": "Cardiovascular / Statin",
        "dosage_form": "Tablet",
        "strength": "20 mg",
        "manufacturer": "Pfizer",
        "prescription_required": True,
        "description": "HMG-CoA reductase inhibitor used to lower LDL cholesterol and reduce cardiovascular risk.",
        "alternative_ids": [],
    },
]

PHARMACIES: List[Dict] = [
    {
        "id": 1,
        "name": "CityCare Pharmacy",
        "address": "142 Main Boulevard, Gulberg III",
        "city": "Lahore",
        "phone": "+92-42-35761120",
        "opening_hours": "24 Hours",
        "license_no": "PH-LHR-2041",
        "distance_km": 1.2,
    },
    {
        "id": 2,
        "name": "MedPlus Health Mart",
        "address": "Shop 8, Block H Commercial, Model Town",
        "city": "Lahore",
        "phone": "+92-42-35884490",
        "opening_hours": "08:00 AM - 11:30 PM",
        "license_no": "PH-LHR-1879",
        "distance_km": 2.8,
    },
    {
        "id": 3,
        "name": "GreenCross Chemist",
        "address": "Plot 22, Cavalry Ground Extension",
        "city": "Lahore",
        "phone": "+92-42-36672215",
        "opening_hours": "09:00 AM - 11:00 PM",
        "license_no": "PH-LHR-3104",
        "distance_km": 4.1,
    },
]


def _build_initial_inventory() -> List[Dict]:
    """Generate 15 inventory rows (5 medicines x 3 pharmacies) with realistic stock and expiry dates."""
    today = date.today()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    # (id, medicine_id, pharmacy_id, batch_no, quantity, price_pkr, days_to_expiry, hours_ago)
    raw_rows = [
        # Panadol (id=1) — all 3 stock states represented right on /medicine/1
        (1, 1, 1, "PAN-2601", 48, 45.00, 320, 1),
        (2, 1, 2, "PAN-2589", 6, 48.00, 35, 3),
        (3, 1, 3, "PAN-2540", 0, 44.00, 180, 12),
        # Augmentin (id=2)
        (4, 2, 1, "AUG-7712", 22, 420.00, 210, 2),
        (5, 2, 2, "AUG-7690", 14, 415.00, 62, 5),
        (6, 2, 3, "AUG-7611", 4, 430.00, -10, 18),
        # Brufen (id=3)
        (7, 3, 1, "BRU-4402", 8, 65.00, 400, 4),
        (8, 3, 2, "BRU-4380", 35, 60.00, 275, 2),
        (9, 3, 3, "BRU-4315", 19, 62.00, 19, 6),
        # Glucophage (id=4)
        (10, 4, 1, "GLU-9021", 0, 180.00, 150, 9),
        (11, 4, 2, "GLU-9055", 30, 175.00, 290, 1),
        (12, 4, 3, "GLU-8990", 5, 185.00, 45, 7),
        # Lipitor (id=5)
        (13, 5, 1, "LIP-3310", 16, 890.00, 365, 3),
        (14, 5, 2, "LIP-3288", 0, 880.00, -3, 24),
        (15, 5, 3, "LIP-3345", 25, 910.00, 240, 2),
    ]

    rows: List[Dict] = []
    for row_id, med_id, pharm_id, batch, qty, price, exp_days, hours_ago in raw_rows:
        updated_dt = datetime.now() - timedelta(hours=hours_ago)
        rows.append(
            {
                "id": row_id,
                "medicine_id": med_id,
                "pharmacy_id": pharm_id,
                "batch_no": batch,
                "quantity": qty,
                "price": price,
                "expiry_date": today + timedelta(days=exp_days),
                "last_updated": updated_dt.strftime("%Y-%m-%d %H:%M") if hours_ago else now_str,
            }
        )
    return rows


INVENTORY: List[Dict] = _build_initial_inventory()


# ---------------------------------------------------------------------------
# Status Helpers
# ---------------------------------------------------------------------------
def get_stock_status(quantity: int) -> str:
    """Classify inventory quantity into Available, Low Stock, or Out of Stock."""
    if quantity <= 0:
        return "Out of Stock"
    if quantity <= LOW_STOCK_THRESHOLD:
        return "Low Stock"
    return "Available"


def get_stock_badge_class(status: str) -> str:
    """Map stock status text to CSS badge modifier class."""
    return {
        "Available": "badge-available",
        "Low Stock": "badge-low",
        "Out of Stock": "badge-out",
    }.get(status, "badge-neutral")


def get_expiry_status(expiry_date: date) -> str:
    """Classify batch expiry date relative to today."""
    today = date.today()
    if expiry_date < today:
        return "Expired"
    if expiry_date <= today + timedelta(days=EXPIRY_SOON_DAYS):
        return "Expiring Soon"
    return "Valid"


def get_expiry_badge_class(status: str) -> str:
    """Map expiry status text to CSS badge modifier class."""
    return {
        "Valid": "badge-available",
        "Expiring Soon": "badge-low",
        "Expired": "badge-out",
    }.get(status, "badge-neutral")


# ---------------------------------------------------------------------------
# Query & Aggregation Helpers
# ---------------------------------------------------------------------------
def _medicine_map() -> Dict[int, Dict]:
    return {m["id"]: m for m in MEDICINES}


def _pharmacy_map() -> Dict[int, Dict]:
    return {p["id"]: p for p in PHARMACIES}


def _enrich_inventory_row(row: Dict, med_map: Dict[int, Dict], pharm_map: Dict[int, Dict]) -> Dict:
    med = med_map[row["medicine_id"]]
    pharm = pharm_map[row["pharmacy_id"]]
    s_status = get_stock_status(row["quantity"])
    e_status = get_expiry_status(row["expiry_date"])
    days_remaining = (row["expiry_date"] - date.today()).days

    return {
        **row,
        "medicine": med,
        "pharmacy": pharm,
        "stock_status": s_status,
        "stock_badge": get_stock_badge_class(s_status),
        "expiry_status": e_status,
        "expiry_badge": get_expiry_badge_class(e_status),
        "days_remaining": days_remaining,
    }


def _summarize_medicine(med: Dict) -> Dict:
    rows = [r for r in INVENTORY if r["medicine_id"] == med["id"]]
    in_stock_rows = [r for r in rows if r["quantity"] > 0]
    min_price = min((r["price"] for r in rows), default=0.0)
    max_price = max((r["price"] for r in rows), default=0.0)

    if any(r["quantity"] > LOW_STOCK_THRESHOLD for r in rows):
        overall_status = "Available"
    elif any(r["quantity"] > 0 for r in rows):
        overall_status = "Low Stock"
    else:
        overall_status = "Out of Stock"

    return {
        **med,
        "available_pharmacies": len(in_stock_rows),
        "total_pharmacies": len(rows),
        "min_price": min_price,
        "max_price": max_price,
        "overall_status": overall_status,
        "stock_badge": get_stock_badge_class(overall_status),
    }


def search_medicines(query: str) -> List[Dict]:
    """Search medicines by brand name, generic name, or category (case-insensitive)."""
    term = (query or "").strip().lower()
    if not term:
        return []

    matches = [
        med
        for med in MEDICINES
        if term in med["brand_name"].lower()
        or term in med["generic_name"].lower()
        or term in med["category"].lower()
    ]
    return [_summarize_medicine(m) for m in matches]


def get_all_medicines_summary() -> List[Dict]:
    """Return all medicines with stock & price summaries."""
    return [_summarize_medicine(m) for m in MEDICINES]


def get_medicine_by_id(medicine_id: int) -> Optional[Dict]:
    """Return summarized medicine dict by ID, or None if not found."""
    med = _medicine_map().get(medicine_id)
    return _summarize_medicine(med) if med else None


def get_medicine_comparison(medicine_id: int) -> List[Dict]:
    """Return all pharmacy offers for a medicine, sorted by stock availability then price."""
    med_map = _medicine_map()
    pharm_map = _pharmacy_map()
    enriched = [
        _enrich_inventory_row(r, med_map, pharm_map)
        for r in INVENTORY
        if r["medicine_id"] == medicine_id
    ]
    # Show in-stock pharmacies first, then lowest price
    return sorted(enriched, key=lambda r: (r["quantity"] <= 0, r["price"]))


def get_alternatives(medicine_id: int) -> List[Dict]:
    """Return therapeutic alternatives for the given medicine."""
    med = _medicine_map().get(medicine_id)
    if not med:
        return []
    alt_ids = set(med.get("alternative_ids", []))
    alts = [
        _summarize_medicine(m)
        for m in MEDICINES
        if m["id"] != medicine_id
        and (m["id"] in alt_ids or m["category"] == med["category"])
    ]
    return alts


def get_all_pharmacies_summary() -> List[Dict]:
    """Return all pharmacies enriched with inventory counts."""
    summaries = []
    for pharm in PHARMACIES:
        rows = [r for r in INVENTORY if r["pharmacy_id"] == pharm["id"]]
        in_stock = sum(1 for r in rows if r["quantity"] > 0)
        low_or_out = sum(1 for r in rows if r["quantity"] <= LOW_STOCK_THRESHOLD)
        summaries.append(
            {
                **pharm,
                "total_items": len(rows),
                "in_stock_items": in_stock,
                "alert_items": low_or_out,
            }
        )
    return summaries


def get_all_inventory_rows(
    status_filter: Optional[str] = None,
    pharmacy_id: Optional[int] = None,
) -> List[Dict]:
    """Return all 15 inventory rows enriched with medicine/pharmacy details."""
    med_map = _medicine_map()
    pharm_map = _pharmacy_map()
    rows = [_enrich_inventory_row(r, med_map, pharm_map) for r in INVENTORY]

    if status_filter and status_filter != "all":
        rows = [r for r in rows if r["stock_status"] == status_filter]
    if pharmacy_id:
        rows = [r for r in rows if r["pharmacy_id"] == pharmacy_id]
    return rows


def get_expiry_rows(status_filter: Optional[str] = None) -> List[Dict]:
    """Return inventory rows ordered by earliest expiry date first."""
    rows = get_all_inventory_rows()
    if status_filter and status_filter != "all":
        rows = [r for r in rows if r["expiry_status"] == status_filter]
    return sorted(rows, key=lambda r: r["expiry_date"])


def get_dashboard_stats() -> Dict[str, int]:
    """Return the 5 key KPI metrics for the home and admin dashboards (FR-14)."""
    rows = get_all_inventory_rows()
    available_count = sum(1 for r in rows if r["stock_status"] == "Available")
    low_or_out_count = sum(1 for r in rows if r["stock_status"] in ("Low Stock", "Out of Stock"))
    expiring_count = sum(1 for r in rows if r["expiry_status"] in ("Expiring Soon", "Expired"))

    return {
        "total_medicines": len(MEDICINES),
        "total_pharmacies": len(PHARMACIES),
        "total_inventory": len(rows),
        "available_items": available_count,
        "low_or_out_stock": low_or_out_count,
        "expiring_soon": expiring_count,
    }


def add_mock_medicine(
    brand_name: str,
    generic_name: str,
    category: str,
    dosage_form: str,
    strength: str,
    manufacturer: str,
    prescription_required: bool,
) -> Dict:
    """Append a medicine in memory for Phase 1 mock admin demo."""
    next_id = max((m["id"] for m in MEDICINES), default=0) + 1
    med = {
        "id": next_id,
        "brand_name": brand_name.strip(),
        "generic_name": generic_name.strip(),
        "category": category.strip(),
        "dosage_form": dosage_form.strip(),
        "strength": strength.strip(),
        "manufacturer": manufacturer.strip(),
        "prescription_required": prescription_required,
        "description": f"{brand_name.strip()} ({generic_name.strip()}) {strength.strip()} {dosage_form.strip()}.",
        "alternative_ids": [],
    }
    MEDICINES.append(med)
    return med


def update_mock_inventory(inventory_id: int, quantity: int, price: float) -> Optional[Dict]:
    """Update stock quantity and price for an in-memory inventory row."""
    row = next((r for r in INVENTORY if r["id"] == inventory_id), None)
    if not row:
        return None
    row["quantity"] = max(0, int(quantity))
    row["price"] = max(0.0, float(price))
    row["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    return row
