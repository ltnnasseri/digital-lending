"""
Unit tests for app.core.security — JWT creation/decoding, password hashing.
No external dependencies required.
"""
import time

import pytest
from jose import JWTError

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.mark.unit
class TestPasswordHashing:
    def test_hash_is_not_plain_text(self):
        pwd = "MySecret@123"
        hashed = hash_password(pwd)
        assert hashed != pwd

    def test_verify_correct_password(self):
        pwd = "MySecret@123"
        assert verify_password(pwd, hash_password(pwd)) is True

    def test_verify_wrong_password(self):
        assert verify_password("wrong", hash_password("MySecret@123")) is False

    def test_hashes_are_unique(self):
        """bcrypt salts ensure two hashes of same password differ."""
        hashed1 = hash_password("Same@1234")
        hashed2 = hash_password("Same@1234")
        assert hashed1 != hashed2

    def test_verify_empty_password_fails(self):
        assert verify_password("", hash_password("MySecret@123")) is False


@pytest.mark.unit
class TestJWT:
    def test_create_and_decode_token(self):
        token = create_access_token(subject="user-uuid-123", role="applicant")
        payload = decode_access_token(token)
        assert payload["sub"] == "user-uuid-123"
        assert payload["role"] == "applicant"

    def test_token_contains_expiry(self):
        token = create_access_token(subject="user-123", role="officer")
        payload = decode_access_token(token)
        assert "exp" in payload
        assert payload["exp"] > time.time()

    def test_token_contains_issued_at(self):
        token = create_access_token(subject="user-123", role="admin")
        payload = decode_access_token(token)
        assert "iat" in payload

    def test_tampered_token_raises(self):
        token = create_access_token(subject="user-123", role="applicant")
        tampered = token[:-5] + "XXXXX"
        with pytest.raises(JWTError):
            decode_access_token(tampered)

    def test_invalid_token_raises(self):
        with pytest.raises(JWTError):
            decode_access_token("not.a.valid.token")

    def test_default_role_is_applicant(self):
        token = create_access_token(subject="user-123")
        payload = decode_access_token(token)
        assert payload["role"] == "applicant"

    def test_different_subjects_produce_different_tokens(self):
        t1 = create_access_token(subject="user-1")
        t2 = create_access_token(subject="user-2")
        assert t1 != t2
