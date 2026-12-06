"""Automated verification tests covering frontend routes and role guards."""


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
    assert "Blokium" in body


def test_search_blokium_single_result(client):
    resp = client.get("/search?q=blokium")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "(1 found)" in body
    assert "Blokium" in body
    assert "Atenolol" in body


def test_search_generic_atenolol_matches_three_brands(client):
    resp = client.get("/search?q=atenolol")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Blokium" in body
    assert "Tenormin" in body
    assert "Cardiobloc" in body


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
    assert "Blokium" in body
    assert "RAO Medicose" in body
    assert "Available" in body
    assert "Tenormin" in body
    assert "Medical Safety Notice" in body


def test_auth_pages_and_admin_login_redirect(client):
    assert client.get("/auth/register").status_code == 200
    assert client.get("/auth/login").status_code == 200

    resp = login(client, "admin@test.com", "admin123")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/admin/dashboard")


def test_admin_pages_require_admin_role(client):
    anon_resp = client.get("/admin/dashboard", follow_redirects=False)
    assert anon_resp.status_code == 302
    assert "/login" in anon_resp.headers["Location"]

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
        "/admin/expiry-alerts",
    ):
        resp = client.get(path)
        assert resp.status_code == 200, f"Expected 200 for {path}"

    inv_body = client.get("/admin/inventory").get_data(as_text=True)
    assert "146 rows shown" in inv_body
    assert "RAO Medicose" in inv_body
    assert "RAO Shahzaib Medical" in inv_body
    assert "RAO MEDICAL AND COSMETIC" in inv_body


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
    assert reg_resp.headers["Location"].endswith("/login")

    not_found = client.get("/nonsense")
    assert not_found.status_code == 404
    assert "Page Not Found" in not_found.get_data(as_text=True)

    missing_med = client.get("/medicine/999")
    assert missing_med.status_code == 404
