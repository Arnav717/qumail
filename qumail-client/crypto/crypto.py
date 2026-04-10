import hashlib
import crypto.aes as aes
from crypto.crystal.kyber import Kyber512
import json
import base64
import os


def encrypt(message, reciever_kyber_public_key):
    """Encrypt a message using Kyber-512 (KEM) + AES-256-GCM hybrid encryption."""
    # Step 1: Kyber encapsulation — generate shared secret
    reciever_kyber_public_key = base64.b64decode(reciever_kyber_public_key)
    encrypted_aes_shared_passkey, aes_shared_passkey = Kyber512.enc(
        reciever_kyber_public_key
    )

    # Step 2: AES-256-GCM encryption using shared secret as passkey
    aes_shared_passkey = str(base64.b64encode(aes_shared_passkey), encoding="utf-8")
    encrypted_data = aes.encrypt(message, aes_shared_passkey)

    # Step 3: Build concatenated payload with all crypto artifacts
    concetanated_string = json.dumps(
        {
            "salt": encrypted_data["salt"],
            "nonce": encrypted_data["nonce"],
            "gcm_tag": encrypted_data["gcm_tag"],
            "cipher_text": encrypted_data["cipher_text"],
            "encrypted_passkey": str(
                base64.b64encode(encrypted_aes_shared_passkey), encoding="utf-8"
            ),
        }
    )

    # Step 4: Generate SHA-256 integrity tag
    tag = hashlib.sha256(concetanated_string.encode()).hexdigest()
    return {"tag": tag, "concatenated_string": concetanated_string}


def decrypt(tag, concetanated_string, username):
    """Decrypt a message using Kyber-512 decapsulation + AES-256-GCM decryption."""
    # Step 1: Verify SHA-256 integrity tag
    gen_tag = hashlib.sha256(concetanated_string.encode()).hexdigest()
    assert tag == gen_tag, "Integrity check failed: message may have been tampered with"

    enc_data = json.loads(concetanated_string)
    cipher_text = enc_data["cipher_text"]
    encrypted_passkey = enc_data["encrypted_passkey"]
    salt = enc_data["salt"]
    nonce = enc_data["nonce"]
    gcm_tag = enc_data["gcm_tag"]

    # Step 2: Load receiver's private key
    reciever_private_key = ""
    parent_dir = os.path.expanduser("~")
    path = os.path.join(parent_dir, "qumail/")

    with open(path + f"{username}.json", "r") as f:
        data = json.load(f)
        reciever_private_key = data["Kyber Private Key"]

    # Step 3: Kyber decapsulation — recover shared secret
    passkey = Kyber512.dec(
        base64.b64decode(encrypted_passkey), base64.b64decode(reciever_private_key)
    )

    # Step 4: AES-256-GCM decryption with integrity verification
    decrypted_cipher = aes.decrypt(
        {
            "salt": salt,
            "nonce": nonce,
            "gcm_tag": gcm_tag,
            "cipher_text": cipher_text,
        },
        str(base64.b64encode(passkey), encoding="utf-8"),
    )

    return str(decrypted_cipher, encoding="utf-8")
