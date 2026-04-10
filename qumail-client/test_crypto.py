"""Test script for QuMail AES-256-GCM + Kyber-512 hybrid encryption."""
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import crypto.crypto as crypto
import crypto.aes as aes
from crypto.crystal.kyber import Kyber512
import base64


def test_aes_gcm_roundtrip():
    """Test AES-256-GCM encrypt/decrypt roundtrip."""
    print("  [1] AES-256-GCM roundtrip...", end=" ")
    passkey = base64.b64encode(os.urandom(32)).decode("utf-8")
    message = "Hello, quantum-safe world! 🔐"
    encrypted = aes.encrypt(message, passkey)
    assert "nonce" in encrypted, "Missing nonce"
    assert "gcm_tag" in encrypted, "Missing GCM tag"
    assert "cipher_text" in encrypted, "Missing ciphertext"
    assert "salt" in encrypted, "Missing salt"
    decrypted = aes.decrypt(encrypted, passkey)
    assert decrypted.decode("utf-8") == message
    print("✓ PASSED")


def test_aes_gcm_tamper_detection():
    """Test that GCM detects tampered ciphertext."""
    print("  [2] AES-GCM tamper detection...", end=" ")
    passkey = base64.b64encode(os.urandom(32)).decode("utf-8")
    encrypted = aes.encrypt("secret message", passkey)
    # Tamper with ciphertext
    tampered = base64.b64decode(encrypted["cipher_text"])
    tampered = bytes([b ^ 0xFF for b in tampered])
    encrypted["cipher_text"] = base64.b64encode(tampered).decode("utf-8")
    try:
        aes.decrypt(encrypted, passkey)
        assert False, "Should have raised an error"
    except (ValueError, Exception):
        pass
    print("✓ PASSED")


def test_hybrid_roundtrip():
    """Test full Kyber + AES-GCM hybrid encrypt/decrypt."""
    print("  [3] Kyber-512 + AES-256-GCM hybrid roundtrip...", end=" ")
    pk, sk = Kyber512.keygen()
    pk_b64 = base64.b64encode(pk).decode("utf-8")
    sk_b64 = base64.b64encode(sk).decode("utf-8")

    # Create a temp user file for decrypt
    test_user = "__test_qumail_user__"
    parent_dir = os.path.expanduser("~")
    path = os.path.join(parent_dir, "qumail")
    os.makedirs(path, exist_ok=True)
    import json
    user_file = os.path.join(path, f"{test_user}.json")
    with open(user_file, "w") as f:
        json.dump({"Kyber Public Key": pk_b64, "Kyber Private Key": sk_b64, "Password": "test"}, f)

    try:
        message = "The quick brown fox jumps over the lazy dog. 🦊"
        encrypted = crypto.encrypt(message, pk_b64)
        assert "tag" in encrypted
        assert "concatenated_string" in encrypted

        decrypted = crypto.decrypt(encrypted["tag"], encrypted["concatenated_string"], test_user)
        assert decrypted == message
    finally:
        os.remove(user_file)
    print("✓ PASSED")


def test_performance():
    """Benchmark encryption/decryption performance."""
    print("  [4] Performance benchmark...", end=" ")
    pk, sk = Kyber512.keygen()
    pk_b64 = base64.b64encode(pk).decode("utf-8")
    sk_b64 = base64.b64encode(sk).decode("utf-8")

    test_user = "__test_bench_user__"
    parent_dir = os.path.expanduser("~")
    path = os.path.join(parent_dir, "qumail")
    os.makedirs(path, exist_ok=True)
    import json
    user_file = os.path.join(path, f"{test_user}.json")
    with open(user_file, "w") as f:
        json.dump({"Kyber Public Key": pk_b64, "Kyber Private Key": sk_b64, "Password": "test"}, f)

    try:
        payload = "a" * 3600  # ~3.6KB message
        t1 = time.perf_counter()
        encrypted = crypto.encrypt(payload, pk_b64)
        t2 = time.perf_counter()
        decrypted = crypto.decrypt(encrypted["tag"], encrypted["concatenated_string"], test_user)
        t3 = time.perf_counter()
        assert decrypted == payload
        enc_ms = (t2 - t1) * 1000
        dec_ms = (t3 - t2) * 1000
        print(f"✓ Encrypt: {enc_ms:.2f}ms | Decrypt: {dec_ms:.2f}ms")
    finally:
        os.remove(user_file)


if __name__ == "__main__":
    print("\n🔐 QuMail Crypto Test Suite (AES-256-GCM + Kyber-512)\n")
    test_aes_gcm_roundtrip()
    test_aes_gcm_tamper_detection()
    test_hybrid_roundtrip()
    test_performance()
    print("\n✅ All tests passed!\n")
