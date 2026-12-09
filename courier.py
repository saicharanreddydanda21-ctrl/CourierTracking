"""Core logic of the Courier Tracking System (SQLite storage)."""
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime

STATUSES = ["Booked", "In Transit", "Delivered"]
DB = "courier.db"


def _run(sql, args=(), db=None):
    with closing(sqlite3.connect(db or DB)) as con, con:
        con.row_factory = sqlite3.Row
        con.execute("""CREATE TABLE IF NOT EXISTS parcels(
            id TEXT PRIMARY KEY, sender TEXT, receiver TEXT, destination TEXT,
            weight REAL, charge REAL, status TEXT,
            booked_at TEXT, transit_at TEXT, delivered_at TEXT)""")
        cur = con.execute(sql, args)
        return [dict(r) for r in cur.fetchall()]


def _now():
    return datetime.now().isoformat(timespec="seconds")


def suggested_charge(weight):
    """Base Rs 50 plus Rs 40 per kg."""
    return round(50 + 40 * weight, 2)


def book(sender, receiver, destination, weight, charge):
    sender, receiver, destination = (s.strip() for s in (sender, receiver, destination))
    if not (sender and receiver and destination):
        raise ValueError("Sender, receiver and destination are required.")
    if weight <= 0 or charge <= 0:
        raise ValueError("Weight and charge must be more than zero.")
    pid = "CTS-" + uuid.uuid4().hex[:8].upper()
    _run("INSERT INTO parcels VALUES(?,?,?,?,?,?,?,?,NULL,NULL)",
         (pid, sender, receiver, destination, weight, charge, STATUSES[0], _now()))
    return pid


def track(pid):
    rows = _run("SELECT * FROM parcels WHERE id=?", (pid.strip().upper(),))
    return rows[0] if rows else None


def all_parcels():
    return _run("SELECT * FROM parcels ORDER BY booked_at DESC, rowid DESC")


def not_delivered():
    return [p for p in all_parcels() if p["status"] != "Delivered"]


def next_status(status):
    i = STATUSES.index(status)
    return STATUSES[i + 1] if i + 1 < len(STATUSES) else None


def advance(pid):
    """Move a parcel one step: Booked -> In Transit -> Delivered."""
    p = track(pid)
    if not p:
        raise ValueError("Parcel not found.")
    new = next_status(p["status"])
    if not new:
        raise ValueError("Parcel is already delivered.")
    column = "transit_at" if new == "In Transit" else "delivered_at"
    _run(f"UPDATE parcels SET status=?, {column}=? WHERE id=? AND status=?",
         (new, _now(), p["id"], p["status"]))
    return new


def duration(p, now=None):
    """Delivery time, or time elapsed so far for undelivered parcels."""
    end = datetime.fromisoformat(p["delivered_at"]) if p["delivered_at"] else (now or datetime.now())
    secs = max(0, int((end - datetime.fromisoformat(p["booked_at"])).total_seconds()))
    d, r = divmod(secs, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    if d:
        return f"{d}d {h}h {m}m"
    if h:
        return f"{h}h {m}m"
    return f"{m}m {s}s"


def fmt(ts):
    return datetime.fromisoformat(ts).strftime("%d %b %Y, %I:%M %p") if ts else "Pending"
