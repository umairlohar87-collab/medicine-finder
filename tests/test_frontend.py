"""Automated verification tests covering Step 7 URL matrix and role guards."""

import pytest

from app import create_app
from app.config import TestingConfig


@pytest.fixture
def client():
    """Create a Flask test client with CSRF disabled for form tests."""
    app = create_app(TestingConfig)
    with app.test_client() as test_client:
        yield test_client


def login(client, email: str, password: str):
    """Helper to submit the login form."""
    return client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=False,
    )


def test_home_page(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Medicine Finder" in body
    assert "Tracked Medicines" in body
    assert "Partner Pharmacies" in body


def test_search_panadol_single_result(client):
    resp = client.get("/search?q=panadol")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "(1 found)" in body
    assert "Panadol" in body
    assert "Augmentin" not in body


def test_search_generic_para_matches_panadol(client):
    resp = client.get("/search?q=para")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Panadol" in body
    assert "Paracetamol" in body


def test_search_empty_query_notice(client):
    resp = client.get("/search?q=")
    assert resp.status_code == 200
    assert "Please enter a medicine name" in resp.get_data(as_text=True)


def test_search_no_match_notice(client):
    resp = client.get("/search?q=xyz")
    assert resp.status_code == 200
    assert "No matching medicine found" in resp.get_data(as_text=True)


def test_medicine_detail_comparison_and_alternatives(client):
    resp = client.get("/medicine/1")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Panadol" in body
    assert "CityCare Pharmacy" in body
    assert "MedPlus Health Mart" in body
    assert "GreenCross Chemist" in body
    assert "Available" in body
    assert "Low Stock" in body
    assert "Out of Stock" in body
    assert "Brufen" in body
    assert "Medical Safety Notice" in body


def test_auth_pages_and_admin_login_redirect(client):
    assert client.get("/auth/register").status_code == 200
    assert client.get("/auth/login").status_code == 200

    resp = login(client, "admin@test.com", "admin123")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/admin/dashboard")


def test_admin_pages_require_admin_role(client):
    # Unauthenticated redirects to login
    anon_resp = client.get("/admin/dashboard", follow_redirects=False)
    assert anon_resp.status_code == 302
    assert "/auth/login" in anon_resp.headers["Location"]

    # Standard user cannot access admin dashboard
    login(client, "user@test.com", "user123")
    user_resp = client.get("/admin/dashboard", follow_redirects=False)
    assert user_resp.status_code == 302
    assert user_resp.headers["Location"].endswith("/")


def test_all_admin_pages_render_when_logged_in_as_admin(client):
    login(client, "admin@test.com", "admin123")

    for path in (
        "/admin/dashboard",
        "/admin/medicines",
        "/admin/pharmacies",
        "/admin/inventory",
        "/admin/expiry",
    ):
        resp = client.get(path)
        assert resp.status_code == 200, f"Expected 200 for {path}"

    inv_body = client.get("/admin/inventory").get_data(as_text=True)
    assert "15 rows shown" in inv_body
    assert "Available" in inv_body
    assert "Low Stock" in inv_body
    assert "Out of Stock" in inv_body


def test_register_new_user_and_404_page(client):
    reg_resp = client.post(
        "/auth/register",
        data={
            "full_name": "Test Pharmacist",
            "email": "pharmacist@test.com",
            "password": "password123",
            "confirm_password": "password123",
        },
        follow_redirects=False,
    )
    assert reg_resp.status_code == 302
    assert reg_resp.headers["Location"].endswith("/auth/login")

    not_found = client.get("/nonsense")
    assert not_found.status_code == 404
    assert "Page Not Found" in not_found.get_data(as_text=True)

    missing_med = client.get("/medicine/999")
    assert missing_med.status_code == 404
