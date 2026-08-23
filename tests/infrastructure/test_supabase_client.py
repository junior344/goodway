from unittest.mock import MagicMock

import pytest
from postgrest.exceptions import APIError

from infrastructure.supabase_client import execute_with_retry


def _pgrst303() -> APIError:
    return APIError({"message": "JWT issued at future", "code": "PGRST303", "hint": None, "details": None})


def test_execute_with_retry_succeeds_after_transient_pgrst303(monkeypatch):
    monkeypatch.setattr("infrastructure.supabase_client.time.sleep", lambda _: None)
    query_fn = MagicMock(side_effect=[_pgrst303(), _pgrst303(), "ok"])

    result = execute_with_retry(query_fn, retries=2, delay_seconds=0)

    assert result == "ok"
    assert query_fn.call_count == 3


def test_execute_with_retry_raises_after_exhausting_retries(monkeypatch):
    monkeypatch.setattr("infrastructure.supabase_client.time.sleep", lambda _: None)
    query_fn = MagicMock(side_effect=[_pgrst303(), _pgrst303()])

    with pytest.raises(APIError):
        execute_with_retry(query_fn, retries=1, delay_seconds=0)

    assert query_fn.call_count == 2


def test_execute_with_retry_does_not_retry_other_errors():
    other_error = APIError({"message": "nope", "code": "PGRST999", "hint": None, "details": None})
    query_fn = MagicMock(side_effect=other_error)

    with pytest.raises(APIError):
        execute_with_retry(query_fn, retries=2, delay_seconds=0)

    assert query_fn.call_count == 1
