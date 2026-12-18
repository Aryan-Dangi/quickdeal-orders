"""Password hashing (B8): salted PBKDF2-HMAC-SHA256 from hashlib. Passwords are never stored or logged."""
from __future__ import annotations

import hashlib
import hmac
import secrets

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 600_000
SALT_BYTES = 16
MIN_PASSWORD_LENGTH = 8


def hash_password(password: str, *, iterations: int = ITERATIONS, salt: bytes | None = None) -> str:
    """Return 'pbkdf2_sha256$<iterations>$<salt hex>$<hash hex>'. A new random salt per call."""
    if salt is None:
        salt = secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Recompute with the stored salt/iterations and compare in constant time."""
    try:
        algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")
        if algorithm != ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                     bytes.fromhex(salt_hex), int(iterations))
    except (ValueError, AttributeError):
        return False  # locked account ('!') or malformed hash
    return hmac.compare_digest(digest.hex(), digest_hex)


# Used when the username does not exist, so a wrong username costs the same time as a wrong password.
DUMMY_HASH = hash_password("not-a-real-password", iterations=ITERATIONS, salt=b"\x00" * SALT_BYTES)
