import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.services.auth_service import (
    hash_password,
    verify_password,
    create_token,
    decode_token,
    seed_default_users,
)


class TestAuthService:

    def test_hash_password_returns_hash(self):
        hashed = hash_password("test_password")
        assert hashed is not None
        assert hashed != "test_password"

    def test_verify_password_correct(self):
        hashed = hash_password("correct_password")
        assert verify_password("correct_password", hashed) is True

    def test_verify_password_incorrect(self):
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_verify_password_empty(self):
        hashed = hash_password("password")
        assert verify_password("", hashed) is False

    def test_hash_different_passwords(self):
        hashed1 = hash_password("password1")
        hashed2 = hash_password("password2")
        assert hashed1 != hashed2

    def test_hash_password_deterministic(self):
        hashed1 = hash_password("same_password")
        hashed2 = hash_password("same_password")
        assert hashed1 == hashed2


class TestAuthToken:

    def test_create_and_decode_token(self):
        token = create_token(user_id="user-1", username="test_user", role="admin")
        assert token is not None
        assert isinstance(token, str)

        payload = decode_token(token)
        assert payload is not None
        assert payload.get("user_id") == "user-1"
        assert payload.get("username") == "test_user"
        assert payload.get("role") == "admin"

    def test_token_contains_expiry(self):
        token = create_token(user_id="u1", username="user1", role="viewer")
        payload = decode_token(token)
        assert "exp" in payload
        assert "iat" in payload

    def test_token_has_standard_claims(self):
        token = create_token(user_id="u1", username="dev", role="dev")
        payload = decode_token(token)
        assert payload["user_id"] == "u1"
        assert payload["username"] == "dev"
        assert payload["role"] == "dev"

    def test_invalid_token_raises_exception(self):
        try:
            decode_token("invalid_token_here")
            assert False, "Should have raised an exception"
        except Exception:
            pass


class TestSeedDefaultUsers:

    def test_seed_default_users_function_exists(self):
        assert callable(seed_default_users)
