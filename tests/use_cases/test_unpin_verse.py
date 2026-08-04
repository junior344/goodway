from tests.fakes import FakePinnedVerseRepository
from use_cases.pin_verse import PinVerse
from use_cases.unpin_verse import UnpinVerse


def test_unpin_removes_pin():
    repo = FakePinnedVerseRepository()
    PinVerse(repo).execute("user-1", 42)

    UnpinVerse(repo).execute("user-1", 42)

    assert repo.list_by_user("user-1") == []


def test_unpin_missing_pin_is_noop():
    repo = FakePinnedVerseRepository()

    UnpinVerse(repo).execute("user-1", 42)

    assert repo.list_by_user("user-1") == []
