import os
os.environ["DATABASE_PATH"] = "test_arena.db"
import pytest
import app as arena
import pricing

@pytest.fixture
def client():
    arena.init_db()
    with arena.app.test_client() as client:
        yield client

def login(client, email="arun@example.com", password="Arun@2026"):
    return client.post("/api/auth/login", json={"email": email, "password": password})

def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"

def test_active_courts_and_sport_filter(client):
    assert client.get("/api/courts").get_json()["count"] == 5
    assert client.get("/api/courts?sport=badminton").get_json()["count"] == 2

def test_inactive_court_is_hidden(client):
    assert client.get("/api/courts/6").status_code == 404

def test_slots_mark_multihour_booking(client):
    slots = client.get("/api/courts/1/slots?date=2026-12-12").get_json()["slots"]
    unavailable = [x["hour"] for x in slots if not x["available"]]
    assert unavailable == [18, 19, 20]

def test_invalid_calendar_date(client):
    assert client.get("/api/courts/1/slots?date=2026-02-30").status_code == 400

def test_register_ignores_role_and_hashes_password(client):
    response = client.post("/api/auth/register", json={
        "name": "Test User", "email": "TEST@example.com", "password": "testing123", "role": "staff"
    })
    assert response.status_code == 201
    assert response.get_json()["user"]["role"] == "customer"
    db = arena.get_db()
    row = db.execute("SELECT password_hash FROM users WHERE email='test@example.com'").fetchone()
    db.close()
    assert row["password_hash"] != "testing123"

def test_duplicate_email_returns_409(client):
    client.post("/api/auth/register", json={"name":"Test User","email":"arun@example.com","password":"testing123"})
    # The seeded account already owns this address.
    assert client.post("/api/auth/register", json={"name":"Test User","email":"arun@example.com","password":"testing123"}).status_code == 409

def test_bad_login_same_generic_error(client):
    a = client.post("/api/auth/login", json={"email":"nobody@example.com","password":"wrongpass1"})
    b = client.post("/api/auth/login", json={"email":"arun@example.com","password":"wrongpass1"})
    assert a.status_code == b.status_code == 401
    assert a.get_json()["error"] == b.get_json()["error"]

def test_me_requires_login(client):
    assert client.get("/api/auth/me").status_code == 401

def test_customer_sees_only_own_bookings(client):
    login(client)
    result = client.get("/api/bookings/mine").get_json()
    assert result["count"] == 3
    assert {b["id"] for b in result["bookings"]} == {1,4,8}

def test_booking_ignores_client_amount_and_conflict(client):
    login(client)
    response = client.post("/api/bookings", json={"court_id":1,"date":"2026-12-12","start_hour":16,"hours":2,"amount":1})
    assert response.status_code == 201
    assert response.get_json()["amount"] == 3068
    conflict = client.post("/api/bookings", json={"court_id":1,"date":"2026-12-12","start_hour":19,"hours":1})
    assert conflict.status_code == 409

def test_customer_cannot_cancel_another_users_booking(client):
    login(client)
    assert client.post("/api/bookings/3/cancel").status_code == 403

def test_staff_can_view_admin_bookings(client):
    login(client, "nandhini@aadukalam.in", "Staff@2026")
    result = client.get("/api/admin/bookings?date=2026-12-12")
    assert result.status_code == 200
    assert result.get_json()["count"] == 4

def test_quote_endpoint_contract(client):
    response = client.get("/api/quote?court_id=1&date=2026-12-12&start_hour=18&hours=2")
    assert response.status_code == 200
    assert response.get_json()["total"] == 3776

def test_json_404_and_405(client):
    assert client.get("/api/nope").get_json() == {"error":"Not found"}
    assert client.delete("/api/courts").get_json() == {"error":"Method not allowed"}

def test_pricing_peak_hour_starts_at_six(client):
    assert pricing.hourly_rate(1200, "2026-12-14", 18) == 1500

def test_pricing_nine_pm_one_hour_is_valid(client):
    assert pricing.check_slot(21, 1) is None
    assert pricing.quote(400, "2026-12-15", 21, 1)["total"] == 590

def test_pricing_gst_rounds_half_up(client):
    quote = pricing.quote(300, "2026-12-14", 19, 1)
    assert quote == {"lines":[{"hour":19,"rate":375}],"subtotal":375,"gst":68,"total":443}
