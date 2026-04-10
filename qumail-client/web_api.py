"""
QuMail Web API — Flask-based crypto proxy for the web GUI.

This local service wraps the existing Python crypto module (Kyber-512 + AES-256-GCM)
and email management logic, exposing a REST API that the React frontend communicates with.
The server acts as a bridge between the browser and the Django email server.

Usage:
    python3 web_api.py [--port 5000] [--debug]
"""

import os
import sys
import json
import time
import base64
import hashlib
import argparse
import requests
from datetime import datetime

from flask import Flask, request, jsonify
from flask_cors import CORS

# Add parent directory to path for crypto imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import crypto.crypto as crypto
import user_email
from crypto.crystal.kyber import Kyber512

app = Flask(__name__)
CORS(app)

# Global state
state = {
    "server_host": None,
    "username": None,
}


# ──────────────────────── Helpers ────────────────────────


def _get_user_data(username):
    """Load user data from local JSON file."""
    parent_dir = os.path.expanduser("~")
    path = os.path.join(parent_dir, "qumail", f"{username}.json")
    if not os.path.isfile(path):
        return None
    with open(path, "r") as f:
        return json.load(f)


def _error(msg, status=400):
    return jsonify({"error": msg}), status


def _require_login(f):
    """Decorator: require active login."""
    from functools import wraps

    @wraps(f)
    def wrapper(*args, **kwargs):
        if not state["username"]:
            return _error("Not logged in", 401)
        return f(*args, **kwargs)

    return wrapper


def _require_server(f):
    """Decorator: require server connection."""
    from functools import wraps

    @wraps(f)
    def wrapper(*args, **kwargs):
        if not state["server_host"]:
            return _error("Not connected to server", 400)
        return f(*args, **kwargs)

    return wrapper


# ──────────────────────── Connection ────────────────────────


@app.route("/api/connect", methods=["POST"])
def connect():
    data = request.json or {}
    host = data.get("host", "").strip()
    if not host:
        return _error("Server host required")
    state["server_host"] = host
    return jsonify({"message": f"Connected to {host}", "host": host})


# ──────────────────────── Auth ────────────────────────


@app.route("/api/create-account", methods=["POST"])
@_require_server
def create_account():
    data = request.json or {}
    name = data.get("name", "").strip()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()

    if not all([name, username, password]):
        return _error("Name, username, and password required")

    server = state["server_host"]

    # Check uniqueness
    try:
        resp = requests.get(
            f"http://{server}/qumail/check-uniqueness/",
            params={"username": username},
        ).json()
        if resp["Status"] != "Positive":
            return _error("Username already taken")
    except requests.ConnectionError:
        return _error("Cannot connect to server", 502)

    # Generate Kyber keypair
    t_start = time.perf_counter()
    pk, sk = Kyber512.keygen()
    t_keygen = (time.perf_counter() - t_start) * 1000

    pk_b64 = base64.b64encode(pk).decode("utf-8")
    sk_b64 = base64.b64encode(sk).decode("utf-8")

    # Save locally
    parent_dir = os.path.expanduser("~")
    path = os.path.join(parent_dir, "qumail")
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, f"{username}.json"), "w") as f:
        json.dump(
            {
                "Name": name,
                "UserName": username,
                "Kyber Public Key": pk_b64,
                "Kyber Private Key": sk_b64,
                "Password": password,
            },
            f,
            indent=4,
        )

    user_email.init_db()

    # Register with server
    try:
        resp = requests.post(
            f"http://{server}/qumail/register-user/",
            data={
                "name": name,
                "username": username,
                "public_key": pk_b64,
                "password": password,
            },
        ).json()
        if resp["Status"] != "Positive":
            return _error("Server registration failed")
    except requests.ConnectionError:
        return _error("Cannot connect to server", 502)

    state["username"] = username

    return jsonify(
        {
            "message": "Account created",
            "username": username,
            "keygen_ms": round(t_keygen, 2),
            "public_key_preview": f"{pk_b64[:32]}...{pk_b64[-16:]}",
        }
    )


