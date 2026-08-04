from datetime import datetime, timezone

from tests.fakes import FakeUserRepository
from use_cases.get_streak import GetStreak


def test_returns_streak_from_user(user_factory):
    now = datetime.now(timezone.utc)
    user = user_factory(current_streak=7, longest_streak=10, last_read_at=now)
    repo = FakeUserRepository({user.id: user})

    result = GetStreak(user_repo=repo).execute(user.id)

    assert result.current == 7
    assert result.longest == 10
    assert result.last_read_at == now
