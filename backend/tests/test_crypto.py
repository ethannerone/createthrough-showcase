import pytest
from unittest.mock import patch


def test_encrypt_decrypt_roundtrip():
    with patch("services.crypto.settings") as m:
        from cryptography.fernet import Fernet
        m.encryption_key = Fernet.generate_key().decode()
        import importlib
        import services.crypto as crypto_mod
        importlib.reload(crypto_mod)
        encrypted = crypto_mod.encrypt("my-secret-token")
        assert encrypted != "my-secret-token"
        assert crypto_mod.decrypt(encrypted) == "my-secret-token"


def test_oauth_state_roundtrip():
    with patch("services.oauth_state.settings") as m:
        m.jwt_secret = "test-secret-key-for-hmac-signing-state"
        import importlib
        import services.oauth_state as state_mod
        importlib.reload(state_mod)
        state = state_mod.create_state("user-123")
        assert state_mod.verify_state(state) == "user-123"


def test_oauth_state_tampered_raises():
    with patch("services.oauth_state.settings") as m:
        m.jwt_secret = "test-secret-key-for-hmac-signing-state"
        import importlib
        import services.oauth_state as state_mod
        importlib.reload(state_mod)
        state = state_mod.create_state("user-123")
        tampered = state[:-5] + "XXXXX"
        with pytest.raises(ValueError, match="Invalid"):
            state_mod.verify_state(tampered)


def test_oauth_state_expired_raises():
    with patch("services.oauth_state.settings") as m:
        m.jwt_secret = "test-secret-key-for-hmac-signing-state"
        import importlib
        import services.oauth_state as state_mod
        importlib.reload(state_mod)
        state = state_mod.create_state("user-123")
        with pytest.raises(ValueError, match="expired"):
            state_mod.verify_state(state, max_age=0)
