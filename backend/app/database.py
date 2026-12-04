from pathlib import Path
from typing import Generator
import logging
from sqlalchemy import create_engine, inspect, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
import os
from .config import settings

logger = logging.getLogger(__name__)

os.makedirs("data", exist_ok=True)

SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL

connect_args = {"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=connect_args,
    echo=settings.DEBUG,
)


# SQLite has one writer. Acquire its lock before reading availability so a
# concurrent request cannot observe a slot that another transaction is booking.
def configure_sqlite_transactions(target_engine):
    if target_engine.dialect.name == "sqlite":
        @event.listens_for(target_engine, "connect")
        def sqlite_connect(connection, _):
            connection.isolation_level = None
            connection.execute("PRAGMA busy_timeout=30000")

        @event.listens_for(target_engine, "begin")
        def sqlite_begin(connection):
            connection.exec_driver_sql("BEGIN IMMEDIATE")


configure_sqlite_transactions(engine)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_initialized() -> bool:
    inspector = inspect(engine)
    required_tables = ["users", "mentors", "notes", "bookings", "refresh_tokens"]
    existing_tables = inspector.get_table_names()

    for table in required_tables:
        if table not in existing_tables:
            return False
    return True


def initialize_database():
    if not check_database_initialized():
        logger.info("Инициализация базы данных...")
        Base.metadata.create_all(bind=engine)
        logger.info("База данных инициализирована")
        return True
    return False