@app.route("/api/login", methods=["POST"])
def login():
    data = request.json or {}
    username = data.get("username", "").strip()
    if not username:
        return _error("Username required")

    user_data = _get_user_data(username)
    if not user_data:
        return _error("Account not found on this device")

    user_email.init_db()
    state["username"] = username
    counts = user_email.get_email_counts(username)

    return jsonify(
        {
            "message": f"Logged in as {username}",
            "username": username,
            "name": user_data.get("Name", ""),
            "inbox_count": counts["inbox"],
            "sent_count": counts["sent"],
            "public_key_preview": user_data.get("Kyber Public Key", "")[:48] + "...",
        }
    )


@app.route("/api/logout", methods=["POST"])
def logout():
    prev = state["username"]
    state["username"] = None
    return jsonify({"message": f"Logged out from {prev}" if prev else "Not logged in"})


# ──────────────────────── Email Operations ────────────────────────


@app.route("/api/compose", methods=["POST"])
@_require_login
@_require_server
def compose():
    data = request.json or {}
    receiver = data.get("to", "").strip()
    subject = data.get("subject", "").strip()
    body = data.get("body", "").strip()

    if not all([receiver, subject, body]):
        return _error("To, subject, and body required")

    server = state["server_host"]
    username = state["username"]
    steps = []

    # Step 1: Check receiver exists
    try:
        resp = requests.get(
            f"http://{server}/qumail/check-uniqueness/",
            params={"username": receiver},
        ).json()
        if resp["Status"] == "Positive":
            return _error("Receiver does not exist")
    except requests.ConnectionError:
        return _error("Cannot connect to server", 502)

    # Step 2: Get receiver's public key
    t1 = time.perf_counter()
    pk_resp = requests.get(
        f"http://{server}/qumail/get-public-key/",
        params={"username": receiver},
    ).json()
    receiver_pk = pk_resp["Public Key"]
    receiver_name = pk_resp.get("Name", receiver)
    steps.append({"step": 1, "label": "Fetched receiver's public key", "ms": round((time.perf_counter() - t1) * 1000, 2)})

    # Step 3: Kyber encapsulation + AES encryption for subject
    t2 = time.perf_counter()
    encrypted_subject = crypto.encrypt(subject, receiver_pk)
    steps.append({"step": 2, "label": "Kyber encapsulation (shared secret)", "ms": round((time.perf_counter() - t2) * 1000, 2)})

    # Step 4: AES encryption for body
    t3 = time.perf_counter()
    encrypted_body = crypto.encrypt(body, receiver_pk)
    steps.append({"step": 3, "label": f"AES-256-GCM encrypted body ({len(body)} chars)", "ms": round((time.perf_counter() - t3) * 1000, 2)})

    # Step 5: Send
    t4 = time.perf_counter()
    user_data = _get_user_data(username)
    resp = requests.post(
        f"http://{server}/qumail/post-email/",
        data={
            "reciever_username": receiver,
            "sender_username": username,
            "subject": json.dumps(encrypted_subject),
            "body": json.dumps(encrypted_body),
            "password": user_data["Password"],
        },
    ).json()
    steps.append({"step": 4, "label": "Sent encrypted email", "ms": round((time.perf_counter() - t4) * 1000, 2)})

    if resp["Status"] != "Positive":
        return _error(resp.get("Message", "Failed to send"))

    # Save sent email locally
    conn = user_email._get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """INSERT INTO emails (owner, sender, receiver, subject, body, datetime_of_arrival, encrypted, folder)
           VALUES (?, ?, ?, ?, ?, ?, 0, 'sent')""",
        (username, username, receiver, subject, body, now),
    )
    conn.commit()
    conn.close()

    return jsonify(
        {
            "message": f"Email sent to {receiver_name} ({receiver})",
            "steps": steps,
        }
    )


