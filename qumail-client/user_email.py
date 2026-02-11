import sqlite3
import os
import json
import requests
import crypto.crypto as crypto
from datetime import datetime
from termcolors import Bcolors


DB_DIR = os.path.join(os.path.expanduser("~"), "qumail")
DB_PATH = os.path.join(DB_DIR, "qumail_emails.db")


def _get_db():
    """Get a connection to the local SQLite database."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """Initialize the database tables."""
    conn = _get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner TEXT NOT NULL,
            sender TEXT NOT NULL,
            receiver TEXT,
            subject TEXT NOT NULL,
            body TEXT NOT NULL,
            datetime_of_arrival TEXT NOT NULL,
            encrypted INTEGER DEFAULT 0,
            folder TEXT DEFAULT 'inbox'
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_emails_owner_folder
        ON emails(owner, folder, datetime_of_arrival DESC)
    """)
    conn.commit()
    conn.close()


def create_and_send_email(username, serverHost):
    """Compose and send an encrypted email."""
    if username is None:
        print(Bcolors.ERROR + "You need to login first" + Bcolors.ENDC)
        return
    if serverHost is None:
        print(Bcolors.ERROR + "You need to connect to a server first" + Bcolors.ENDC)
        return

    # Get receiver username
    receiver = ""
    while True:
        receiver = input(Bcolors.OKCYAN + "To: " + Bcolors.ENDC)
        if not receiver.strip():
            print(Bcolors.ERROR + "Receiver cannot be empty" + Bcolors.ENDC)
            continue
        response = requests.get(
            "http://" + serverHost + "/qumail/check-uniqueness/",
            params={"username": receiver},
        ).json()
        if response["Status"] == "Positive":
            print(Bcolors.ERROR + "The receiver doesn't exist" + Bcolors.ENDC)
        else:
            break

    subject = input(Bcolors.OKCYAN + "Subject: " + Bcolors.ENDC)
    print(Bcolors.OKCYAN + "Body (press Enter twice to finish):" + Bcolors.ENDC)
    lines = []
    empty_count = 0
    while True:
        line = input()
        if line == "":
            empty_count += 1
            if empty_count >= 2:
                break
            lines.append("")
        else:
            empty_count = 0
            lines.append(line)
    body = "\n".join(lines).rstrip()

    if not body:
        print(Bcolors.ERROR + "Cannot send empty email" + Bcolors.ENDC)
        return

    # Fetch receiver's public key
    print(Bcolors.OKCYAN + "\n[1/4] Fetching receiver's public key..." + Bcolors.ENDC)
    try:
        pk_response = requests.get(
            "http://" + serverHost + "/qumail/get-public-key/",
            params={"username": receiver},
        ).json()
        receiver_public_key = pk_response["Public Key"]
        receiver_name = pk_response.get("Name", receiver)
        print(Bcolors.OKGREEN + "      ✓ Got public key for " + receiver_name + Bcolors.ENDC)
    except Exception as e:
        print(Bcolors.ERROR + f"      ✗ Failed to fetch public key: {e}" + Bcolors.ENDC)
        return

    # Encrypt subject and body using Kyber + AES
    print(Bcolors.OKCYAN + "[2/4] Kyber encapsulation (generating shared secret)..." + Bcolors.ENDC)
    encrypted_subject = crypto.encrypt(subject, receiver_public_key)
    print(Bcolors.OKGREEN + "      ✓ Subject encrypted" + Bcolors.ENDC)

    print(Bcolors.OKCYAN + "[3/4] AES-256 encrypting message body..." + Bcolors.ENDC)
    encrypted_body = crypto.encrypt(body, receiver_public_key)
    print(Bcolors.OKGREEN + "      ✓ Body encrypted (" + str(len(body)) + " chars → ciphertext)" + Bcolors.ENDC)

    # Send encrypted email
    print(Bcolors.OKCYAN + "[4/4] Sending encrypted email..." + Bcolors.ENDC)
    user_password = _get_user_password(username)

    response = requests.post(
        "http://" + serverHost + "/qumail/post-email/",
        data={
            "reciever_username": receiver,
            "sender_username": username,
            "subject": json.dumps(encrypted_subject),
            "body": json.dumps(encrypted_body),
            "password": user_password,
        },
    ).json()

    if response["Status"] == "Positive":
        print(Bcolors.OKGREEN + "      ✓ Email sent successfully to " + receiver + Bcolors.ENDC)
        # Save sent email locally in plaintext
        _save_sent_email(username, receiver, subject, body)
    else:
        print(Bcolors.ERROR + "      ✗ " + response.get("Message", "Failed to send") + Bcolors.ENDC)


