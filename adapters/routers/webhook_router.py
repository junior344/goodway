import hmac
from typing import Any, Dict

from fastapi import APIRouter, Header, HTTPException, status

from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from infrastructure.settings import settings
from use_cases.handle_revenuecat_webhook import HandleRevenueCatWebhook

router = APIRouter()


@router.post("/revenuecat")
def revenuecat_webhook(payload: Dict[str, Any], authorization: str = Header(default="")):
    expected = f"Bearer {settings.revenuecat_webhook_secret}" if settings.revenuecat_webhook_secret else None
    # hmac.compare_digest plutôt que != : une comparaison de chaînes standard
    # s'arrête au premier caractère différent, ce qui fuite (par timing) combien
    # de caractères du secret sont corrects — non exploitable à distance de façon
    # réaliste ici, mais compare_digest est la pratique correcte pour un secret.
    if not expected or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Signature webhook invalide")

    event = payload.get("event") or {}
    use_case = HandleRevenueCatWebhook(user_repo=SupabaseUserRepository())
    use_case.execute(
        app_user_id=event.get("app_user_id", ""),
        event_type=event.get("type", ""),
        expiration_at_ms=event.get("expiration_at_ms"),
    )
    return {"status": "ok"}
