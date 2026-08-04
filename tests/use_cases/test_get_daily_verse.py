from tests.fakes import FakeUserRepository, FakeVerseRepository
from use_cases.get_daily_verse import GetDailyVerse


def test_returns_verse_matching_user_progress(verse_factory):
    verse = verse_factory(id=42, global_order=100)
    user_repo = FakeUserRepository()
    user_repo.set_current_verse("user-1", 42)
    verse_repo = FakeVerseRepository([verse])

    result = GetDailyVerse(verse_repo=verse_repo, user_repo=user_repo).execute("user-1")

    assert result is verse