def sync_emails(username, serverHost):
    """Sync emails from the server, decrypt them, and store locally."""
    if username is None:
        print(Bcolors.ERROR + "You need to login first" + Bcolors.ENDC)
        return
    if serverHost is None:
        print(Bcolors.ERROR + "You need to connect to a server first" + Bcolors.ENDC)
        return

    user_password = _get_user_password(username)

    print(Bcolors.OKCYAN + "Downloading emails from server..." + Bcolors.ENDC)
    response = requests.get(
        "http://" + serverHost + "/qumail/get-inbox/",
        params={"username": username, "password": user_password},
    ).json()

    if response["Status"] == "Negative":
        print(Bcolors.ERROR + response["Message"] + Bcolors.ENDC)
        return

    emails = response.get("Emails", [])
    if not emails:
        print(Bcolors.OKGREEN + "No new emails to sync" + Bcolors.ENDC)
        return

    print(Bcolors.OKGREEN + f"Downloaded {len(emails)} email(s)" + Bcolors.ENDC)
    print(Bcolors.OKCYAN + "Decrypting emails..." + Bcolors.ENDC)

    conn = _get_db()
    decrypted_count = 0

    for i, email in enumerate(emails):
        try:
            email["encrypted_subject"] = json.loads(email["encrypted_subject"])
            email["encrypted_body"] = json.loads(email["encrypted_body"])

            print(Bcolors.OKCYAN + f"\n  [{i+1}/{len(emails)}] Decrypting email from {email['sender']}..." + Bcolors.ENDC)

            # Step 1: Verify integrity
            print("    → Verifying SHA-256 integrity tag...")
            decrypted_subject = crypto.decrypt(
                email["encrypted_subject"]["tag"],
                email["encrypted_subject"]["concatenated_string"],
                username,
            )
            print(Bcolors.OKGREEN + "    ✓ Subject integrity verified & decrypted" + Bcolors.ENDC)

            # Step 2: Decrypt body
            print("    → Kyber decapsulation + AES decryption...")
            decrypted_body = crypto.decrypt(
                email["encrypted_body"]["tag"],
                email["encrypted_body"]["concatenated_string"],
                username,
            )
            print(Bcolors.OKGREEN + "    ✓ Body decrypted" + Bcolors.ENDC)

            datetime_of_arrival = email.get("datetime_of_arrival", datetime.now().isoformat())
            # Handle various datetime formats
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

        except Exception as e:
            print(Bcolors.ERROR + f"    ✗ Failed to decrypt: {e}" + Bcolors.ENDC)

    conn.commit()
    conn.close()
    print(Bcolors.OKGREEN + f"\nSuccessfully synced {decrypted_count}/{len(emails)} email(s)" + Bcolors.ENDC)


def show_emails(username, folder="inbox", count=10):
    """Display emails from a folder."""
    if username is None:
        print(Bcolors.ERROR + "You need to login first" + Bcolors.ENDC)
        return

    conn = _get_db()
    emails = conn.execute(
        """SELECT id, sender, receiver, subject, body, datetime_of_arrival, folder
           FROM emails
           WHERE owner = ? AND folder = ?
           ORDER BY datetime_of_arrival DESC
           LIMIT ?""",
        (username, folder, count),
    ).fetchall()
    conn.close()

    if not emails:
        print(Bcolors.WARNING + f"No emails in {folder}" + Bcolors.ENDC)
        return

    folder_label = "📥 INBOX" if folder == "inbox" else "📤 SENT"
    print(f"\n{Bcolors.BOLD}{folder_label} ({len(emails)} email{'s' if len(emails) != 1 else ''}){Bcolors.ENDC}\n")

    for i, email in enumerate(emails):
        num = i + 1
        sender = email["sender"]
        receiver = email["receiver"] or ""
        subject = email["subject"] or "(no subject)"
        dt = email["datetime_of_arrival"]

        if folder == "inbox":
            who = f"From: {sender}"
        else:
            who = f"To: {receiver}"

        # Truncate subject if too long
        if len(subject) > 60:
            subject = subject[:57] + "..."

        print(f"  {Bcolors.BOLD}{num:>3}.{Bcolors.ENDC} {Bcolors.OKCYAN}{who}{Bcolors.ENDC}")
        print(f"       {subject}")
        print(f"       {Bcolors.WARNING}{dt}{Bcolors.ENDC}")
        print()


def read_email(username, email_id=None, folder="inbox"):
    """Read a specific email by number."""
    if username is None:
        print(Bcolors.ERROR + "You need to login first" + Bcolors.ENDC)
        return

    conn = _get_db()
    emails = conn.execute(
        """SELECT id, sender, receiver, subject, body, datetime_of_arrival, folder
           FROM emails
           WHERE owner = ? AND folder = ?
           ORDER BY datetime_of_arrival DESC""",
        (username, folder),
    ).fetchall()
    conn.close()

    if not emails:
        print(Bcolors.WARNING + f"No emails in {folder}" + Bcolors.ENDC)
        return

    if email_id is None:
        try:
            email_id = int(input(Bcolors.OKCYAN + "Enter email number: " + Bcolors.ENDC))
        except (ValueError, EOFError):
            print(Bcolors.ERROR + "Invalid number" + Bcolors.ENDC)
            return

    if email_id < 1 or email_id > len(emails):
        print(Bcolors.ERROR + f"Invalid email number. Choose 1-{len(emails)}" + Bcolors.ENDC)
        return

    email = emails[email_id - 1]

    print(f"\n{'─' * 60}")
    if folder == "inbox":
        print(f"  {Bcolors.BOLD}From:{Bcolors.ENDC}    {email['sender']}")
    else:
        print(f"  {Bcolors.BOLD}To:{Bcolors.ENDC}      {email['receiver']}")
    print(f"  {Bcolors.BOLD}Subject:{Bcolors.ENDC} {email['subject']}")
    print(f"  {Bcolors.BOLD}Date:{Bcolors.ENDC}    {email['datetime_of_arrival']}")
    print(f"{'─' * 60}")
    print(f"\n{email['body']}\n")
    print(f"{'─' * 60}\n")


