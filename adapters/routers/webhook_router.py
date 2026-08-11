from typing import Any, Dict

from fastapi import APIRouter, Header, HTTPException, status

from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from infrastructure.settings import settings
from use_cases.handle_revenuecat_webhook import HandleRevenueCatWebhook

router = APIRouter()


@router.post("/revenuecat")
def revenuecat_webhook(payload: Dict[str, Any], authorization: str = Header(default="")):
    if not settings.revenuecat_webhook_secret or authorization != f"Bearer {settings.revenuecat_webhook_secret}":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Signature webhook invalide")

    event = payload.get("event") or {}
    use_case = HandleRevenueCatWebhook(user_repo=SupabaseUserRepository())
    use_case.execute(
        app_user_id=event.get("app_user_id", ""),
        event_type=event.get("type", ""),
        expiration_at_ms=event.get("expiration_at_ms"),
    )
    return {"status": "ok"}
