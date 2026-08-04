from dataclasses import dataclass
from datetime import datetime

@dataclass
class PinnedVerse:
    id: int
    user_id: str
    verse_id: int
    pinned_at: datetime
