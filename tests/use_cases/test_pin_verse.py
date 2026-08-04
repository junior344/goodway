from tests.fakes import FakePinnedVerseRepository
from use_cases.pin_verse import PinVerse


def test_pin_returns_pinned_verse():
    repo = FakePinnedVerseRepository()

    result = PinVerse(repo).execute("user-1", 42)

    assert result.user_id == "user-1"
    assert result.verse_id == 42


def test_pin_is_idempotent():
    repo = FakePinnedVerseRepository()

    first = PinVerse(repo).execute("user-1", 42)
    second = PinVerse(repo).execute("user-1", 42)

    assert first.id == second.id
    assert len(repo.list_by_user("user-1")) == 1
