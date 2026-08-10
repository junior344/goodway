from typing import Any, Dict

import jwt
from fastapi import Depends, Header, HTTPException, status

from infrastructure.settings import settings

# Supabase signe les tokens avec une paire de clés asymétrique (ES256), pas un
# secret partagé HS256 : la clé publique se récupère via son endpoint JWKS.
_jwks_client = jwt.PyJWKClient(f"{settings.supabase_url}/auth/v1/.well-known/jwks.json")


def decode_supabase_jwt(token: str) -> Dict[str, Any]:
    try:
        signing_key = _jwks_client.get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256"],
            audience="authenticated",
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide ou expiré",
        ) from exc


def get_current_token_payload(authorization: str = Header(...)) -> Dict[str, Any]:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="En-tête Authorization invalide, format attendu: Bearer <token>",
        )
    return decode_supabase_jwt(token)


def get_current_user_id(payload: Dict[str, Any] = Depends(get_current_token_payload)) -> str:
    user_id = payload.get("sub")
    if not isinstance(user_id, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide: sub manquant",
        )
    return user_id
