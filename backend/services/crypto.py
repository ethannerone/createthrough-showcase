from cryptography.fernet import Fernet
from config import settings


def encrypt(value: str) -> str:
    """Encrypt a plaintext string. Returns base64 ciphertext."""
    f = Fernet(settings.encryption_key.encode())
    return f.encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    """Decrypt a Fernet-encrypted string. Returns plaintext."""
    f = Fernet(settings.encryption_key.encode())
    return f.decrypt(value.encode()).decode()
