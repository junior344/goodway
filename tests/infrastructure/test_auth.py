from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException

from infrastructure.auth import decode_supabase_jwt, get_current_token_payload, get_current_user_id
from infrastructure.settings import settings


def _token(payload_overrides=None, secret=None, exp_delta=timedelta(hours=1)):
    payload = {
        "sub": "user-1",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + exp_delta,
    }
    payload.update(payload_overrides or {})
    return jwt.encode(payload, secret or settings.supabase_jwt_secret, algorithm="HS256")


def test_decode_valid_token():
    payload = decode_supabase_jwt(_token())
    assert payload["sub"] == "user-1"


def test_decode_rejects_bad_signature():
    token = _token(secret="wrong-secret")
    with pytest.raises(HTTPException) as exc_info:
        decode_supabase_jwt(token)
    assert exc_info.value.status_code == 401


def test_decode_rejects_expired_token():
    token = _token(exp_delta=timedelta(hours=-1))
    with pytest.raises(HTTPException) as exc_info:
        decode_supabase_jwt(token)
    assert exc_info.value.status_code == 401


def test_get_current_token_payload_rejects_missing_bearer_scheme():
    with pytest.raises(HTTPException) as exc_info:
        get_current_token_payload(authorization=_token())
    assert exc_info.value.status_code == 401


def test_get_current_token_payload_accepts_bearer_header():
    payload = get_current_token_payload(authorization=f"Bearer {_token()}")
    assert payload["sub"] == "user-1"


def test_get_current_user_id_returns_sub():
    assert get_current_user_id(payload={"sub": "user-1"}) == "user-1"


def test_get_current_user_id_rejects_missing_sub():
    with pytest.raises(HTTPException) as exc_info:
        get_current_user_id(payload={})
    assert exc_info.value.status_code == 401
