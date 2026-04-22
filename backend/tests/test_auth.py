import hmac
import hashlib
from app.utils.security import hash_password, verify_password, create_access_token, decode_access_token, create_refresh_token
from app.services.subscription_service import verify_webhook_signature


def test_hash_and_verify_password():
    hashed = hash_password("TestPass123!")
    assert verify_password("TestPass123!", hashed)
    assert not verify_password("WrongPass", hashed)


def test_hash_produces_different_hashes():
    h1 = hash_password("same")
    h2 = hash_password("same")
    assert h1 != h2  # bcrypt salt


def test_create_and_decode_access_token():
    token = create_access_token("user-123", "test@example.com", "plus")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "user-123"
    assert payload["email"] == "test@example.com"
    assert payload["tier"] == "plus"
    assert payload["type"] == "access"


def test_decode_invalid_token():
    assert decode_access_token("garbage.token.here") is None


def test_refresh_token_is_uuid():
    token = create_refresh_token()
    assert len(token) == 36  # UUID format
    assert "-" in token


def test_webhook_signature_valid():
    body = b'{"event": "subscription.activated"}'
    secret = "test-secret"
    sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    # Temporarily set the secret
    import app.services.subscription_service as svc
    original = svc.RAZORPAY_WEBHOOK_SECRET
    svc.RAZORPAY_WEBHOOK_SECRET = secret
    assert verify_webhook_signature(body, sig) is True
    svc.RAZORPAY_WEBHOOK_SECRET = original


def test_webhook_signature_invalid():
    body = b'{"event": "test"}'
    import app.services.subscription_service as svc
    original = svc.RAZORPAY_WEBHOOK_SECRET
    svc.RAZORPAY_WEBHOOK_SECRET = "secret"
    assert verify_webhook_signature(body, "wrong-signature") is False
    svc.RAZORPAY_WEBHOOK_SECRET = original
