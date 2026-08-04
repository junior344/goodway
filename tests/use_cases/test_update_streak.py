from datetime import datetime, timedelta, timezone

from tests.fakes import FakeUserRepository
from use_cases.update_streak import UpdateStreak


def test_first_read_starts_streak_at_1(user_factory):
    user = user_factory(current_streak=0, longest_streak=0, last_read_at=None)
    repo = FakeUserRepository({user.id: user})

    result = UpdateStreak(repo).execute(user.id)

    assert result == {"current": 1, "longest": 1}
    assert repo.update_streak_calls == [(user.id, 1, 1)]


def test_same_day_read_is_noop(user_factory):
    now = datetime.now(timezone.utc)
    user = user_factory(current_streak=3, longest_streak=5, last_read_at=now)
    repo = FakeUserRepository({user.id: user})

    result = UpdateStreak(repo).execute(user.id)

    assert result == {"current": 3, "longest": 5}
    assert repo.update_streak_calls == []


def test_consecutive_day_increments_streak(user_factory):
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    user = user_factory(current_streak=3, longest_streak=5, last_read_at=yesterday)
    repo = FakeUserRepository({user.id: user})

    result = UpdateStreak(repo).execute(user.id)

    assert result == {"current": 4, "longest": 5}


def test_gap_resets_streak(user_factory):
    three_days_ago = datetime.now(timezone.utc) - timedelta(days=3)
    user = user_factory(current_streak=10, longest_streak=10, last_read_at=three_days_ago)
    repo = FakeUserRepository({user.id: user})

    result = UpdateStreak(repo).execute(user.id)

    assert result == {"current": 1, "longest": 10}


def test_new_streak_beats_previous_record(user_factory):
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    user = user_factory(current_streak=9, longest_streak=9, last_read_at=yesterday)
    repo = FakeUserRepository({user.id: user})

    result = UpdateStreak(repo).execute(user.id)

    assert result == {"current": 10, "longest": 10}
