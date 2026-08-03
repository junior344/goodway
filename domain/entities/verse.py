from dataclasses import dataclass

@dataclass
class Verse:
    id: int
    chapter_id: int
    number: int
    text_fr: str
    text_en: str
    global_order: int

    def text_in(self, language: str) -> str:
        return self.text_fr if language == "fr" else self.text_en
