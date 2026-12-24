import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool
from app.config import settings

db_url = settings.DATABASE_URL
# SQLAlchemy 2.0 expects postgresql:// rather than legacy postgres://
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

is_sqlite = db_url.startswith("sqlite")
is_vercel = bool(os.environ.get("VERCEL"))
connect_args = {"check_same_thread": False} if is_sqlite else {}

if is_sqlite:
    engine_kwargs = {}
elif is_vercel:
    # Avoid holding idle pooled connections across ephemeral Vercel Lambda instances.
    # Works cleanly with Neon's pooled (-pooler) endpoint.
    engine_kwargs = {"poolclass": NullPool}
else:
    engine_kwargs = {"pool_pre_ping": True}

engine = create_engine(db_url, connect_args=connect_args, future=True, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
