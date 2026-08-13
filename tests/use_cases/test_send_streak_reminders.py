from datetime import datetime, timedelta, timezone

import pytest

from tests.fakes import FakePushNotifier, FakeUserRepository
from use_cases.send_streak_reminders import SendStreakReminders


def test_sends_only_to_users_without_todays_read(user_factory):
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    already_read = user_factory(id="u1", push_token="tok-1", last_read_at=datetime.now(timezone.utc))
    not_read_yet = user_factory(id="u2", push_token="tok-2", last_read_at=yesterday)
    never_read = user_factory(id="u3", push_token="tok-3", last_read_at=None)
    no_token = user_factory(id="u4", push_token=None, last_read_at=yesterday)

    repo = FakeUserRepository({u.id: u for u in [already_read, not_read_yet, never_read, no_token]})
    notifier = FakePushNotifier()

    sent = SendStreakReminders(repo, notifier).execute("morning")

    assert sent == 2
    sent_tokens = {call[0] for call in notifier.calls}
    assert sent_tokens == {"tok-2", "tok-3"}


def test_message_mentions_streak_count_when_active(user_factory):
    user = user_factory(id="u1", push_token="tok-1", current_streak=7, last_read_at=None)
    repo = FakeUserRepository({user.id: user})
    notifier = FakePushNotifier()

    SendStreakReminders(repo, notifier).execute("last_call")

    _, title, _ = notifier.calls[0]
    assert "7" in title


def test_message_is_neutral_when_streak_is_zero(user_factory):
    user = user_factory(id="u1", push_token="tok-1", current_streak=0, last_read_at=None)
    repo = FakeUserRepository({user.id: user})
    notifier = FakePushNotifier()

    SendStreakReminders(repo, notifier).execute("morning")

    _, title, _ = notifier.calls[0]
    assert "série" not in title.lower()


def test_clears_token_when_device_no_longer_registered(user_factory):
    user = user_factory(id="u1", push_token="stale-token", last_read_at=None)
    repo = FakeUserRepository({user.id: user})
    notifier = FakePushNotifier(invalid_tokens=["stale-token"])

    sent = SendStreakReminders(repo, notifier).execute("evening")

    assert sent == 0
    assert repo.get_by_id("u1").push_token is None


def test_rejects_unknown_variant(user_factory):
    repo = FakeUserRepository()
    notifier = FakePushNotifier()

    with pytest.raises(ValueError):
        SendStreakReminders(repo, notifier).execute("noon")
