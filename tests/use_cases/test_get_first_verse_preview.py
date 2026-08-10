from tests.fakes import FakeBookRepository
from use_cases.get_first_verse_preview import GetFirstVersePreview


def test_returns_reference_and_verse_text(book_factory, verse_factory):
    genesis = book_factory(id=1, order_index=1)
    verse = verse_factory(id=100, chapter_id=10, number=1, text_fr="Au commencement...")

    book_repo = FakeBookRepository(
        [genesis],
        first_verses={1: verse},
        references={10: {"book_name_fr": "Genèse", "book_name_en": "Genesis", "chapter_number": 1}},
    )

    result = GetFirstVersePreview(book_repo=book_repo).execute(1)

    assert result == {
        "book_name_fr": "Genèse",
        "book_name_en": "Genesis",
        "chapter_number": 1,
        "verse_number": 1,
        "text_fr": "Au commencement...",
        "text_en": verse.text_en,
    }
