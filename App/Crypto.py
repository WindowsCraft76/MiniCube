import base64
import os
import secrets
import keyring
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from Config import SALT_FILE, SECRET_FILE, KEYRING_SERVICE, KEYRING_USERNAME

_FERNET: Fernet | None = None


def _write_private_file(path, data: bytes):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _keyring_get() -> str | None:
    try:
        return keyring.get_password(KEYRING_SERVICE, KEYRING_USERNAME)
    except Exception:
        return None


def _keyring_set(secret_hex: str) -> bool:
    try:
        keyring.set_password(KEYRING_SERVICE, KEYRING_USERNAME, secret_hex)
        return True
    except Exception:
        return False


def _get_or_create_secret() -> bytes:
    secret_hex = _keyring_get()
    if secret_hex is not None:
        return bytes.fromhex(secret_hex)

    if SECRET_FILE.exists():
        return bytes.fromhex(SECRET_FILE.read_text().strip())

    secret_hex = secrets.token_bytes(32).hex()
    if not _keyring_set(secret_hex):
        _write_private_file(SECRET_FILE, secret_hex.encode())
    return bytes.fromhex(secret_hex)


def _get_or_create_salt() -> bytes:
    if SALT_FILE.exists():
        return SALT_FILE.read_bytes()
    salt = secrets.token_bytes(16)
    _write_private_file(SALT_FILE, salt)
    return salt


def _derive_fernet_key() -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=_get_or_create_salt(),
        iterations=600_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(_get_or_create_secret()))


def _get_fernet() -> Fernet:
    global _FERNET
    if _FERNET is None:
        _FERNET = Fernet(_derive_fernet_key())
    return _FERNET


def encode_data(data: str) -> bytes:
    return _get_fernet().encrypt(data.encode("utf-8"))


def decode_data(data: bytes) -> str:
    return _get_fernet().decrypt(data).decode("utf-8")