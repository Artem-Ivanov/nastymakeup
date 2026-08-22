from pwdlib import PasswordHash

_password_hash = PasswordHash.recommended()
_dummy_hash = _password_hash.hash("dummy-password-used-only-for-timing")


def hash_password(plain: str) -> str:
    return _password_hash.hash(plain)


def verify_password(plain: str, encoded: str) -> bool:
    return _password_hash.verify(plain, encoded)


def verify_dummy_password(plain: str) -> None:
    _password_hash.verify(plain, _dummy_hash)


class PasswordService:
    def hash(self, plain: str) -> str:
        return hash_password(plain)

    def verify(self, plain: str, encoded: str) -> bool:
        return verify_password(plain, encoded)

    def verify_dummy(self, plain: str) -> None:
        verify_dummy_password(plain)
