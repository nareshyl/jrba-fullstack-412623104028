import os
import re
import sqlite3
from datetime import date
from functools import wraps
from pathlib import Path

from flask import Flask, jsonify, request, session, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash

import pricing

BASE_DIR = Path(__file__).resolve().parent
APP_ENV = os.environ.get("APP_ENV", "development")
DATABASE_PATH = os.environ.get("DATABASE_PATH", str(BASE_DIR / "arena.db"))
DEFAULT_SECRET = "dev-only-secret"
SECRET_KEY = os.environ.get("SECRET_KEY", DEFAULT_SECRET)

app = Flask(__name__, static_folder="static")
app.config.update(
    SECRET_KEY=SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(APP_ENV == "production"),
)

SEED_PASSWORDS = {
    "nandhini@aadukalam.in": "Staff@2026",
    "arun@example.com": "Arun@2026",
    "divya@example.com": "Divya@2026",
    "farhan@example.com": "Farhan@2026",
}


def get_db():
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    db = get_db()
    try:
        db.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
        db.executescript((BASE_DIR / "seed.sql").read_text(encoding="utf-8"))
        for email, password in SEED_PASSWORDS.items():
            db.execute(
                "UPDATE users SET password_hash = ? WHERE email = ?",
                (generate_password_hash(password), email),
            )
        db.commit()
    finally:
        db.close()


def valid_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def json_error(message, status, details=None):
    payload = {"error": message}
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return json_error("Login required", 401)
        return fn(*args, **kwargs)
    return wrapped


def staff_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return json_error("Login required", 401)
        db = get_db()
        try:
            user = db.execute("SELECT role FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        finally:
            db.close()
        if not user or user["role"] != "staff":
            return json_error("Staff only", 403)
        return fn(*args, **kwargs)
    return wrapped


def current_user():
    db = get_db()
    try:
        return db.execute(
            "SELECT id, name, email, role FROM users WHERE id = ?", (session.get("user_id"),)
        ).fetchone()
    finally:
        db.close()


def require_json():
    if not request.is_json:
        return None, json_error("Request body must be JSON", 400)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, json_error("Request body must be JSON", 400)
    return data, None


def validate_booking_fields(data):
    errors = {}
    court_id = data.get("court_id")
    play_date = data.get("date")
    start_hour = data.get("start_hour")
    hours = data.get("hours")
    if not isinstance(court_id, int) or isinstance(court_id, bool):
        errors["court_id"] = "Must be a JSON number"
    if not valid_date(play_date):
        errors["date"] = "Must be a real date in YYYY-MM-DD format"
    if not isinstance(start_hour, int) or isinstance(start_hour, bool):
        errors["start_hour"] = "Must be a JSON number"
    if not isinstance(hours, int) or isinstance(hours, bool):
        errors["hours"] = "Must be a JSON number"
    elif hours < 1 or hours > 3:
        errors["hours"] = "Must be between 1 and 3"
    if isinstance(start_hour, int) and not isinstance(start_hour, bool):
        if start_hour < 6 or start_hour > 21:
            errors["start_hour"] = "Must be between 6 and 21"
    if not errors:
        slot_error = pricing.check_slot(start_hour, hours)
        if slot_error:
            errors["slot"] = slot_error
    return errors


def has_booking_conflict(db, court_id, play_date, start_hour, hours, exclude_id=None):
    sql = """SELECT id FROM bookings
             WHERE court_id = ? AND play_date = ? AND status = 'booked'
               AND start_hour < ? AND start_hour + hours > ?"""
    params = [court_id, play_date, start_hour + hours, start_hour]
    if exclude_id is not None:
        sql += " AND id != ?"
        params.append(exclude_id)
    return db.execute(sql, params).fetchone() is not None


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "env": APP_ENV})


@app.get("/api/courts")
def list_courts():
    sport = request.args.get("sport")
    db = get_db()
    try:
        if sport:
            rows = db.execute(
                "SELECT id, name, sport, price_per_hour FROM courts "
                "WHERE is_active = 1 AND lower(sport) = lower(?) ORDER BY id", (sport,)
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT id, name, sport, price_per_hour FROM courts WHERE is_active = 1 ORDER BY id"
            ).fetchall()
        courts = [dict(row) for row in rows]
        return jsonify({"count": len(courts), "courts": courts})
    finally:
        db.close()


