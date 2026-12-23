"""SQLite storage: orders, products, staff inbox and chat analytics.

Every call opens its own short connection, so it is safe with many web threads.
"""
import csv
import io
import json
import os
import re
import sqlite3
import time
from contextlib import contextmanager

DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "helpdesk.db")

STATUSES = ["Pending payment", "Paid", "Processing", "Out for delivery", "Delivered", "Cancelled"]
STATUS_SW = {"Pending payment": "Inasubiri malipo", "Paid": "Imelipwa", "Processing": "Inaandaliwa",
             "Out for delivery": "Iko njiani kuletwa", "Delivered": "Imewasilishwa", "Cancelled": "Imeghairiwa"}
REVENUE = ("Paid", "Processing", "Out for delivery", "Delivered")

# SAMPLE data so the shop is not empty on day one. Edit prices/stock in the admin page.
SAMPLE_PRODUCTS = [
    ("Maize flour", 150, "2 kg", "Pantry", 40), ("Rice", 220, "1 kg", "Pantry", 40),
    ("Cooking oil", 380, "1 L", "Pantry", 30), ("Sugar", 160, "1 kg", "Pantry", 50),
    ("Tea leaves", 120, "250 g", "Pantry", 35), ("Fresh milk", 65, "500 ml", "Dairy", 60),
    ("Eggs", 450, "tray of 30", "Dairy", 20), ("Bread", 70, "400 g", "Bakery", 25),
    ("Tomatoes", 100, "1 kg", "Fresh produce", 30), ("Onions", 110, "1 kg", "Fresh produce", 30),
    ("Bar soap", 90, "1 bar", "Household", 50), ("Toilet paper", 200, "4 rolls", "Household", 40),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders(
    id INTEGER PRIMARY KEY AUTOINCREMENT, order_no TEXT UNIQUE, name TEXT, phone TEXT,
    phone_last4 TEXT, address TEXT, items TEXT, total INTEGER, status TEXT, note TEXT,
    created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS handoffs(
    id INTEGER PRIMARY KEY AUTOINCREMENT, created REAL, name TEXT, contact TEXT, message TEXT,
    channel TEXT DEFAULT 'web', done INTEGER DEFAULT 0, staff_note TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS products(
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, price INTEGER, unit TEXT, category TEXT,
    stock INTEGER, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS chatlog(
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, topic TEXT, lang TEXT, channel TEXT);
CREATE TABLE IF NOT EXISTS unanswered(
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, text TEXT, channel TEXT);
CREATE TABLE IF NOT EXISTS feedback(
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, topic TEXT, helpful INTEGER, lang TEXT);
"""


@contextmanager
def db():
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def init():
    """Create tables. Returns True if sample products were added."""
    with db() as c:
        c.executescript(SCHEMA)
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
    with db() as c:
        if not c.execute("SELECT 1 FROM products LIMIT 1").fetchone():
            c.executemany("INSERT INTO products(name,price,unit,category,stock,active) VALUES(?,?,?,?,?,1)",
                          SAMPLE_PRODUCTS)
            return True
    return False


# ---------------------------------------------------------------- phones
def norm_phone(p):
    d = re.sub(r"\D", "", str(p or ""))
    if d.startswith("254") and len(d) == 12:
        d = "0" + d[3:]
    elif len(d) == 9 and d[0] in "17":
        d = "0" + d
    return d if 9 <= len(d) <= 13 else ""


def intl(p):
    d = norm_phone(p)
    return "254" + d[1:] if len(d) == 10 and d.startswith("0") else d


# ---------------------------------------------------------------- orders
def _clean_no(s):
    return re.sub(r"[^A-Z0-9]", "", str(s or "").upper())[:20]


def _order(row):
    d = dict(row)
    try:
        d["items"] = json.loads(d.get("items") or "[]")
    except ValueError:
        d["items"] = []
    return d


def _free_order_no(c, row_id):
    n = 1000 + row_id
    while c.execute("SELECT 1 FROM orders WHERE order_no=?", (f"SB{n}",)).fetchone():
        n += 1
    return f"SB{n}"


def checkout(name, phone, address, items, delivery_fee=0):
    """Create an order from the cart. Prices come from the database, never the browser."""
    name, address = str(name or "").strip()[:80], str(address or "").strip()[:200]
    ph = norm_phone(phone)
    if not name:
        raise ValueError("Please enter your name.")
    if not ph:
        raise ValueError("Please enter a valid phone number.")
    if not address:
        raise ValueError("Please enter a delivery address.")
    merged = {}
    for it in items:
        try:
            pid, qty = int(it["id"]), int(it["qty"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("Invalid cart.")
        if not 1 <= qty <= 50:
            raise ValueError("Invalid quantity.")
        merged[pid] = merged.get(pid, 0) + qty
    if not merged:
        raise ValueError("Your cart is empty.")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        lines, subtotal = [], 0
        for pid, qty in merged.items():
            p = c.execute("SELECT * FROM products WHERE id=? AND active=1", (pid,)).fetchone()
            if not p:
                raise ValueError("An item in your cart is no longer available.")
            if p["stock"] < qty:
                raise ValueError(f"Only {p['stock']} of {p['name']} left.")
            c.execute("UPDATE products SET stock=stock-? WHERE id=?", (qty, pid))
            lines.append({"name": p["name"], "unit": p["unit"], "qty": qty, "price": p["price"]})
            subtotal += p["price"] * qty
        total = subtotal + int(delivery_fee)
        now = time.time()
        cur = c.execute(
            "INSERT INTO orders(order_no,name,phone,phone_last4,address,items,total,status,note,created,updated)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (f"tmp{now}", name, ph, ph[-4:], address, json.dumps(lines), total, "Pending payment", "", now, now))
        no = _free_order_no(c, cur.lastrowid)
        c.execute("UPDATE orders SET order_no=? WHERE id=?", (no, cur.lastrowid))
    return {"order_no": no, "total": total, "subtotal": subtotal, "delivery_fee": int(delivery_fee), "items": lines}


def lookup_order(order_no, last4):
    with db() as c:
        row = c.execute("SELECT * FROM orders WHERE order_no=? AND phone_last4=?",
                        (_clean_no(order_no), re.sub(r"\D", "", str(last4 or "")))).fetchone()
    return _order(row) if row else None


def list_orders(status=None, q=None, limit=300):
    sql, args = "SELECT * FROM orders WHERE 1=1", []
    if status in STATUSES:
        sql += " AND status=?"
        args.append(status)
    if q:
        sql += " AND (order_no LIKE ? OR name LIKE ? OR phone LIKE ?)"
        args += [f"%{q[:30]}%"] * 3
    with db() as c:
        rows = c.execute(sql + " ORDER BY id DESC LIMIT ?", args + [limit]).fetchall()
    return [_order(r) for r in rows]


def set_order_status(oid, status, note=""):
    if status not in STATUSES:
        raise ValueError("Unknown status.")
    with db() as c:
        cur = c.execute("UPDATE orders SET status=?, note=?, updated=? WHERE id=?",
                        (status, str(note or "")[:200], time.time(), oid))
        return cur.rowcount > 0


def import_orders_csv(text):
    """CSV columns: name, phone (required); order_no, address, total, status, note (optional)."""
    rows = list(csv.DictReader(io.StringIO(text)))[:2000]
    added = updated = skipped = 0
    with db() as c:
        for raw in rows:
            r = {str(k or "").strip().lower(): str(v or "").strip() for k, v in raw.items()}
            ph = norm_phone(r.get("phone"))
            no = _clean_no(r.get("order_no"))
            status = r.get("status") if r.get("status") in STATUSES else "Processing"
            existing = c.execute("SELECT id FROM orders WHERE order_no=?", (no,)).fetchone() if no else None
            if existing:
                c.execute("UPDATE orders SET status=?, note=?, updated=? WHERE id=?",
                          (status, r.get("note", "")[:200], time.time(), existing["id"]))
                updated += 1
                continue
            if not r.get("name") or not ph:
                skipped += 1
                continue
            try:
                total = int(float(r.get("total") or 0))
            except ValueError:
                total = 0
            now = time.time()
            cur = c.execute(
                "INSERT INTO orders(order_no,name,phone,phone_last4,address,items,total,status,note,created,updated)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (f"tmp{now}{added}", r["name"][:80], ph, ph[-4:], r.get("address", "")[:200], "[]", total,
                 status, r.get("note", "")[:200], now, now))
            c.execute("UPDATE orders SET order_no=? WHERE id=?", (no or _free_order_no(c, cur.lastrowid), cur.lastrowid))
            added += 1
    return added, updated, skipped


def _safe_cell(v):
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in "=+-@" else v   # stop spreadsheet formula injection


def export_orders_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["order_no", "name", "phone", "address", "total", "status", "note", "created"])
    for o in list_orders(limit=100000):
        w.writerow([_safe_cell(x) for x in (o["order_no"], o["name"], o["phone"], o["address"], o["total"],
                                            o["status"], o["note"], time.strftime("%Y-%m-%d %H:%M", time.localtime(o["created"])))])
    return out.getvalue()


# ---------------------------------------------------------------- products
def list_products(active_only=True):
    sql = "SELECT * FROM products" + (" WHERE active=1 AND stock>0" if active_only else "") + " ORDER BY category, name"
    with db() as c:
        return [dict(r) for r in c.execute(sql).fetchall()]


_STOP = {"the", "you", "have", "for", "and", "how", "can", "buy", "get", "any", "are", "what", "your",
         "with", "price", "much", "does", "cost", "want", "need", "order", "some", "ninataka", "nataka", "bei"}


def _stem(w):
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def search_products(text, limit=5):
    """Products whose name shares a word with the customer's message (in stock, visible)."""
    words = {_stem(w) for w in re.findall(r"[a-z]{3,}", str(text).lower()) if w not in _STOP}
    if not words:
        return []
    hits = []
    for p in list_products():
        name_words = {_stem(w) for w in re.findall(r"[a-z]{3,}", p["name"].lower())}
        if words & name_words:
            hits.append(p)
    return hits[:limit]


def save_product(d):
    try:
        name = str(d.get("name", "")).strip()[:80]
        price, stock = int(d.get("price")), int(d.get("stock"))
    except (TypeError, ValueError):
        raise ValueError("Price and stock must be whole numbers.")
    if not name:
        raise ValueError("Product name is required.")
    if not (0 <= price <= 10_000_000 and 0 <= stock <= 1_000_000):
        raise ValueError("Price or stock out of range.")
    unit, cat = str(d.get("unit", ""))[:20], str(d.get("category", "General"))[:30] or "General"
    active = 1 if d.get("active", True) else 0
    with db() as c:
        if d.get("id"):
            cur = c.execute("UPDATE products SET name=?,price=?,unit=?,category=?,stock=?,active=? WHERE id=?",
                            (name, price, unit, cat, stock, active, int(d["id"])))
            if not cur.rowcount:
                raise ValueError("Product not found.")
            return int(d["id"])
        return c.execute("INSERT INTO products(name,price,unit,category,stock,active) VALUES(?,?,?,?,?,?)",
                         (name, price, unit, cat, stock, active)).lastrowid


def delete_product(pid):
    with db() as c:
        return c.execute("DELETE FROM products WHERE id=?", (pid,)).rowcount > 0


# ---------------------------------------------------------------- staff inbox
def add_handoff(name, contact, message, channel="web"):
    with db() as c:
        return c.execute("INSERT INTO handoffs(created,name,contact,message,channel) VALUES(?,?,?,?,?)",
                         (time.time(), str(name)[:80], str(contact)[:80], str(message)[:1000], channel)).lastrowid


def list_handoffs(done=None):
    sql, args = "SELECT * FROM handoffs", []
    if done is not None:
        sql += " WHERE done=?"
        args.append(1 if done else 0)
    with db() as c:
        return [dict(r) for r in c.execute(sql + " ORDER BY done, id DESC LIMIT 300", args).fetchall()]


def update_handoff(hid, done, staff_note):
    with db() as c:
        return c.execute("UPDATE handoffs SET done=?, staff_note=? WHERE id=?",
                         (1 if done else 0, str(staff_note or "")[:500], hid)).rowcount > 0


# ---------------------------------------------------------------- analytics
def log_chat(topic, lang, channel, text=None):
    with db() as c:
        c.execute("INSERT INTO chatlog(ts,topic,lang,channel) VALUES(?,?,?,?)", (time.time(), topic, lang, channel))
        if topic is None and text:
            c.execute("INSERT INTO unanswered(ts,text,channel) VALUES(?,?,?)", (time.time(), str(text)[:200], channel))


def add_feedback(topic, helpful, lang):
    with db() as c:
        c.execute("INSERT INTO feedback(ts,topic,helpful,lang) VALUES(?,?,?,?)",
                  (time.time(), topic, 1 if helpful else 0, lang))


def list_unanswered():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM unanswered ORDER BY id DESC LIMIT 300").fetchall()]


def delete_unanswered(uid):
    with db() as c:
        return c.execute("DELETE FROM unanswered WHERE id=?", (uid,)).rowcount > 0


def stats():
    now = time.time()
    week, month = now - 7 * 86400, now - 30 * 86400
    t = time.localtime()
    midnight = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1))
    with db() as c:
        one = lambda sql, *a: c.execute(sql, a).fetchone()[0] or 0
        allrows = lambda sql, *a: [dict(r) for r in c.execute(sql, a).fetchall()]
        marks = ",".join("?" * len(REVENUE))
        return {
            "chats_7d": one("SELECT COUNT(*) FROM chatlog WHERE ts>?", week),
            "answered_7d": one("SELECT COUNT(*) FROM chatlog WHERE ts>? AND topic IS NOT NULL", week),
            "unanswered_total": one("SELECT COUNT(*) FROM unanswered"),
            "top_topics": allrows("SELECT topic, COUNT(*) n FROM chatlog WHERE ts>? AND topic IS NOT NULL "
                                  "GROUP BY topic ORDER BY n DESC LIMIT 8", week),
            "daily": allrows("SELECT date(ts,'unixepoch','localtime') d, COUNT(*) n FROM chatlog WHERE ts>? "
                             "GROUP BY d ORDER BY d", week),
            "helpful_yes": one("SELECT COUNT(*) FROM feedback WHERE ts>? AND helpful=1", month),
            "helpful_no": one("SELECT COUNT(*) FROM feedback WHERE ts>? AND helpful=0", month),
            "handoffs_open": one("SELECT COUNT(*) FROM handoffs WHERE done=0"),
            "orders_today": one("SELECT COUNT(*) FROM orders WHERE created>?", midnight),
            "orders_by_status": allrows("SELECT status, COUNT(*) n FROM orders GROUP BY status"),
            "revenue": one(f"SELECT SUM(total) FROM orders WHERE status IN ({marks})", *REVENUE),
            "low_stock": one("SELECT COUNT(*) FROM products WHERE active=1 AND stock<=5"),
        }
