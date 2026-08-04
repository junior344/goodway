from typing import Any, Dict

from fastapi import APIRouter, Depends

from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from infrastructure.auth import get_current_token_payload
from use_cases.verify_auth import VerifyAuth

router = APIRouter()

@router.post("/verify")
def verify_token(payload: Dict[str, Any] = Depends(get_current_token_payload)):
    user_metadata = payload.get("user_metadata") or {}
    use_case = VerifyAuth(user_repo=SupabaseUserRepository())
    return use_case.execute(
        user_id=payload["sub"],
        email=payload.get("email", ""),
        name=user_metadata.get("full_name") or user_metadata.get("name"),
        avatar_url=user_metadata.get("avatar_url") or user_metadata.get("picture"),
    )
