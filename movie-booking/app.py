import os
import sqlite3
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
DB_PATH = os.environ.get("DB_PATH", "/data/bookings.db")

ROWS = ["A", "B", "C", "D"]
COLS = [1, 2, 3, 4, 5, 6]
TICKET_PRICE = 250  # INR


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS shows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_title TEXT NOT NULL,
                showtime TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                show_id INTEGER NOT NULL,
                seat_code TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                booked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(show_id, seat_code),
                FOREIGN KEY(show_id) REFERENCES shows(id)
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) AS c FROM shows").fetchone()["c"]
        if count == 0:
            conn.executemany(
                "INSERT INTO shows (movie_title, showtime) VALUES (?, ?)",
                [
                    ("Interstellar (IMAX)", "18:30"),
                    ("Dune: Part Two", "21:15"),
                ],
            )
        conn.commit()


@app.route("/")
def index():
    return render_template("index.html", ticket_price=TICKET_PRICE)


@app.route("/api/shows")
def list_shows():
    with get_conn() as conn:
        shows = conn.execute("SELECT * FROM shows").fetchall()
    return jsonify([dict(row) for row in shows])


@app.route("/api/shows/<int:show_id>/seats")
def show_seats(show_id):
    all_seats = [f"{r}{c}" for r in ROWS for c in COLS]
    with get_conn() as conn:
        booked = conn.execute(
            "SELECT seat_code, customer_name FROM bookings WHERE show_id = ?",
            (show_id,),
        ).fetchall()
    booked_map = {row["seat_code"]: row["customer_name"] for row in booked}
    seats = [
        {
            "seat_code": code,
            "booked": code in booked_map,
            "customer_name": booked_map.get(code),
        }
        for code in all_seats
    ]
    return jsonify({"seats": seats, "ticket_price": TICKET_PRICE})


@app.route("/api/book", methods=["POST"])
def book_seats():
    data = request.get_json(silent=True) or {}
    show_id = data.get("show_id")
    seats = data.get("seats", [])
    customer_name = (data.get("customer_name") or "").strip()

    if not show_id or not customer_name or not isinstance(seats, list) or len(seats) == 0:
        return jsonify({"error": "Provide show_id, customer_name, and at least one seat."}), 400

    valid_seats = {f"{r}{c}" for r in ROWS for c in COLS}
    if not all(s in valid_seats for s in seats):
        return jsonify({"error": "Invalid seat selection."}), 400

    try:
        with get_conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                f"SELECT seat_code FROM bookings WHERE show_id = ? AND seat_code IN ({','.join('?' for _ in seats)})",
                [show_id, *seats],
            ).fetchall()
            if existing:
                conn.rollback()
                taken = [r["seat_code"] for r in existing]
                return jsonify({"error": f"Seats already booked: {', '.join(taken)}"}), 409

            for seat in seats:
                conn.execute(
                    "INSERT INTO bookings (show_id, seat_code, customer_name) VALUES (?, ?, ?)",
                    (show_id, seat, customer_name),
                )
            conn.commit()
    except sqlite3.Error as exc:
        return jsonify({"error": f"Database error: {exc}"}), 500

    return jsonify(
        {
            "message": "Booking confirmed",
            "seats": seats,
            "total_amount": len(seats) * TICKET_PRICE,
        }
    ), 201


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
