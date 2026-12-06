"""Backend unit and API integration tests for database DAL, business rules, and routes."""

from datetime import date, timedelta
from unittest.mock import MagicMock

import app.db as db_module
from app.services import compute_expiry_status, compute_stock_status
import seed as seed_module


def test_seed_invariants():
    catalog = seed_module.build_seed_catalog()
    assert len(seed_module.PHARMACIES_SEED) == 3
    assert len(seed_module.RAW_INVENTORY_ROWS) == 146
    assert len(catalog["inventory"]) == 146
    assert len(catalog["medicines"]) == 140
    assert any(role == "admin" for _, _, _, role in seed_module.USERS_SEED)
    assert len(catalog["alternatives"]) > 0


def test_derived_stock_and_expiry_status():
    assert compute_stock_status(0) == "Out of Stock"
    assert compute_stock_status(1) == "Low Stock"
    assert compute_stock_status(10) == "Low Stock"
    assert compute_stock_status(11) == "Available"

    today = date.today()
    assert compute_expiry_status(today - timedelta(days=1)) == "Expired"
    assert compute_expiry_status(today + timedelta(days=15)) == "Expiring Soon"
    assert compute_expiry_status(today + timedelta(days=30)) == "Expiring Soon"
    assert compute_expiry_status(today + timedelta(days=31)) == "Valid"


def test_db_parameterized_query_and_transaction(monkeypatch):
    fake_cursor = MagicMock()
    fake_cursor.fetchall.return_value = [{"medicine_id": 1, "brand_name": "Blokium"}]
    fake_cursor.fetchone.return_value = {"medicine_id": 1, "brand_name": "Blokium"}
    fake_cursor.execute.return_value = 1
    fake_cursor.lastrowid = 99

    fake_conn = MagicMock()
    fake_conn.open = True
    fake_conn.cursor.return_value.__enter__.return_value = fake_cursor

    monkeypatch.setattr(db_module, "create_connection", lambda database=None: fake_conn)

    rows = db_module.query_all("SELECT * FROM `MEDICINE` WHERE medicine_id = %s", (1,))
    assert rows == [{"medicine_id": 1, "brand_name": "Blokium"}]
    fake_cursor.execute.assert_called_with(
        "SELECT * FROM `MEDICINE` WHERE medicine_id = %s", (1,)
    )

    rowcount, last_id = db_module.execute_query(
        "INSERT INTO `PHARMACY` (pharmacy_name) VALUES (%s)", ("RAO Demo",)
    )
    assert rowcount == 1
    assert last_id == 99
    fake_conn.commit.assert_called_once()


def test_public_registration_defaults_to_customer_and_rejects_duplicate_email(client):
    resp = client.post(
        "/register",
        json={
            "full_name": "Admin Wannabe",
            "email": "admin.wannabe@example.com",
            "password": "securepassword",
        },
    )
    assert resp.status_code == 201
    assert resp.get_json()["user"]["role"] == "customer"

    dup_resp = client.post(
        "/register",
        json={
            "full_name": "Duplicate User",
            "email": "ADMIN.WANNABE@example.com",
            "password": "securepassword",
        },
    )
    assert dup_resp.status_code == 409


def test_session_auth_login_and_logout_json(client):
    bad = client.post("/login", json={"email": "admin@test.com", "password": "wrong"})
    assert bad.status_code == 401

    ok = client.post("/login", json={"email": "admin@test.com", "password": "admin123"})
    assert ok.status_code == 200
    assert ok.get_json()["user"]["role"] == "admin"

    with client.session_transaction() as sess:
        assert sess["user_id"] == 1
        assert sess["role"] == "admin"

    out = client.get("/logout", headers={"Accept": "application/json"})
    assert out.status_code == 200
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_customer_search_and_detail_json(client):
    empty = client.get("/search?q=%20%20", headers={"Accept": "application/json"})
    assert empty.status_code == 400

    found = client.get("/search?q=blokium", headers={"Accept": "application/json"})
    assert found.status_code == 200
    assert found.get_json()["count"] == 1

    # Shared medicine across multiple pharmacies: Crestor 20mg
    shared = client.get("/search?q=Crestor%2020mg", headers={"Accept": "application/json"})
    assert shared.status_code == 200
    shared_id = shared.get_json()["results"][0]["medicine_id"]

    detail = client.get(f"/medicine/{shared_id}", headers={"Accept": "application/json"})
    assert detail.status_code == 200
    payload = detail.get_json()
    assert len(payload["comparison"]) == 2
    assert len(payload["alternatives"]) >= 1
    assert "qualified healthcare professional" in payload["safety_disclaimer"].lower()


