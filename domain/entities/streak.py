from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Streak:
    current: int
    longest: int
    last_read_at: Optional[datetime]
    started_at: Optional[datetime]
