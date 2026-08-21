import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

logger = logging.getLogger("job_agent.database")

Base = declarative_base()

db_url = settings.DATABASE_URL or "sqlite:///./job_agent.db"

# Format postgresql:// URL for SQLAlchemy 2.0 compatibility if needed
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

try:
    if "sqlite" in db_url:
        engine = create_engine(
            db_url,
            connect_args={"check_same_thread": False}
        )
    else:
        engine = create_engine(db_url, pool_pre_ping=True)
        # Test connection
        with engine.connect() as conn:
            pass
except Exception as e:
    logger.warning(f"Could not connect to primary DB_URL ({db_url}): {e}. Falling back to SQLite local database.")
    db_url = "sqlite:///./job_agent.db"
    engine = create_engine(
        db_url,
        connect_args={"check_same_thread": False}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Dependency for obtaining database sessions in FastAPI routes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all table schemas."""
    from app.models.domain import User, Job, Application, Subscription, Resume  # noqa: F401
    Base.metadata.create_all(bind=engine)
