import threading

from app import models  # noqa: F401 - register all SQLAlchemy models on Base.metadata
from app.db.seed import seed_database
from app.db.session import Base, SessionLocal, engine

_init_lock = threading.Lock()
_initialized = False


def ensure_db_initialized() -> None:
    """Create tables if missing and seed demo data when the database is empty."""
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
        _initialized = True
