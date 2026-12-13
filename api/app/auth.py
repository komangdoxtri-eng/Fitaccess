import hashlib
import hmac
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Pengguna
from app.schemas import LoginIn
from app.services.attendance_sync import log_activity

router = APIRouter(tags=["Auth (MySQL + MongoDB)"])


def verify_password(plain: str, hashed: str) -> bool:
    return hmac.compare_digest(hashlib.sha256(plain.encode()).hexdigest(), hashed)


@router.post("/api/v1/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    """Login Admin/Kasir via MySQL `pengguna`, catat ke MongoDB `activity_logs`."""
    user = db.scalar(select(Pengguna).where(Pengguna.nama_pengguna == payload.nama_pengguna))
    if not user or not user.is_active or not verify_password(payload.kata_sandi, user.kata_sandi_hash):
        log_activity("LOGIN", {"nama_pengguna": payload.nama_pengguna, "berhasil": False})
        raise HTTPException(401, "Nama pengguna atau kata sandi salah.")

    log_activity(
        "LOGIN",
        {"id_pengguna": user.id_pengguna, "nama_pengguna": user.nama_pengguna, "peran": user.peran, "berhasil": True},
    )
    return {
        "message": "Login berhasil",
        "pengguna": {"id_pengguna": user.id_pengguna, "nama_pengguna": user.nama_pengguna, "peran": user.peran},
    }
