import hmac
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, status

from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from adapters.services.expo_push_notifier import ExpoPushNotifier
from infrastructure.settings import settings
from use_cases.send_streak_reminders import SendStreakReminders

router = APIRouter()


@router.post("/streak-reminders")
def send_streak_reminders(
    variant: Literal["morning", "evening", "last_call"],
    authorization: str = Header(default=""),
):
    """Déclenché par cron sur le VPS (3x/jour) — pas un endpoint utilisateur."""
    expected = f"Bearer {settings.internal_notifications_secret}" if settings.internal_notifications_secret else None
    if not expected or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Secret invalide")

    use_case = SendStreakReminders(user_repo=SupabaseUserRepository(), notifier=ExpoPushNotifier())
    sent = use_case.execute(variant)
    return {"status": "ok", "sent": sent}
