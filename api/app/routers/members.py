from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Anggota, Membership, Paket
from app.schemas import AnggotaIn

router = APIRouter(tags=["Anggota, Paket & Status Membership (MySQL)"])


@router.get("/api/v1/anggota")
def list_anggota(db: Session = Depends(get_db)):
    """Daftar seluruh anggota dari MySQL `anggota`."""
    return list(db.scalars(select(Anggota).order_by(Anggota.id_anggota)).all())


@router.post("/api/v1/anggota", status_code=201)
def create_anggota(payload: AnggotaIn, db: Session = Depends(get_db)):
    """Daftarkan anggota baru ke MySQL `anggota`."""
    anggota = Anggota(nama_lengkap=payload.nama_lengkap, nomor_telepon=payload.nomor_telepon, email=payload.email)
    db.add(anggota)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "Nomor telepon atau email sudah terdaftar.")
    db.refresh(anggota)
    return anggota


@router.get("/api/v1/paket")
def list_paket(db: Session = Depends(get_db)):
    """Daftar paket gym aktif dari MySQL `paket`."""
    return list(db.scalars(select(Paket).where(Paket.is_active.is_(True)).order_by(Paket.id_paket)).all())


@router.get("/api/v1/membership/{id_anggota}")
def get_membership_status(id_anggota: int, db: Session = Depends(get_db)):
    """Cek status keanggotaan & kode_qr membership anggota di MySQL."""
    return list(
        db.scalars(
            select(Membership).where(Membership.id_anggota == id_anggota).order_by(Membership.id_membership.desc())
        ).all()
    )
