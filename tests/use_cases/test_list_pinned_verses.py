from tests.fakes import FakePinnedVerseRepository
from use_cases.list_pinned_verses import ListPinnedVerses
from use_cases.pin_verse import PinVerse


def test_lists_only_current_user_pins():
    repo = FakePinnedVerseRepository()
    PinVerse(repo).execute("user-1", 1)
    PinVerse(repo).execute("user-1", 2)
    PinVerse(repo).execute("user-2", 3)

    result = ListPinnedVerses(repo).execute("user-1")

    assert {p.verse_id for p in result} == {1, 2}
