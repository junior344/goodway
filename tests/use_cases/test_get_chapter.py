from tests.fakes import FakeVerseRepository
from use_cases.get_chapter import GetChapter


def test_returns_verses_of_chapter_ordered_by_number(verse_factory):
    v1 = verse_factory(id=1, chapter_id=5, number=2, global_order=10)
    v2 = verse_factory(id=2, chapter_id=5, number=1, global_order=9)
    v3 = verse_factory(id=3, chapter_id=6, number=1, global_order=20)
    verse_repo = FakeVerseRepository([v1, v2, v3])

    result = GetChapter(verse_repo=verse_repo).execute(5)

    assert [v.id for v in result] == [2, 1]


def test_returns_empty_list_when_chapter_has_no_verses(verse_factory):
    verse_repo = FakeVerseRepository([verse_factory(id=1, chapter_id=1)])

    result = GetChapter(verse_repo=verse_repo).execute(999)

    assert result == []
