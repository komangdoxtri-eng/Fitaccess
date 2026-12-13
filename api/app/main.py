"""FitAccess API Entry Point — jalankan dari folder api/: uvicorn app.main:app --port 8000 --reload"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy import text

from app import auth
from app.database import engine, ensure_mongo_indexes, mongo_client
from app.routers import attendances, members, transactions


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_mongo_indexes()
    except Exception as e:
        print(f"[WARN] MongoDB belum siap saat startup: {e}")
    yield


app = FastAPI(
    title="FitAccess API",
    description="Polyglot Persistence: MySQL (Master, Transaksi & Hak Akses QR) + MongoDB (Presensi QR, Monitoring, Rekap & Audit Logs).",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(members.router)
app.include_router(transactions.router)
app.include_router(attendances.router)


@app.get("/", tags=["Health"])
@app.get("/health", tags=["Health"])
def health_check():
    """Cek status koneksi MySQL dan MongoDB."""
    mysql_ok, mongo_ok = "ok", "ok"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as e:
        mysql_ok = f"error: {e}"
    try:
        mongo_client.admin.command("ping")
    except Exception as e:
        mongo_ok = f"error: {e}"
    return {"app": "FitAccess API", "mysql": mysql_ok, "mongodb": mongo_ok}