@app.get("/api/courts/<int:court_id>")
def get_court(court_id):
    db = get_db()
    try:
        row = db.execute(
            "SELECT id, name, sport, price_per_hour FROM courts WHERE id = ? AND is_active = 1",
            (court_id,),
        ).fetchone()
        if not row:
            return json_error("Court not found", 404)
        return jsonify(dict(row))
    finally:
        db.close()


@app.get("/api/courts/<int:court_id>/slots")
def court_slots(court_id):
    play_date = request.args.get("date")
    if not valid_date(play_date):
        return json_error("Validation failed", 400, {"date": "A real date in YYYY-MM-DD is required"})
    db = get_db()
    try:
        court = db.execute(
            "SELECT id FROM courts WHERE id = ? AND is_active = 1", (court_id,)
        ).fetchone()
        if not court:
            return json_error("Court not found", 404)
        bookings = db.execute(
            """SELECT start_hour, hours FROM bookings
               WHERE court_id = ? AND play_date = ? AND status = 'booked'""",
            (court_id, play_date),
        ).fetchall()
        occupied = set()
        for booking in bookings:
            occupied.update(range(booking["start_hour"], booking["start_hour"] + booking["hours"]))
        slots = [{"hour": hour, "available": hour not in occupied} for hour in range(6, 22)]
        return jsonify({"court_id": court_id, "date": play_date, "slots": slots})
    finally:
        db.close()


@app.post("/api/auth/register")
def register():
    data, error = require_json()
    if error:
        return error
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    errors = {}
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 60:
        errors["name"] = "Name must be 2 to 60 characters"
    if not isinstance(email, str) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
        errors["email"] = "Enter a valid email address"
    if not isinstance(password, str) or len(password) < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        errors["password"] = "Password must be at least 8 characters with a letter and a digit"
    if errors:
        return json_error("Validation failed", 400, errors)
    email = email.strip().lower()
    db = get_db()
    try:
        try:
            cursor = db.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'customer')",
                (name.strip(), email, generate_password_hash(password)),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return json_error("Email already registered", 409)
        session.clear()
        session["user_id"] = cursor.lastrowid
        return jsonify({"user": {"id": cursor.lastrowid, "name": name.strip(), "email": email, "role": "customer"}}), 201
    finally:
        db.close()


@app.post("/api/auth/login")
def login():
    data, error = require_json()
    if error:
        return error
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return json_error("Invalid email or password", 401)
    db = get_db()
    try:
        user = db.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            return json_error("Invalid email or password", 401)
        session.clear()
        session["user_id"] = user["id"]
        return jsonify({"user": {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]}})
    finally:
        db.close()


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"status": "logged out"})


@app.get("/api/auth/me")
@login_required
def me():
    user = current_user()
    if not user:
        session.clear()
        return json_error("Login required", 401)
    return jsonify({"user": dict(user)})


@app.get("/api/quote")
def get_quote():
    try:
        court_id = int(request.args.get("court_id", ""))
        start_hour = int(request.args.get("start_hour", ""))
        hours = int(request.args.get("hours", ""))
    except (TypeError, ValueError):
        return json_error("Validation failed", 400, {"court_id": "court_id, start_hour and hours must be integers"})
    play_date = request.args.get("date")
    errors = {}
    if not valid_date(play_date):
        errors["date"] = "A real date in YYYY-MM-DD format is required"
    slot_error = pricing.check_slot(start_hour, hours)
    if slot_error:
        errors["slot"] = slot_error
    if errors:
        return json_error("Validation failed", 400, errors)
    db = get_db()
    try:
        court = db.execute(
            "SELECT id, price_per_hour FROM courts WHERE id = ? AND is_active = 1", (court_id,)
        ).fetchone()
        if not court:
            return json_error("Court not found", 404)
        result = pricing.quote(court["price_per_hour"], play_date, start_hour, hours)
        return jsonify({
            "court_id": court_id, "date": play_date, "start_hour": start_hour,
            "hours": hours, **result
        })
    finally:
        db.close()


