from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.routers import competitors, runs, claims, sources, evaluation


settings.ensure_dirs()
init_db()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_dirs()
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=f"{settings.APP_TAGLINE} — Evidence-First AI Competitor Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins = (
    ["*"]
    if settings.CORS_ORIGINS.strip() == "*"
    else [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=cors_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(competitors.router)
app.include_router(runs.router)
app.include_router(claims.router)
app.include_router(sources.router)
app.include_router(evaluation.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "llm_enabled": bool(settings.OPENAI_API_KEY),
        "search_api": (
            "tavily" if settings.TAVILY_API_KEY
            else "serper" if settings.SERPER_API_KEY
            else "duckduckgo_html"
        ),
    }
