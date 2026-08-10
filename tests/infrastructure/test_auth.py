from datetime import timedelta

import pytest
from fastapi import HTTPException

from infrastructure.auth import decode_supabase_jwt, get_current_token_payload, get_current_user_id
from tests.jwt_test_utils import make_token


def test_decode_valid_token():
    payload = decode_supabase_jwt(make_token())
    assert payload["sub"] == "user-1"


def test_decode_rejects_bad_signature():
    token = make_token(bad_signature=True)
    with pytest.raises(HTTPException) as exc_info:
        decode_supabase_jwt(token)
    assert exc_info.value.status_code == 401


def test_decode_rejects_expired_token():
    token = make_token(exp_delta=timedelta(hours=-1))
    with pytest.raises(HTTPException) as exc_info:
        decode_supabase_jwt(token)
    assert exc_info.value.status_code == 401


def test_get_current_token_payload_rejects_missing_bearer_scheme():
    with pytest.raises(HTTPException) as exc_info:
        get_current_token_payload(authorization=make_token())
    assert exc_info.value.status_code == 401


def test_get_current_token_payload_accepts_bearer_header():
    payload = get_current_token_payload(authorization=f"Bearer {make_token()}")
    assert payload["sub"] == "user-1"


def test_get_current_user_id_returns_sub():
    assert get_current_user_id(payload={"sub": "user-1"}) == "user-1"


def test_get_current_user_id_rejects_missing_sub():
    with pytest.raises(HTTPException) as exc_info:
        get_current_user_id(payload={})
    assert exc_info.value.status_code == 401
