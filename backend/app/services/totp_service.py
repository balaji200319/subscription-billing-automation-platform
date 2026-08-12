try:
    import pyotp
except Exception:
    pyotp = None

class TOTPService:
    def generate_secret(self) -> str:
        if pyotp is None:
            raise RuntimeError('pyotp not installed')
        return pyotp.random_base32()

    def get_provisioning_uri(self, secret: str, name: str, issuer: str = 'MyCompany') -> str:
        if pyotp is None:
            raise RuntimeError('pyotp not installed')
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(name, issuer_name=issuer)

    def verify(self, secret: str, token: str) -> bool:
        if pyotp is None:
            raise RuntimeError('pyotp not installed')
        totp = pyotp.TOTP(secret)
        return totp.verify(token)
