from domain.entities.verse_explanation import VerseExplanation
from domain.repositories.book_repository import IBookRepository
from domain.repositories.verse_explainer import IVerseExplainer
from domain.repositories.verse_explanation_repository import IVerseExplanationRepository
from domain.repositories.verse_repository import IVerseRepository


class GetVerseExplanation:
    def __init__(
        self,
        explanation_repo: IVerseExplanationRepository,
        verse_repo: IVerseRepository,
        book_repo: IBookRepository,
        explainer: IVerseExplainer,
    ):
        self.explanation_repo = explanation_repo
        self.verse_repo = verse_repo
        self.book_repo = book_repo
        self.explainer = explainer

    def execute(self, verse_id: int, language: str) -> VerseExplanation:
        cached = self.explanation_repo.find_by_verse_and_language(verse_id, language)
        if cached:
            return cached

        verse = self.verse_repo.get_verse_by_id(verse_id)
        reference_data = self.book_repo.get_reference(verse.chapter_id)
        book_name = reference_data["book_name_fr"] if language == "fr" else reference_data["book_name_en"]
        reference = f"{book_name} {reference_data['chapter_number']}:{verse.number}"

        content = self.explainer.generate(reference, verse.text_in(language), language)
        return self.explanation_repo.save(verse_id, language, content)