@app.post("/api/bookings")
@login_required
def create_booking():
    data, error = require_json()
    if error:
        return error
    errors = validate_booking_fields(data)
    if errors:
        return json_error("Validation failed", 400, errors)
    court_id, play_date = data["court_id"], data["date"]
    start_hour, hours = data["start_hour"], data["hours"]
    db = get_db()
    try:
        court = db.execute(
            "SELECT id, name, price_per_hour FROM courts WHERE id = ? AND is_active = 1",
            (court_id,),
        ).fetchone()
        if not court:
            return json_error("Court not found", 404)
        if has_booking_conflict(db, court_id, play_date, start_hour, hours):
            return json_error("Slot already booked", 409)
        amount = pricing.quote(court["price_per_hour"], play_date, start_hour, hours)["total"]
        cursor = db.execute(
            """INSERT INTO bookings
               (user_id, court_id, play_date, start_hour, hours, amount, status)
               VALUES (?, ?, ?, ?, ?, ?, 'booked')""",
            (session["user_id"], court_id, play_date, start_hour, hours, amount),
        )
        db.commit()
        row = db.execute(
            """SELECT b.id, b.user_id, b.court_id, c.name AS court_name, b.play_date,
                      b.start_hour, b.hours, b.amount, b.status
               FROM bookings b JOIN courts c ON c.id = b.court_id WHERE b.id = ?""",
            (cursor.lastrowid,),
        ).fetchone()
        return jsonify(dict(row)), 201
    finally:
        db.close()


@app.get("/api/bookings/mine")
@login_required
def my_bookings():
    db = get_db()
    try:
        rows = db.execute(
            """SELECT b.id, b.user_id, b.court_id, c.name AS court_name, b.play_date,
                      b.start_hour, b.hours, b.amount, b.status
               FROM bookings b JOIN courts c ON c.id = b.court_id
               WHERE b.user_id = ? ORDER BY b.play_date, b.start_hour, b.id""",
            (session["user_id"],),
        ).fetchall()
        bookings = [dict(row) for row in rows]
        return jsonify({"count": len(bookings), "bookings": bookings})
    finally:
        db.close()


@app.post("/api/bookings/<int:booking_id>/cancel")
@login_required
def cancel_booking(booking_id):
    db = get_db()
    try:
        booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
        if not booking:
            return json_error("Booking not found", 404)
        user = db.execute("SELECT role FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        if booking["user_id"] != session["user_id"] and (not user or user["role"] != "staff"):
            return json_error("Not your booking", 403)
        if booking["status"] == "cancelled":
            return json_error("Booking already cancelled", 409)
        db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
        db.commit()
        updated = db.execute(
            """SELECT b.id, b.user_id, b.court_id, c.name AS court_name, b.play_date,
                      b.start_hour, b.hours, b.amount, b.status
               FROM bookings b JOIN courts c ON c.id = b.court_id WHERE b.id = ?""",
            (booking_id,),
        ).fetchone()
        return jsonify(dict(updated))
    finally:
        db.close()


@app.get("/api/admin/bookings")
@staff_required
def admin_bookings():
    play_date = request.args.get("date")
    if not valid_date(play_date):
        return json_error("Validation failed", 400, {"date": "A real date in YYYY-MM-DD format is required"})
    db = get_db()
    try:
        rows = db.execute(
            """SELECT b.id, b.user_id, b.court_id, c.name AS court_name,
                      u.name AS customer_name, b.play_date, b.start_hour, b.hours,
                      b.amount, b.status
               FROM bookings b JOIN courts c ON c.id = b.court_id
               JOIN users u ON u.id = b.user_id
               WHERE b.play_date = ?
               ORDER BY b.court_id, b.start_hour""",
            (play_date,),
        ).fetchall()
        bookings = [dict(row) for row in rows]
        return jsonify({"count": len(bookings), "bookings": bookings})
    finally:
        db.close()


@app.errorhandler(404)
def not_found(_error):
    return json_error("Not found", 404)


@app.errorhandler(405)
def method_not_allowed(_error):
    return json_error("Method not allowed", 405)


@app.errorhandler(500)
def internal_error(_error):
    return json_error("Internal server error", 500)


if APP_ENV == "production":
    if not SECRET_KEY or SECRET_KEY == DEFAULT_SECRET:
        raise RuntimeError("SECRET_KEY must be set in production")

if not Path(DATABASE_PATH).exists():
    init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
