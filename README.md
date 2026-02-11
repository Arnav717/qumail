# QuMail

A quantum-secure email client that uses **CRYSTALS-Kyber** (post-quantum key encapsulation) and **AES-256** encryption to protect emails against future quantum computer attacks.

---

## Tech Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| Client | Python (Linux CLI) | Terminal-based email client with encrypted compose/read |
| Server | Django + SQLite | REST API for user management and email storage |
| Encryption | CRYSTALS-Kyber | Quantum-resistant asymmetric key exchange (Kyber512) |
| Encryption | AES-256 | Symmetric encryption for message content |
| Local Storage | SQLite | Client-side email storage (inbox & sent) |
| Containerization | Docker | Server deployment |

---

## Run Locally

### Prerequisites

- Python 3.7+
- Linux (tested on Ubuntu/Debian)
- Docker (optional, for containerized server)

### 1. Clone & Install Dependencies

```bash
git clone https://github.com/your-repo/qumail.git
cd qumail
pip3 install -r requirements.txt
```

### 2. Run the Server

```bash
cd qumail-server/server
python3 manage.py migrate
python3 manage.py runserver 0.0.0.0:8000
```

### 3. Run the CLI Client

```bash
cd qumail-client
python3 main.py
```

---

## CLI Commands

### Connection & Authentication

| Command | Description |
|---------|-------------|
| `connect [host]` | Connect to an email server (e.g. `localhost:8000`) |
| `create-account` | Create a new account with Kyber keypair generation |
| `login [username]` | Login to an existing account on this device |
| `logout` | Logout from the current account |
| `whoami` | Show current user info and public key preview |

### Email

| Command | Description |
|---------|-------------|
| `compose` | Compose and send an encrypted email (step-by-step encryption flow) |
| `sync` | Fetch & decrypt new emails from the server |
| `inbox [count]` | List inbox emails (default: 10) |
| `sent [count]` | List sent emails (default: 10) |
| `read [num]` | Read an inbox email by number |
| `read [num] --sent` | Read a sent email by number |
| `search <query>` | Search emails by subject, body, or sender |

### Management

| Command | Description |
|---------|-------------|
| `clear-inbox` | Clear inbox on server and locally |
| `clear-sent` | Clear sent folder locally |
| `status` | Show connection & account status |

### Info

| Command | Description |
|---------|-------------|
| `kyber-info` | Display CRYSTALS-Kyber encryption details and parameters |
| `help` | Show available commands |
| `exit` | Exit the application |

---

## How Encryption Works

```
Sender                              Receiver
──────                              ────────
                 ┌──────────┐
  plaintext ───→ │ Kyber512 │ ───→ shared secret
                 │ Encaps.  │
                 └──────────┘
                      │
                 ┌──────────┐
  shared secret → │ AES-256  │ ───→ ciphertext ───→ server
                 └──────────┘
                                         │
                                    ┌──────────┐
                    private key ──→ │ Kyber512 │ ───→ shared secret
                                    │ Decaps.  │
                                    └──────────┘
                                         │
                                    ┌──────────┐
                    shared secret → │ AES-256  │ ───→ plaintext
                                    │ Decrypt  │
                                    └──────────┘
```

1. **Key Generation** — Each user gets a Kyber512 keypair at account creation
2. **Encapsulation** — Sender creates a shared secret using the receiver's public key
3. **AES Encryption** — Message is encrypted with AES-256 using the shared secret
4. **Transmission** — Only the ciphertext travels through the server
5. **Decapsulation** — Receiver recovers the shared secret with their private key
6. **Decryption** — Message is decrypted locally on the receiver's machine

---

## Data Storage

- **Server**: Stores encrypted emails, public keys, and hashed passwords (Django + SQLite)
- **Client**: Stores decrypted emails locally in `~/qumail/qumail_emails.db` (SQLite)
- **Keys**: Private keys and credentials stored in `~/qumail/<username>.json`
- **Private keys never leave your device** — all encryption/decryption happens client-side
