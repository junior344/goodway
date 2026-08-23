from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from adapters.repositories.supabase_book_repo import SupabaseBookRepository
from adapters.repositories.supabase_user_repo import SupabaseUserRepository
from infrastructure.auth import get_current_user_id
from use_cases.delete_account import DeleteAccount
from use_cases.get_streak import GetStreak
from use_cases.get_user_profile import GetUserProfile
from use_cases.register_push_token import RegisterPushToken
from use_cases.start_onboarding import StartOnboarding
from use_cases.update_language import UpdateLanguage

router = APIRouter()


class UpdateLanguageRequest(BaseModel):
    language: Literal["fr", "en"]


class StartOnboardingRequest(BaseModel):
    level: Literal["never", "some", "regular"]
    book_id: int


class RegisterPushTokenRequest(BaseModel):
    # None = desenregistrement (l'utilisateur desactive les rappels de lecture
    # depuis le Profil) — le cron ne cible que les push_token non-null.
    push_token: Optional[str] = None


@router.get("/me")
def get_me(user_id: str = Depends(get_current_user_id)):
    use_case = GetUserProfile(user_repo=SupabaseUserRepository())
    return use_case.execute(user_id)


@router.patch("/language")
def update_language(request: UpdateLanguageRequest, user_id: str = Depends(get_current_user_id)):
    use_case = UpdateLanguage(user_repo=SupabaseUserRepository())
    return use_case.execute(user_id, request.language)


@router.get("/streak")
def get_streak(user_id: str = Depends(get_current_user_id)):
    use_case = GetStreak(user_repo=SupabaseUserRepository())
    return use_case.execute(user_id)


@router.post("/onboarding")
def start_onboarding(request: StartOnboardingRequest, user_id: str = Depends(get_current_user_id)):
    use_case = StartOnboarding(user_repo=SupabaseUserRepository(), book_repo=SupabaseBookRepository())
    use_case.execute(user_id, request.level, request.book_id)
    return {"status": "ok"}


@router.patch("/push-token")
def register_push_token(request: RegisterPushTokenRequest, user_id: str = Depends(get_current_user_id)):
    use_case = RegisterPushToken(user_repo=SupabaseUserRepository())
    use_case.execute(user_id, request.push_token)
    return {"status": "ok"}


@router.delete("/me")
def delete_me(user_id: str = Depends(get_current_user_id)):
    use_case = DeleteAccount(user_repo=SupabaseUserRepository())
    use_case.execute(user_id)
    return {"status": "ok"}
