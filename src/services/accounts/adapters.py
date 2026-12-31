from allauth.mfa.adapter import DefaultMFAAdapter

from src.core.bll import get_or_create_application
from src.core.encryption import decrypt, encrypt


class MFAAdapter(DefaultMFAAdapter):
    """Two-factor secrets are encrypted in the database, and authenticator apps show the site name."""

    def get_totp_issuer(self):
        return get_or_create_application().name

    def encrypt(self, text):
        return encrypt(text)

    def decrypt(self, encrypted_text):
        return decrypt(encrypted_text)
