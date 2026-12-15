import os
os.environ["DATABASE_PATH"] = "test_flow_arena.db"
import pytest
import app as arena

@pytest.fixture
def client():
    arena.init_db()
    with arena.app.test_client() as client:
        yield client

def test_customer_complete_booking_journey(client):
    registered = client.post("/api/auth/register", json={
        "name":"Journey User", "email":"journey@example.com", "password":"journey123"
    })
    assert registered.status_code == 201
    assert client.get("/api/auth/me").status_code == 200
    before = client.get("/api/courts/4/slots?date=2026-12-20").get_json()
    assert before["slots"][4]["available"] is True
    booked = client.post("/api/bookings", json={
        "court_id":4,"date":"2026-12-20","start_hour":10,"hours":2
    })
    assert booked.status_code == 201
    booking_id = booked.get_json()["id"]
    after = client.get("/api/courts/4/slots?date=2026-12-20").get_json()
    assert after["slots"][4]["available"] is False
    assert client.get("/api/bookings/mine").get_json()["count"] == 1
    assert client.post(f"/api/bookings/{booking_id}/cancel").status_code == 200
    free_again = client.get("/api/courts/4/slots?date=2026-12-20").get_json()
    assert free_again["slots"][4]["available"] is True
    client.post("/api/auth/logout")
    assert client.get("/api/bookings/mine").status_code == 401

def test_customer_cannot_cancel_someone_elses_booking(client):
    client.post("/api/auth/register", json={
        "name":"Other User", "email":"other@example.com", "password":"otheruser123"
    })
    assert client.post("/api/bookings/1/cancel").status_code == 403