def test_admin_crud_and_validation_rules(client):
    assert client.get("/admin/dashboard", headers={"Accept": "application/json"}).status_code == 401

    client.post("/login", json={"email": "user@test.com", "password": "user123"})
    assert client.get("/admin/dashboard", headers={"Accept": "application/json"}).status_code == 403
    client.get("/logout")

    assert client.post("/login", json={"email": "admin@test.com", "password": "admin123"}).status_code == 200

    dash = client.get("/admin/dashboard", headers={"Accept": "application/json"})
    assert dash.status_code == 200
    stats = dash.get_json()["stats"]
    assert stats["total_medicines"] == 140
    assert stats["total_pharmacies"] == 3
    assert stats["total_inventory"] == 146

    med_resp = client.post(
        "/admin/medicines",
        json={
            "brand_name": "TestMed",
            "generic_name": "TestGeneric",
            "category": "Heart",
            "strength": "100 mg",
            "dosage_form": "Tablet",
        },
    )
    assert med_resp.status_code == 201
    new_med_id = med_resp.get_json()["medicine"]["medicine_id"]

    deact = client.post(
        f"/admin/medicines/{new_med_id}/edit",
        json={"action": "deactivate", "brand_name": "TestMed Updated"},
    )
    assert deact.status_code == 200
    assert deact.get_json()["medicine"]["is_active"] is False

    search_deact = client.get("/search?q=TestMed", headers={"Accept": "application/json"})
    assert search_deact.get_json()["count"] == 0

    pharm_resp = client.post(
        "/admin/pharmacies",
        json={
            "pharmacy_name": "Nova Care Pharmacy",
            "address": "101 Liberty Market",
            "area": "Karachi",
            "phone": "+92-21-11122233",
        },
    )
    assert pharm_resp.status_code == 201
    new_pharm_id = pharm_resp.get_json()["pharmacy"]["pharmacy_id"]

    edit_pharm = client.post(
        f"/admin/pharmacies/{new_pharm_id}/edit",
        json={"phone": "+92-21-99988877"},
    )
    assert edit_pharm.status_code == 200
    assert edit_pharm.get_json()["pharmacy"]["phone"] == "+92-21-99988877"

    neg_price = client.post(
        "/admin/inventory/update",
        json={"inventory_id": 1, "price": -10, "quantity": 5, "expiry_date": "2027-05-01"},
    )
    assert neg_price.status_code == 400

    neg_qty = client.post(
        "/admin/inventory/update",
        json={"inventory_id": 1, "price": 50, "quantity": -2, "expiry_date": "2027-05-01"},
    )
    assert neg_qty.status_code == 400

    ok_inv = client.post(
        "/admin/inventory/update",
        json={"inventory_id": 1, "price": 460.0, "quantity": 8, "expiry_date": "2026-12-20"},
    )
    assert ok_inv.status_code == 200
    assert ok_inv.get_json()["inventory"]["stock_status"] == "Low Stock"

    exp_resp = client.get("/admin/expiry-alerts", headers={"Accept": "application/json"})
    assert exp_resp.status_code == 200
    alerts = exp_resp.get_json()["alerts"]
    assert len(alerts) == 1
    assert alerts[0]["expiry_status"] == "Expiring Soon"
