
import hashlib
import os


def hash_password(password):
    salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100000
    )

    return salt.hex() + "$" + password_hash.hex()


def verify_password(password, stored_hash):
    try:
        salt_hex, original_hash = stored_hash.split("$")

        salt = bytes.fromhex(salt_hex)

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            100000
        )

        return new_hash.hex() == original_hash

    except (ValueError, TypeError):
        return False
