from tests.fakes import FakeUserRepository, FakeVerseRepository
from use_cases.advance_progress import TOTAL_VERSES, AdvanceProgress


def _verse(global_order, verse_factory):
    return verse_factory(id=global_order, number=global_order, global_order=global_order)


def test_advances_to_next_verse(verse_factory):
    v1 = _verse(1, verse_factory)
    v2 = _verse(2, verse_factory)
    user_repo = FakeUserRepository()
    user_repo.set_current_verse("user-1", v1.id)
    verse_repo = FakeVerseRepository([v1, v2])

    next_verse = AdvanceProgress(user_repo=user_repo, verse_repo=verse_repo).execute("user-1")

    assert next_verse.global_order == 2
    assert user_repo.get_current_verse_id("user-1") == v2.id


def test_caps_at_total_verses(verse_factory):
    last = _verse(TOTAL_VERSES, verse_factory)
    user_repo = FakeUserRepository()
    user_repo.set_current_verse("user-1", last.id)
    verse_repo = FakeVerseRepository([last])

    next_verse = AdvanceProgress(user_repo=user_repo, verse_repo=verse_repo).execute("user-1")

    assert next_verse.global_order == TOTAL_VERSES
    assert user_repo.get_current_verse_id("user-1") == last.id
