from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from adapters.routers import (
    verse_router,
    auth_router,
    pointouch_router,
    user_router,
    book_router,
    webhook_router,
    notifications_router,
)

app = FastAPI(
    title="GoodWay API",
    description="API de lecture biblique chronologique",
    version="1.0.0"
)

# L'app mobile (fetch natif) n'a pas besoin de CORS, mais Expo web et les outils
# de dev (Swagger UI, tunnels) passent par un navigateur : sans ce middleware,
# ces appels cross-origin sont bloqués par le navigateur avant d'atteindre l'API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(verse_router.router, prefix="/verse", tags=["Versets"])
app.include_router(auth_router.router, prefix="/auth", tags=["Auth"])
app.include_router(pointouch_router.router, prefix="/pointouch", tags=["Pointouch"])
app.include_router(user_router.router, prefix="/user", tags=["User"])
app.include_router(book_router.router, prefix="/books", tags=["Books"])
app.include_router(webhook_router.router, prefix="/webhooks", tags=["Webhooks"])
app.include_router(notifications_router.router, prefix="/notifications", tags=["Notifications"])

@app.get("/")
def root():
    return {"status": "ok", "app": "GoodWay API v1"}
