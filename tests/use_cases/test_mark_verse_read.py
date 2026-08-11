from datetime import datetime, timedelta, timezone

from tests.fakes import FakeUserRepository, FakeVerseRepository
from use_cases.mark_verse_read import MarkVerseRead


def _verse(global_order, verse_factory):
    return verse_factory(id=global_order, number=global_order, global_order=global_order)


def test_advances_progress_and_updates_streak(user_factory, verse_factory):
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    user = user_factory(current_streak=3, longest_streak=5, last_read_at=yesterday)
    v1 = _verse(1, verse_factory)
    v2 = _verse(2, verse_factory)

    user_repo = FakeUserRepository({user.id: user})
    user_repo.set_current_verse(user.id, v1.id)
    verse_repo = FakeVerseRepository([v1, v2])

    result = MarkVerseRead(user_repo=user_repo, verse_repo=verse_repo).execute(user.id)

    assert result["next_global_order"] == 2
    assert result["streak"] == {"current": 4, "longest": 5}
    assert result["verse"] == v2
    assert user_repo.get_current_verse_id(user.id) == v2.id
