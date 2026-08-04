from datetime import datetime, timedelta, timezone

from tests.fakes import FakeUserRepository
from use_cases.get_user_profile import GetUserProfile


def test_returns_user_fields_and_active_plan_status(user_factory):
    user = user_factory(
        plan="trial",
        trial_started_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    repo = FakeUserRepository({user.id: user})

    result = GetUserProfile(user_repo=repo).execute(user.id)

    assert result["id"] == user.id
    assert result["email"] == user.email
    assert result["plan_status"] == "active"


def test_returns_blocked_plan_status_when_trial_expired(user_factory):
    user = user_factory(
        plan="trial",
        trial_started_at=datetime.now(timezone.utc) - timedelta(days=31),
    )
    repo = FakeUserRepository({user.id: user})

    result = GetUserProfile(user_repo=repo).execute(user.id)

    assert result["plan_status"] == "blocked"
