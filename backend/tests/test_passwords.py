from app.services.passwords import hash_password, verify_password


def test_password_is_hashed_with_argon2_and_verifies() -> None:
    encoded = hash_password("local-test-password")

    assert encoded.startswith("$argon2")
    assert verify_password("local-test-password", encoded) is True
    assert verify_password("wrong", encoded) is False

