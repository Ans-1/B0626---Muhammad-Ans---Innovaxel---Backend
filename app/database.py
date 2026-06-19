from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite:///./events.db"

# connect_args is SQLite-specific — allows the same connection to be
# used across multiple threads (FastAPI runs handlers in a thread pool)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

Base = declarative_base()


def get_db():
    """
    FastAPI dependency — yields a DB session per request,
    then closes it whether the request succeeded or raised.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
