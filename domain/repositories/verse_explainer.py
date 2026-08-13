from abc import ABC, abstractmethod

class IVerseExplainer(ABC):
    """Port vers un service de génération de texte (IA) pour 'Approfondir ce verset'."""

    @abstractmethod
    def generate(self, reference: str, text: str, language: str) -> str:
        pass
