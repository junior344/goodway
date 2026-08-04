from fastapi import FastAPI
from adapters.routers import verse_router, auth_router, pointouch_router

app = FastAPI(
    title="GoodWay API",
    description="API de lecture biblique chronologique",
    version="1.0.0"
)

app.include_router(verse_router.router, prefix="/verse", tags=["Versets"])
app.include_router(auth_router.router, prefix="/auth", tags=["Auth"])
app.include_router(pointouch_router.router, prefix="/pointouch", tags=["Pointouch"])

@app.get("/")
def root():
    return {"status": "ok", "app": "GoodWay API v1"}
