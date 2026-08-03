from dataclasses import dataclass

@dataclass
class Verse:
    id: int
    chapter_id: int
    number: int
    text: str
    language: str
    global_order: int
