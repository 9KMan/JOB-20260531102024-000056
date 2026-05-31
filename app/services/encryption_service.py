from cryptography.fernet import Fernet
from app.config import settings


class EncryptionService:
    def __init__(self):
        if settings.MASTER_ENCRYPTION_KEY:
            self.fernet = Fernet(settings.MASTER_ENCRYPTION_KEY.encode())
        else:
            # Fallback for development - NOT for production
            self.fernet = Fernet(Fernet.generate_key())

    def encrypt(self, value: str) -> str:
        return self.fernet.encrypt(value.encode()).decode()

    def decrypt(self, encrypted: str) -> str:
        return self.fernet.decrypt(encrypted.encode()).decode()