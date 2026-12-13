from collections.abc import Generator
from pathlib import Path
import os

from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, MongoClient
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "mysql+pymysql://root@127.0.0.1:3306/db_fitaccess?charset=utf8mb4"
)
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME", "db_fitaccess_nosql")


class Base(DeclarativeBase):
    """Parent class untuk semua tabel ORM MySQL."""


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """Dependency session MySQL per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2500)
mongo_db = mongo_client[MONGO_DB_NAME]


def ensure_mongo_indexes() -> None:
    """Memastikan collection & index MongoDB selalu tersedia (selaras dengan database/init_nosql.js)."""
    mongo_db["presensi"].create_index([("status_kunjungan", ASCENDING), ("waktu_checkin", DESCENDING)])
    mongo_db["presensi"].create_index([("id_anggota", ASCENDING), ("status_kunjungan", ASCENDING)])
    mongo_db["activity_logs"].create_index([("timestamp", DESCENDING)])
