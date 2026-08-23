from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from postgrest.exceptions import APIError

from domain.entities.user import User
from domain.repositories.user_repository import IUserRepository
from infrastructure.supabase_client import get_supabase, execute_with_retry


def _parse_datetime(value: object) -> Optional[datetime]:
    if not isinstance(value, str):
        return None
    return datetime.fromisoformat(value)


def _parse_int(value: object) -> int:
    if isinstance(value, (int, float, str)):
        return int(value)
    raise ValueError(f"Valeur entière invalide: {value!r}")


def _to_user(data: Dict[str, Any]) -> User:
    return User(
        id=str(data["id"]),
        email=str(data["email"]),
        name=data.get("name"),
        avatar_url=data.get("avatar_url"),
        language=str(data["language"]),
        level=data.get("level"),
        plan=str(data["plan"]),
        trial_started_at=_parse_datetime(data.get("trial_started_at")),
        plan_expires_at=_parse_datetime(data.get("plan_expires_at")),
        current_streak=_parse_int(data["current_streak"]),
        longest_streak=_parse_int(data["longest_streak"]),
        last_read_at=_parse_datetime(data.get("last_read_at")),
        created_at=_parse_datetime(data.get("created_at")),
        deleted_at=_parse_datetime(data.get("deleted_at")),
        push_token=data.get("push_token"),
    )


class SupabaseUserRepository(IUserRepository):

    def get_by_id(self, user_id: str) -> User:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("users")
            .select("*")
            .eq("id", user_id)
            .single()
            .execute()
        ).data
        if not isinstance(data, dict):
            raise ValueError(f"Utilisateur introuvable: {user_id}")
        return _to_user(data)

    def find_by_id(self, user_id: str) -> Optional[User]:
        supabase = get_supabase()
        # maybe_single() renvoie None (pas un objet reponse) quand 0 ligne ne
        # correspond, dans cette version de supabase-py — .execute() peut donc
        # etre None lui-meme, pas seulement .data. Concerne tous les usages de
        # maybe_single() dans ce fichier.
        response = execute_with_retry(
            lambda: supabase.table("users")
            .select("*")
            .eq("id", user_id)
            .maybe_single()
            .execute()
        )
        data = response.data if response is not None else None
        if not isinstance(data, dict):
            return None
        return _to_user(data)

    def create(
        self,
        user_id: str,
        email: str,
        name: Optional[str],
        avatar_url: Optional[str],
        language: str,
    ) -> User:
        supabase = get_supabase()
        data = execute_with_retry(
            lambda: supabase.table("users")
            .insert({
                "id": user_id,
                "email": email,
                "name": name,
                "avatar_url": avatar_url,
                "language": language,
                "plan": "trial",
                "trial_started_at": datetime.now(timezone.utc).isoformat(),
                "current_streak": 0,
                "longest_streak": 0,
            })
            .execute()
        ).data
        if not data or not isinstance(data[0], dict):
            raise ValueError(f"Échec de la création de l'utilisateur: {user_id}")
        return _to_user(data[0])

    def has_progress(self, user_id: str) -> bool:
        supabase = get_supabase()
        response = execute_with_retry(
            lambda: supabase.table("user_progress")
            .select("id")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )
        data = response.data if response is not None else None
        return isinstance(data, dict)

    def get_progress_started_at(self, user_id: str) -> Optional[datetime]:
        supabase = get_supabase()
        response = execute_with_retry(
            lambda: supabase.table("user_progress")
            .select("started_at")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )
        data = response.data if response is not None else None
        if not isinstance(data, dict):
            return None
        return _parse_datetime(data.get("started_at"))

    def create_progress(self, user_id: str, start_verse_id: int) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("user_progress").upsert({
                "user_id": user_id,
                "start_verse_id": start_verse_id,
                "current_verse_id": start_verse_id,
                "started_at": datetime.now(timezone.utc).isoformat(),
            }, on_conflict="user_id").execute()
        )

    def update_level(self, user_id: str, level: str) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("users").update({
                "level": level
            }).eq("id", user_id).execute()
        )

    def update_subscription(self, user_id: str, plan: str, plan_expires_at: Optional[datetime]) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("users").update({
                "plan": plan,
                "plan_expires_at": plan_expires_at.isoformat() if plan_expires_at else None,
            }).eq("id", user_id).execute()
        )

    def update_streak(self, user_id: str, current: int, longest: int) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("users").update({
                "current_streak": current,
                "longest_streak": longest,
                "last_read_at": datetime.now(timezone.utc).isoformat()
            }).eq("id", user_id).execute()
        )

    def get_current_verse_id(self, user_id: str) -> int:
        supabase = get_supabase()
        try:
            response = execute_with_retry(
                lambda: supabase.table("user_progress")
                .select("current_verse_id")
                .eq("user_id", user_id)
                .single()
                .execute()
            )
        except APIError as exc:
            # PGRST116 ("0 rows") : .single() leve avant meme de renvoyer une
            # reponse — cas attendu si l'onboarding n'est pas encore termine
            # (aucune ligne user_progress), pas une panne.
            if exc.code == "PGRST116":
                raise ValueError(f"Progression introuvable pour l'utilisateur: {user_id}") from exc
            raise
        data = response.data
        if not isinstance(data, dict):
            raise ValueError(f"Progression introuvable pour l'utilisateur: {user_id}")
        return _parse_int(data["current_verse_id"])

    def update_progress(self, user_id: str, verse_id: int) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("user_progress").update({
                "current_verse_id": verse_id
            }).eq("user_id", user_id).execute()
        )

    def update_language(self, user_id: str, language: str) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("users").update({
                "language": language
            }).eq("id", user_id).execute()
        )

    def soft_delete(self, user_id: str) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("users").update({
                "deleted_at": datetime.now(timezone.utc).isoformat()
            }).eq("id", user_id).execute()
        )

    def update_push_token(self, user_id: str, push_token: Optional[str]) -> None:
        supabase = get_supabase()
        execute_with_retry(
            lambda: supabase.table("users").update({
                "push_token": push_token
            }).eq("id", user_id).execute()
        )

    def list_for_streak_reminder(self) -> List[User]:
        supabase = get_supabase()
        start_of_today = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        ).isoformat()
        data = execute_with_retry(
            lambda: supabase.table("users")
            .select("*")
            .not_.is_("push_token", "null")
            .is_("deleted_at", "null")
            .or_(f"last_read_at.is.null,last_read_at.lt.{start_of_today}")
            .execute()
        ).data
        return [_to_user(u) for u in data if isinstance(u, dict)]
