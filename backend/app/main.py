from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import engine
from app.models import Base
from app.routers import attempts, auth, leaderboard, lessons, next as next_router, profile, skill_tree


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Auto-create tables on startup
    try:
        Base.metadata.create_all(bind=engine)
        # Attempt auto-seed if needed
        from scripts.seed_concepts import main as seed_concepts_main
        from scripts.seed_demo_user import main as seed_demo_user_main

        seed_concepts_main()
        seed_demo_user_main()
    except Exception as exc:
        print(f"[Backend Startup] DB Init/Seed info: {exc}")
    yield


settings = get_settings()

app = FastAPI(title="AI Concepts Learner API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(skill_tree.router)
app.include_router(next_router.router)
app.include_router(lessons.router)
app.include_router(attempts.router)
app.include_router(profile.router)
app.include_router(leaderboard.router)


@app.get("/api/health", tags=["health"])
def health() -> dict:
    return {"status": "ok"}
