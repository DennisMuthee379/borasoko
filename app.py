"""Soko Bora help desk, shop and admin (Flask).

Run (testing):     python app.py            then open http://localhost:8000
Run (production):  waitress-serve --port=$PORT app:app      (HTTPS must be in front)
Terminal mode:     python app.py --cli
Settings come from environment variables: see .env.example
"""
import hmac
import json
import os
import re
import secrets
import sys
import time
from collections import defaultdict, deque
from functools import wraps

from flask import Flask, Response, jsonify, request, send_from_directory, session

import content
import engine
import notify
import store
from content import DELIVERY_FEE, STORE

BASE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=os.path.join(BASE, "static"), static_url_path="")
app.config.update(
    MAX_CONTENT_LENGTH=262144,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",
    PERMANENT_SESSION_LIFETIME=12 * 3600,
    SEND_FILE_MAX_AGE_DEFAULT=300,
)
if os.environ.get("TRUST_PROXY") == "1":       # set when behind a host's proxy so IPs are real
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)


def _persisted(name, make):
    path = os.path.join(store.DATA_DIR, name)
    if os.path.exists(path):
        return open(path).read().strip(), False
    value = make()
    with open(path, "w") as f:
        f.write(value)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return value, True


app.secret_key = os.environ.get("SECRET_KEY") or _persisted("secret.key", lambda: secrets.token_hex(32))[0]
if os.environ.get("ADMIN_PASSWORD"):
    ADMIN_PASSWORD, _pw_new = os.environ["ADMIN_PASSWORD"], False
else:
    ADMIN_PASSWORD, _pw_new = _persisted("admin_password.txt", lambda: secrets.token_urlsafe(9))
SEEDED = store.init()
TOPICS_JSON = json.dumps(engine.topics_payload())

# ------------------------------------------------------------ rate limiting
_hits = defaultdict(deque)


def hit(key, limit, window=60):
    now = time.time()
    q = _hits[key]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(now)
    if len(_hits) > 5000:
        for k in [k for k, v in _hits.items() if not v]:
            del _hits[k]
    return False


def is_admin():
    return session.get("admin") is True


@app.before_request
def guard():
    if request.method != "POST" or request.path.startswith("/webhook/"):
        return
    ip = request.remote_addr or "?"
    if request.path == "/api/admin/login":
        bucket, limit = "login", 5
    elif request.path == "/api/checkout":
        bucket, limit = "checkout", 10
    elif request.path.startswith("/api/admin/") and is_admin():
        return
    else:
        bucket, limit = "chat", 30
    if hit(f"{ip}:{bucket}", limit):
        return jsonify(error="Too many requests. Please wait a minute."), 429