@app.route("/api/sync", methods=["POST"])
@_require_login
@_require_server
def sync():
    server = state["server_host"]
    username = state["username"]
    user_data = _get_user_data(username)
    steps = []

    # Fetch from server
    t1 = time.perf_counter()
    resp = requests.get(
        f"http://{server}/qumail/get-inbox/",
        params={"username": username, "password": user_data["Password"]},
    ).json()

    if resp["Status"] == "Negative":
        return _error(resp["Message"])

    emails = resp.get("Emails", [])
    steps.append({"step": 1, "label": f"Downloaded {len(emails)} email(s)", "ms": round((time.perf_counter() - t1) * 1000, 2)})

    if not emails:
        return jsonify({"message": "No new emails", "count": 0, "steps": steps})

    conn = user_email._get_db()
    decrypted_count = 0

    for i, email in enumerate(emails):
        try:
            email["encrypted_subject"] = json.loads(email["encrypted_subject"])
            email["encrypted_body"] = json.loads(email["encrypted_body"])

            t2 = time.perf_counter()
            decrypted_subject = crypto.decrypt(
                email["encrypted_subject"]["tag"],
                email["encrypted_subject"]["concatenated_string"],
                username,
            )
            decrypted_body = crypto.decrypt(
                email["encrypted_body"]["tag"],
                email["encrypted_body"]["concatenated_string"],
                username,
            )
            t_dec = round((time.perf_counter() - t2) * 1000, 2)

            datetime_of_arrival = email.get("datetime_of_arrival", datetime.now().isoformat())
            for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%S"):
                try:
                    dt = datetime.strptime(datetime_of_arrival, fmt)
                    datetime_of_arrival = dt.strftime("%Y-%m-%d %H:%M:%S")
                    break
                except ValueError:
                    continue

            conn.execute(
                """INSERT INTO emails (owner, sender, receiver, subject, body, datetime_of_arrival, encrypted, folder)
                   VALUES (?, ?, ?, ?, ?, ?, 0, 'inbox')""",
                (username, email["sender"], username, decrypted_subject, decrypted_body, datetime_of_arrival),
            )
            decrypted_count += 1
            steps.append({"step": i + 2, "label": f"Decrypted email from {email['sender']}", "ms": t_dec})
        except Exception as e:
            steps.append({"step": i + 2, "label": f"Failed: {str(e)}", "ms": 0})

    conn.commit()
    conn.close()

    return jsonify(
        {
            "message": f"Synced {decrypted_count}/{len(emails)} email(s)",
            "count": decrypted_count,
            "steps": steps,
        }
    )


@app.route("/api/inbox", methods=["GET"])
@_require_login
def inbox():
    count = request.args.get("count", 50, type=int)
    username = state["username"]
    conn = user_email._get_db()
    emails = conn.execute(
        """SELECT id, sender, receiver, subject, body, datetime_of_arrival, folder
           FROM emails WHERE owner = ? AND folder = 'inbox'
           ORDER BY datetime_of_arrival DESC LIMIT ?""",
        (username, count),
    ).fetchall()
    conn.close()
    return jsonify(
        {
            "emails": [
                {
                    "id": e["id"],
                    "sender": e["sender"],
                    "subject": e["subject"],
                    "body": e["body"],
                    "date": e["datetime_of_arrival"],
                }
                for e in emails
            ],
            "count": len(emails),
        }
    )


@app.route("/api/sent", methods=["GET"])
@_require_login
def sent():
    count = request.args.get("count", 50, type=int)
    username = state["username"]
    conn = user_email._get_db()
    emails = conn.execute(
        """SELECT id, sender, receiver, subject, body, datetime_of_arrival, folder
           FROM emails WHERE owner = ? AND folder = 'sent'
           ORDER BY datetime_of_arrival DESC LIMIT ?""",
        (username, count),
    ).fetchall()
    conn.close()
    return jsonify(
        {
            "emails": [
                {
                    "id": e["id"],
                    "receiver": e["receiver"],
                    "subject": e["subject"],
                    "body": e["body"],
                    "date": e["datetime_of_arrival"],
                }
                for e in emails
            ],
            "count": len(emails),
        }
    )


@app.route("/api/email/<int:email_id>", methods=["GET"])
@_require_login
def read_email_api(email_id):
    username = state["username"]
    conn = user_email._get_db()
    email = conn.execute(
        "SELECT * FROM emails WHERE id = ? AND owner = ?",
        (email_id, username),
    ).fetchone()
    conn.close()
    if not email:
        return _error("Email not found", 404)
    return jsonify(
        {
            "id": email["id"],
            "sender": email["sender"],
            "receiver": email["receiver"],
            "subject": email["subject"],
            "body": email["body"],
            "date": email["datetime_of_arrival"],
            "folder": email["folder"],
        }
    )


