from fastapi import APIRouter

router = APIRouter()

@router.post("/verify")
def verify_token():
    # TODO: vérification JWT Supabase
    return {"status": "ok"}
