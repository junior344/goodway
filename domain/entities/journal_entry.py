from dataclasses import dataclass
from datetime import datetime

@dataclass
class JournalEntry:
    id: int
    user_id: str
    verse_id: int
    content: str
    created_at: datetime