@app.after_request
def headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    resp.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
    if request.path.startswith("/api/admin"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


def _json():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _lang(d):
    return "sw" if d.get("lang") == "sw" else "en"


# ------------------------------------------------------------ public pages + chat API
@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/topics")
def topics():
    r = app.response_class(TOPICS_JSON, mimetype="application/json")
    r.headers["Cache-Control"] = "public, max-age=300"
    return r


@app.post("/api/chat")
def chat():
    d = _json()
    msg, lang = str(d.get("message", ""))[:200], _lang(d)
    found = store.search_products(msg)
    if found:                                    # a product name beats a generic topic match
        reply = engine.get_reply("shop", lang)
        reply["answer"] = ("Nimepata bidhaa hizi. Bonyeza Agiza kuagiza moja kwa moja:" if lang == "sw"
                           else "I found these. Tap Order to buy straight from here:")
        reply["products"], reply["related"] = found, engine.related(["track_order", "payment", "delivery"], lang)
        reply["link"] = "/shop.html"
        store.log_chat("shop", lang, "web")
    else:
        reply = engine.get_reply(msg, lang)
        store.log_chat(reply["id"], lang, "web", msg)
    return jsonify(reply)


@app.post("/api/log")
def log_button():
    """Counts topic-button taps (answered in the browser) so the stats are complete."""
    d = _json()
    if d.get("topic") in engine.BY_ID:
        store.log_chat(d["topic"], _lang(d), "button")
    return jsonify(ok=True)


@app.post("/api/feedback")
def feedback():
    d = _json()
    if d.get("topic") in engine.BY_ID and isinstance(d.get("helpful"), bool):
        store.add_feedback(d["topic"], d["helpful"], _lang(d))
    return jsonify(ok=True)


def order_text(o, lang):
    status = store.STATUS_SW.get(o["status"], o["status"]) if lang == "sw" else o["status"]
    label = "Agizo" if lang == "sw" else "Order"
    text = f"{label} {o['order_no']}: {status}."
    return text + (f"\n{o['note']}" if o.get("note") else "")


@app.post("/api/order")
def order():
    d = _json()
    lang = _lang(d)
    o = store.lookup_order(str(d.get("order_no", "")), str(d.get("last4", "")))
    if not o:
        msg = ("Sijaliona agizo hilo. Angalia namba ya agizo na tarakimu 4 za mwisho za simu, au bonyeza \"Zungumza na mtu\"."
               if lang == "sw" else
               "I couldn't find that order. Check the order number and the last 4 digits of your phone, "
               "or tap \"Talk to a person\".")
        return jsonify(ok=False, answer=msg)
    return jsonify(ok=True, answer=order_text(o, lang))


@app.post("/api/handoff")
def handoff():
    d = _json()
    name, contact, message = (str(d.get(k, "")).strip() for k in ("name", "contact", "message"))
    if not (name and contact and message):
        msg = ("Tafadhali jaza jina, simu/barua pepe na ujumbe." if _lang(d) == "sw"
               else "Please fill in your name, phone/email and message.")
        return jsonify(ok=False, answer=msg), 400
    store.add_handoff(name, contact, message)
    notify.send_email(f"Soko Bora: message from {name[:40]}", f"{name}\n{contact}\n\n{message}", STORE["email"])
    msg = ("Asante. Ujumbe wako umetumwa na timu yetu itawasiliana nawe ndani ya siku moja ya kazi."
           if _lang(d) == "sw" else
           "Thank you. Your message has been sent and our team will contact you within one working day.")
    return jsonify(ok=True, answer=msg)


# ------------------------------------------------------------ shop
@app.get("/api/products")
def products():
    r = jsonify(products=store.list_products(), delivery_fee=DELIVERY_FEE,
                whatsapp=store.intl(STORE["whatsapp"]))
    r.headers["Cache-Control"] = "no-store"
    return r


def pay_text(lang, order_no, total):
    if lang == "sw":
        return (f"Tuma KES {total:,} kwa M-Pesa Pochi la Biashara kwenda {STORE['pochi']}. "
                f"Kisha tutumie namba ya agizo {order_no} na msimbo wa uthibitisho wa M-Pesa kwa WhatsApp ({STORE['whatsapp']}) "
                "ili tuthibitishe agizo lako.")
    return (f"Send KES {total:,} via M-Pesa Pochi la Biashara to {STORE['pochi']}. "
            f"Then send your order number {order_no} and the M-Pesa confirmation code on WhatsApp ({STORE['whatsapp']}) "
            "so we can confirm your order.")


@app.post("/api/checkout")
def checkout():
    d = _json()
    items = d.get("items")
    if not isinstance(items, list) or len(items) > 30 or not all(isinstance(i, dict) for i in items):
        return jsonify(ok=False, error="Invalid cart."), 400
    try:
        o = store.checkout(d.get("name"), d.get("phone"), d.get("address"), items, DELIVERY_FEE)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    lines = "\n".join(f"- {i['qty']} x {i['name']} ({i['unit']})" for i in o["items"])
    notify.send_email(f"Soko Bora: new order {o['order_no']} (KES {o['total']:,})",
                      f"{d.get('name')}\n{d.get('phone')}\n{d.get('address')}\n\n{lines}\n\nTotal KES {o['total']:,}",
                      STORE["email"])
    return jsonify(ok=True, order_no=o["order_no"], total=o["total"],
                   instructions=pay_text(_lang(d), o["order_no"], o["total"]))


# ------------------------------------------------------------ admin
def admin_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not is_admin():
            return jsonify(error="Please log in."), 401
        return fn(*a, **kw)
    return wrapper


@app.post("/api/admin/login")
def admin_login():
    pw = str(_json().get("password", ""))
    if hmac.compare_digest(pw.encode(), ADMIN_PASSWORD.encode()):
        session.clear()
        session.permanent = True
        session["admin"] = True
        return jsonify(ok=True)
    return jsonify(ok=False, error="Wrong password."), 401


@app.post("/api/admin/logout")
def admin_logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/admin/me")
def admin_me():
    return jsonify(admin=is_admin(), statuses=store.STATUSES)


@app.get("/api/admin/stats")
@admin_required
def admin_stats():
    s = store.stats()
    s["email_alerts"] = notify.email_enabled()
    s["whatsapp_bot"] = notify.wa_enabled()
    return jsonify(s)


@app.get("/api/admin/orders")
@admin_required
def admin_orders():
    return jsonify(orders=store.list_orders(request.args.get("status"), request.args.get("q")))


@app.post("/api/admin/orders/<int:oid>")
@admin_required
def admin_order_update(oid):
    d = _json()
    try:
        ok = store.set_order_status(oid, str(d.get("status", "")), d.get("note", ""))
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    return jsonify(ok=ok), (200 if ok else 404)


@app.post("/api/admin/orders-import")
@admin_required
def admin_orders_import():
    added, updated, skipped = store.import_orders_csv(str(_json().get("csv", "")))
    return jsonify(ok=True, added=added, updated=updated, skipped=skipped)


@app.get("/api/admin/orders.csv")
@admin_required
def admin_orders_csv():
    return Response(store.export_orders_csv(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=orders.csv"})


@app.get("/api/admin/inbox")
@admin_required
def admin_inbox():
    return jsonify(messages=store.list_handoffs(), whatsapp=store.intl(STORE["whatsapp"]))


@app.post("/api/admin/inbox/<int:hid>")
@admin_required
def admin_inbox_update(hid):
    d = _json()
    ok = store.update_handoff(hid, bool(d.get("done")), d.get("staff_note", ""))
    return jsonify(ok=ok), (200 if ok else 404)


@app.get("/api/admin/products")
@admin_required
def admin_products():
    return jsonify(products=store.list_products(active_only=False))


@app.post("/api/admin/products")
@admin_required
def admin_product_save():
    try:
        return jsonify(ok=True, id=store.save_product(_json()))
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400


@app.delete("/api/admin/products/<int:pid>")
@admin_required
def admin_product_delete(pid):
    ok = store.delete_product(pid)
    return jsonify(ok=ok), (200 if ok else 404)


@app.get("/api/admin/unanswered")
@admin_required
def admin_unanswered():
    return jsonify(items=store.list_unanswered())


@app.delete("/api/admin/unanswered/<int:uid>")
@admin_required
def admin_unanswered_delete(uid):
    return jsonify(ok=store.delete_unanswered(uid))


# ------------------------------------------------------------ WhatsApp bot (Meta Cloud API)
ORDER_RE = re.compile(r"\b(sb\d{4,})\b\D{0,5}(\d{4})\b", re.I)


def wa_answer(sender, text):
    lang = engine.detect_lang(text)
    low = text.strip().lower()
    if low in ("agent", "human", "mtu", "mhudumu"):
        store.add_handoff("WhatsApp customer", sender, "Asked for a person on WhatsApp.", "whatsapp")
        notify.send_email("Soko Bora: WhatsApp customer wants a person", f"Number: {sender}", STORE["email"])
        return ("Asante. Timu yetu itawasiliana nawe hivi karibuni." if lang == "sw"
                else "Thank you. Our team will contact you shortly.")
    m = ORDER_RE.search(text)
    if m:
        o = store.lookup_order(m.group(1), m.group(2))
        store.log_chat("track_order", lang, "whatsapp")
        if o:
            return order_text(o, lang)
        return ("Sijaliona agizo hilo. Angalia namba na tarakimu 4 za mwisho za simu, mfano: SB1001 1234."
                if lang == "sw" else
                "I couldn't find that order. Check the number and the last 4 digits of your phone, e.g. SB1001 1234.")
    reply = engine.get_reply(text, lang)
    store.log_chat(reply["id"], lang, "whatsapp", text)
    out = reply["answer"]
    if reply["action"] == "track_order":
        out += "\nMfano: SB1001 1234" if lang == "sw" else "\nExample: SB1001 1234"
    if reply["link"]:
        out += "\n(Shop: open our website /shop.html)"
    if reply["related"]:
        out += ("\n\nUnaweza pia kuuliza kuhusu: " if lang == "sw" else "\n\nYou can also ask about: ") + \
               ", ".join(r["title"] for r in reply["related"])
    return out + ("\nAndika AGENT kuzungumza na mtu." if lang == "sw" else "\nReply AGENT to talk to a person.")


@app.get("/webhook/whatsapp")
def wa_verify():
    token = os.environ.get("WA_VERIFY_TOKEN", "")
    given = request.args.get("hub.verify_token", "")
    if token and request.args.get("hub.mode") == "subscribe" and hmac.compare_digest(given.encode(), token.encode()):
        return Response(re.sub(r"\D", "", request.args.get("hub.challenge", "")), mimetype="text/plain")
    return Response("forbidden", status=403, mimetype="text/plain")


@app.post("/webhook/whatsapp")
def wa_incoming():
    raw = request.get_data()
    if not notify.wa_valid_signature(raw, request.headers.get("X-Hub-Signature-256", "")):
        return Response("forbidden", status=403, mimetype="text/plain")
    data = request.get_json(silent=True) or {}
    try:
        for entry in data.get("entry", []):
            for ch in entry.get("changes", []):
                for m in ch.get("value", {}).get("messages", []):
                    if m.get("type") == "text":
                        sender = re.sub(r"\D", "", str(m.get("from", "")))[:20]
                        notify.wa_send(sender, wa_answer(sender, str(m["text"].get("body", ""))[:300]))
    except Exception as e:
        print("WhatsApp handling error:", e)
    return Response("ok", mimetype="text/plain")


# ------------------------------------------------------------ start-up
def startup_notes():
    if os.environ.get("SOKO_QUIET"):
        return
    print("Chat:   /        Shop: /shop.html        Admin: /admin.html")
    if os.environ.get("ADMIN_PASSWORD"):
        print("Admin password: taken from ADMIN_PASSWORD")
    elif _pw_new:
        print(f"Admin password (first run): {ADMIN_PASSWORD}   (saved in {store.DATA_DIR}/admin_password.txt)")
    else:
        print(f"Admin password: see {store.DATA_DIR}/admin_password.txt")
    if SEEDED:
        print("NOTE: sample products were added. Edit real prices and stock in the admin page.")
    if DELIVERY_FEE == 0:
        print("NOTE: DELIVERY_FEE in content.py is 0. Set your real delivery fee.")
    print("Email alerts:", "on" if notify.email_enabled() else "off (see notify.py)")
    print("WhatsApp bot:", "on" if notify.wa_enabled() else "off (see notify.py)")


startup_notes()


def run_cli():
    print("Soko Bora Help Desk. Type 'quit' to exit.")
    while (t := input("\n> ").strip().lower()) != "quit":
        r = engine.get_reply(t, engine.detect_lang(t))
        print(r["answer"])
        if r["related"]:
            print("Also: " + ", ".join(x["title"] for x in r["related"]))


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        port = int(os.environ.get("PORT", "8000"))
        print(f"Running at http://localhost:{port}  (Ctrl+C to stop)")
        try:
            from waitress import serve
            serve(app, host="0.0.0.0", port=port)
        except ImportError:
            app.run(host="0.0.0.0", port=port)
