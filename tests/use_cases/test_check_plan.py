from datetime import datetime, timedelta, timezone

from tests.fakes import FakeUserRepository
from use_cases.check_plan import CheckPlan


def test_trial_within_30_days_is_active(user_factory):
    user = user_factory(plan="trial", trial_started_at=datetime.now(timezone.utc) - timedelta(days=5))
    repo = FakeUserRepository({user.id: user})
    assert CheckPlan(repo).execute(user.id) == "active"


def test_trial_expired_is_blocked(user_factory):
    user = user_factory(plan="trial", trial_started_at=datetime.now(timezone.utc) - timedelta(days=31))
    repo = FakeUserRepository({user.id: user})
    assert CheckPlan(repo).execute(user.id) == "blocked"


def test_premium_active(user_factory):
    user = user_factory(plan="premium", plan_expires_at=datetime.now(timezone.utc) + timedelta(days=5))
    repo = FakeUserRepository({user.id: user})
    assert CheckPlan(repo).execute(user.id) == "active"


def test_premium_expired_is_blocked(user_factory):
    user = user_factory(plan="premium", plan_expires_at=datetime.now(timezone.utc) - timedelta(days=1))
    repo = FakeUserRepository({user.id: user})
    assert CheckPlan(repo).execute(user.id) == "blocked"


def test_free_plan_is_blocked(user_factory):
    user = user_factory(plan="free", trial_started_at=None, plan_expires_at=None)
    repo = FakeUserRepository({user.id: user})
    assert CheckPlan(repo).execute(user.id) == "blocked"
