from tests.fakes import FakeBookRepository, FakeUserRepository
from use_cases.start_onboarding import StartOnboarding


def test_creates_progress_and_sets_level(user_factory, book_factory, verse_factory):
    user = user_factory(id="user-1")
    genesis = book_factory(id=1, order_index=1)
    first_verse = verse_factory(id=100, chapter_id=10, number=1)

    user_repo = FakeUserRepository({user.id: user})
    book_repo = FakeBookRepository([genesis], first_verses={1: first_verse})

    StartOnboarding(user_repo=user_repo, book_repo=book_repo).execute("user-1", "regular", 1)

    assert user_repo.get_current_verse_id("user-1") == 100
    assert user_repo.create_progress_calls == [("user-1", 100)]
    assert user_repo.update_level_calls == [("user-1", "regular")]
