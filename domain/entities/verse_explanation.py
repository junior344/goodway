from dataclasses import dataclass
from datetime import datetime

@dataclass
class VerseExplanation:
    id: int
    verse_id: int
    language: str
    content: str
    generated_at: datetime
