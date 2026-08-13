from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class User:
    id: str
    email: str
    name: Optional[str]
    avatar_url: Optional[str]
    language: str
    level: Optional[str]
    plan: str
    trial_started_at: Optional[datetime]
    plan_expires_at: Optional[datetime]
    current_streak: int
    longest_streak: int
    last_read_at: Optional[datetime]
    created_at: Optional[datetime]
    deleted_at: Optional[datetime]
    push_token: Optional[str] = None