@app.route("/api/clear-inbox", methods=["POST"])
@_require_login
@_require_server
def clear_inbox_api():
    username = state["username"]
    user_data = _get_user_data(username)
    server = state["server_host"]

    resp = requests.post(
        f"http://{server}/qumail/clear-inbox/",
        data={"username": username, "password": user_data["Password"]},
    ).json()

    if resp["Status"] == "Negative":
        return _error(resp["Message"])

    conn = user_email._get_db()
    conn.execute("DELETE FROM emails WHERE owner = ? AND folder = 'inbox'", (username,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Inbox cleared"})


@app.route("/api/clear-sent", methods=["POST"])
@_require_login
def clear_sent_api():
    username = state["username"]
    conn = user_email._get_db()
    conn.execute("DELETE FROM emails WHERE owner = ? AND folder = 'sent'", (username,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Sent folder cleared"})


@app.route("/api/status", methods=["GET"])
def status():
    username = state["username"]
    counts = user_email.get_email_counts(username) if username else {"inbox": 0, "sent": 0}
    user_data = _get_user_data(username) if username else None

    return jsonify(
        {
            "connected": state["server_host"] is not None,
            "server": state["server_host"],
            "logged_in": username is not None,
            "username": username,
            "name": user_data.get("Name", "") if user_data else None,
            "inbox_count": counts["inbox"],
            "sent_count": counts["sent"],
            "public_key_preview": (
                user_data.get("Kyber Public Key", "")[:48] + "..."
                if user_data
                else None
            ),
        }
    )


@app.route("/api/kyber-info", methods=["GET"])
def kyber_info():
    return jsonify(
        {
            "algorithm": "CRYSTALS-Kyber-512",
            "standard": "FIPS 203 (ML-KEM)",
            "security_level": "NIST Level 1 (≈ AES-128)",
            "basis": "Module-LWE (Learning With Errors)",
            "ring": "Rq = Zq[X] / (X²⁵⁶ + 1)",
            "parameters": {
                "n": {"value": 256, "desc": "Polynomial ring dimension"},
                "k": {"value": 2, "desc": "Module rank"},
                "q": {"value": 3329, "desc": "Modulus"},
                "eta1": {"value": 3, "desc": "CBD parameter (secret/noise)"},
                "eta2": {"value": 2, "desc": "CBD parameter (encryption noise)"},
                "du": {"value": 10, "desc": "Compression parameter (u)"},
                "dv": {"value": 4, "desc": "Compression parameter (v)"},
            },
            "key_sizes": {
                "public_key": "800 bytes",
                "private_key": "1,632 bytes",
                "ciphertext": "768 bytes",
                "shared_secret": "32 bytes",
            },
            "workflow": [
                "KeyGen — Generates Kyber keypair at account creation",
                "Encapsulation — Sender creates shared secret using receiver's public key",
                "AES-256-GCM — Message encrypted with shared secret (authenticated)",
                "Decapsulation — Receiver recovers shared secret with private key",
                "Decryption — Message decrypted and integrity verified locally",
            ],
        }
    )


@app.route("/api/search", methods=["GET"])
@_require_login
def search():
    query = request.args.get("q", "").strip()
    if not query:
        return _error("Search query required")

    username = state["username"]
    conn = user_email._get_db()
    emails = conn.execute(
        """SELECT id, sender, receiver, subject, body, datetime_of_arrival, folder
           FROM emails
           WHERE owner = ? AND (subject LIKE ? OR body LIKE ? OR sender LIKE ?)
           ORDER BY datetime_of_arrival DESC LIMIT 20""",
        (username, f"%{query}%", f"%{query}%", f"%{query}%"),
    ).fetchall()
    conn.close()

    return jsonify(
        {
            "emails": [
                {
                    "id": e["id"],
                    "sender": e["sender"],
                    "receiver": e["receiver"],
                    "subject": e["subject"],
                    "body": e["body"],
                    "date": e["datetime_of_arrival"],
                    "folder": e["folder"],
                }
                for e in emails
            ],
            "count": len(emails),
            "query": query,
        }
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="QuMail Web API")
    parser.add_argument("--port", type=int, default=5000, help="Port (default: 5000)")
    parser.add_argument("--debug", action="store_true", help="Debug mode")
    args = parser.parse_args()

    user_email.init_db()
    print(f"\n🔐 QuMail Web API running on http://localhost:{args.port}\n")
    app.run(host="0.0.0.0", port=args.port, debug=args.debug)
