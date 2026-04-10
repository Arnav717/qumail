import base64
from Crypto.Cipher import AES
import hashlib
import os


def encrypt(plain_text, passkey):
    """Encrypt plaintext using AES-256-GCM (authenticated encryption)."""
    salt = os.urandom(AES.block_size)
    private_key = hashlib.scrypt(
        passkey.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32
    )
    cipher = AES.new(private_key, AES.MODE_GCM)
    ciphertext, gcm_tag = cipher.encrypt_and_digest(plain_text.encode("UTF-8"))

    return {
        "cipher_text": base64.b64encode(ciphertext).decode("utf-8"),
        "salt": base64.b64encode(salt).decode("utf-8"),
        "nonce": base64.b64encode(cipher.nonce).decode("utf-8"),
        "gcm_tag": base64.b64encode(gcm_tag).decode("utf-8"),
    }


def decrypt(enc_dict, passkey):
    """Decrypt ciphertext using AES-256-GCM with integrity verification."""
    salt = base64.b64decode(enc_dict["salt"])
    enc = base64.b64decode(enc_dict["cipher_text"])
    nonce = base64.b64decode(enc_dict["nonce"])
    gcm_tag = base64.b64decode(enc_dict["gcm_tag"])

    private_key = hashlib.scrypt(
        passkey.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32
    )

    cipher = AES.new(private_key, AES.MODE_GCM, nonce=nonce)
    decrypted = cipher.decrypt_and_verify(enc, gcm_tag)

    return decrypted
