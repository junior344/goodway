from tests.fakes import (
    FakeBookRepository,
    FakeVerseExplainer,
    FakeVerseExplanationRepository,
    FakeVerseRepository,
)
from use_cases.get_verse_explanation import GetVerseExplanation


def make_use_case(verse_factory, book_factory, explainer_response="Explication générée."):
    verse = verse_factory(id=1, chapter_id=1, number=16, text_fr="Car Dieu a tant aimé le monde")
    verse_repo = FakeVerseRepository([verse])
    book_repo = FakeBookRepository(
        [book_factory(id=1)],
        references={1: {"book_name_fr": "Jean", "book_name_en": "John", "chapter_number": 3, "book_id": 1}},
    )
    explanation_repo = FakeVerseExplanationRepository()
    explainer = FakeVerseExplainer(response=explainer_response)
    use_case = GetVerseExplanation(
        explanation_repo=explanation_repo,
        verse_repo=verse_repo,
        book_repo=book_repo,
        explainer=explainer,
    )
    return use_case, explanation_repo, explainer


def test_generates_and_caches_explanation(verse_factory, book_factory):
    use_case, explanation_repo, explainer = make_use_case(verse_factory, book_factory)

    result = use_case.execute(verse_id=1, language="fr")

    assert result.content == "Explication générée."
    assert result.verse_id == 1
    assert result.language == "fr"
    assert len(explainer.calls) == 1
    reference, text, language = explainer.calls[0]
    assert reference == "Jean 3:16"
    assert text == "Car Dieu a tant aimé le monde"
    assert language == "fr"
    assert explanation_repo.find_by_verse_and_language(1, "fr") is not None


def test_second_call_reuses_cache_without_calling_ai(verse_factory, book_factory):
    use_case, _, explainer = make_use_case(verse_factory, book_factory)

    first = use_case.execute(verse_id=1, language="fr")
    second = use_case.execute(verse_id=1, language="fr")

    assert first.id == second.id
    assert len(explainer.calls) == 1


def test_different_languages_are_cached_separately(verse_factory, book_factory):
    use_case, _, explainer = make_use_case(verse_factory, book_factory)

    use_case.execute(verse_id=1, language="fr")
    use_case.execute(verse_id=1, language="en")

    assert len(explainer.calls) == 2
