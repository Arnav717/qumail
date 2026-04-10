
# 02 - QuMail System Architecture

This document details the high-level architecture of QuMail, including the encryption protocol and the client-server interaction model.

## 1. High-Level Architecture
QuMail follows a standard **Client-Server** model where the client handles all encryption/decryption locally, and the server acts as an untrusted relay for encrypted messages.

### Components

1.  **Client (Python CLI)**:
    -   **Core Logic (`user_email.py`)**: Handles user commands, database interactions (`sqlite3`), and API calls (`requests`).
    -   **Crypto Engine (`crypto/`)**: Implements **CRYSTALS-Kyber** (KEM) and **AES-256** (Symmetric Encryption).
    -   **Storage**:
        -   `qumail_emails.db`: Stores decrypted emails locally.
        -   `~/.qumail/username.json`: Stores user's Kyber keys (Private/Public) and authentication token.

2.  **Server (Django)**:
    -   **API Endpoints**:
        -   `/qumail/post-email/`: Store encrypted message for recipient.
        -   `/qumail/get-inbox/`: Retrieve encrypted messages for user.
        -   `/qumail/get-public-key/`: Fetch recipient's public key.
    -   **Database**: Stores encrypted messages until retrieved. No plaintext.

## 2. Encryption Workflow (Hybrid Cryptosystem)

QuMail uses a hybrid encryption scheme:
1.  **Asymmetric (KEM)**: **CRYSTALS-Kyber-512** establishes a shared secret between sender and receiver.
2.  **Symmetric**: **AES-256** uses that shared secret to encrypt the actual message content.

### Message Sending Flow

```mermaid
sequenceDiagram
    participant S as Sender (Client)
    participant Server as QuMail Server
    participant R as Receiver (Client)

    Note over S: 1. User types message M
    S->>Server: GET /get-public-key/?username=Receiver
    Server-->>S: Receiver's Kyber Public Key (pk_R)

    Note over S: 2. Generate random M (32 bytes)
    Note over S: 3. Encapsulate M with pk_R -> Shared Key (K), Ciphertext (C1)
    Note over S: 4. Derive AES Key from K (KDF)
    Note over S: 5. Encrypt M with AES Key -> Ciphertext (C2)

    S->>Server: POST /post-email/ { "subject": C1+Tag, "body": C2+Tag }
    Server-->>S: 200 OK (Stored)

    Note over R: Receiver periodically checks inbox...
    R->>Server: GET /get-inbox/?username=Receiver
    Server-->>R: List of encrypted emails ({ "subject": C1..., "body": C2... })

    Note over R: 6. Decapsulate C1 using Private Key (sk_R) -> Shared Key (K)
    Note over R: 7. Derive AES Key from K
    Note over R: 8. Decrypt C2 -> Plaintext M
```

## 3. Data Storage Model

### Detailed Storage Breakdown

| Data Type | Location | Format | Security Level |
| :--- | :--- | :--- | :--- |
| **Private Key** | Client (`~/.qumail/user.json`) | JSON (Base64) | **Critical** (Currently plaintext on disk) |
| **Public Key** | Server DB & Client Cache | JSON (Base64) | Public |
| **Email Body** | Server DB | Encrypted (AES-256) | Secure (Assuming AES-256 is strong) |
| **Email Body** | Client DB (`qumail_emails.db`) | **Plaintext** | **Vulnerable if device stolen** |
| **Metadata** | Server DB | Plaintext (Sender, Receiver, Timestamp) | Visible to Server Admin |

### Database Schema (Client-Side SQLite)

```mermaid
erDiagram
    EMAILS {
        INTEGER id PK
        TEXT owner
        TEXT sender
        TEXT receiver
        TEXT subject
        TEXT body
        TEXT datetime_of_arrival
        INTEGER encrypted "0=Plaintext"
        TEXT folder "inbox/sent"
    }
```

## 4. Key Exchange Mechanism

The core innovation is the use of **CRYSTALS-Kyber**, a lattice-based Key Encapsulation Mechanism (KEM) resistant to quantum computer attacks.

-   **KeyGen**: Generates `(pk, sk)`. `pk` is published to the server.
-   **Encaps(pk)**: Returns `(ciphertext, shared_secret)`. Sender sends `ciphertext`.
-   **Decaps(sk, ciphertext)**: Returns `shared_secret`. Receiver uses `sk`.

Both parties then derive the same AES key from `shared_secret` to encrypt/decrypt the payload.