def search_emails(username, query):
    """Search emails by subject or body content."""
    if username is None:
        print(Bcolors.ERROR + "You need to login first" + Bcolors.ENDC)
        return

    conn = _get_db()
    emails = conn.execute(
        """SELECT id, sender, receiver, subject, body, datetime_of_arrival, folder
           FROM emails
           WHERE owner = ? AND (subject LIKE ? OR body LIKE ? OR sender LIKE ?)
           ORDER BY datetime_of_arrival DESC
           LIMIT 20""",
        (username, f"%{query}%", f"%{query}%", f"%{query}%"),
    ).fetchall()
    conn.close()

    if not emails:
        print(Bcolors.WARNING + f"No emails matching '{query}'" + Bcolors.ENDC)
        return

    print(f"\n{Bcolors.BOLD}🔍 Search results for '{query}' ({len(emails)} found){Bcolors.ENDC}\n")

    for i, email in enumerate(emails):
        num = i + 1
        folder_icon = "📥" if email["folder"] == "inbox" else "📤"
        who = f"From: {email['sender']}" if email["folder"] == "inbox" else f"To: {email['receiver']}"
        subject = email["subject"] or "(no subject)"
        if len(subject) > 55:
            subject = subject[:52] + "..."

        print(f"  {num:>3}. {folder_icon} {Bcolors.OKCYAN}{who}{Bcolors.ENDC}")
        print(f"       {subject}")
        print(f"       {Bcolors.WARNING}{email['datetime_of_arrival']}{Bcolors.ENDC}")
        print()


def get_email_counts(username):
    """Get counts for inbox and sent folders."""
    if username is None:
        return {"inbox": 0, "sent": 0}

    conn = _get_db()
    inbox = conn.execute(
        "SELECT COUNT(*) FROM emails WHERE owner = ? AND folder = 'inbox'",
        (username,),
    ).fetchone()[0]
    sent = conn.execute(
        "SELECT COUNT(*) FROM emails WHERE owner = ? AND folder = 'sent'",
        (username,),
    ).fetchone()[0]
    conn.close()
    return {"inbox": inbox, "sent": sent}


def clear_inbox(username, serverHost):
    """Clear inbox on both server and locally."""
    if username is None:
        print(Bcolors.ERROR + "You need to login first" + Bcolors.ENDC)
        return
    if serverHost is None:
        print(Bcolors.ERROR + "You need to connect to a server first" + Bcolors.ENDC)
        return

    confirm = input(Bcolors.WARNING + "Are you sure you want to clear your inbox? (y/N): " + Bcolors.ENDC)
    if confirm.lower() != "y":
        print("Cancelled")
        return

    user_password = _get_user_password(username)

    response = requests.post(
        "http://" + serverHost + "/qumail/clear-inbox/",
        data={"username": username, "password": user_password},
    ).json()

    if response["Status"] == "Negative":
        print(Bcolors.ERROR + response["Message"] + Bcolors.ENDC)
        return

    conn = _get_db()
    conn.execute("DELETE FROM emails WHERE owner = ? AND folder = 'inbox'", (username,))
    conn.commit()
    conn.close()

    print(Bcolors.OKGREEN + "Inbox cleared successfully" + Bcolors.ENDC)


def clear_sent(username):
    """Clear sent folder locally."""
    if username is None:
        print(Bcolors.ERROR + "You need to login first" + Bcolors.ENDC)
        return

    confirm = input(Bcolors.WARNING + "Are you sure you want to clear sent emails? (y/N): " + Bcolors.ENDC)
    if confirm.lower() != "y":
        print("Cancelled")
        return

    conn = _get_db()
    conn.execute("DELETE FROM emails WHERE owner = ? AND folder = 'sent'", (username,))
    conn.commit()
    conn.close()

    print(Bcolors.OKGREEN + "Sent folder cleared" + Bcolors.ENDC)


def _save_sent_email(username, receiver, subject, body):
    """Save a sent email locally in plaintext."""
    conn = _get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """INSERT INTO emails (owner, sender, receiver, subject, body, datetime_of_arrival, encrypted, folder)
           VALUES (?, ?, ?, ?, ?, ?, 0, 'sent')""",
        (username, username, receiver, subject, body, now),
    )
    conn.commit()
    conn.close()


def _get_user_password(username):
    """Read user password from local JSON file."""
    parent_dir = os.path.expanduser("~")
    file_path = os.path.join(parent_dir, "qumail", f"{username}.json")
    with open(file_path, "r") as f:
        data = json.load(f)
        return data["Password"]
