from datetime import date, timedelta
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Anggota, Daypass, Membership, Paket, Pengguna, Transaksi
from app.schemas import TransaksiIn
from app.services.attendance_sync import log_activity

router = APIRouter(tags=["Transaksi & Akses QR (MySQL + MongoDB)"])


@router.get("/api/v1/transaksi")
def list_transaksi(db: Session = Depends(get_db)):
    """Riwayat transaksi dari MySQL (JOIN anggota, paket, pengguna)."""
    stmt = (
        select(Transaksi, Anggota.nama_lengkap, Paket.nama_paket, Paket.jenis_paket, Pengguna.nama_pengguna)
        .join(Anggota, Transaksi.id_anggota == Anggota.id_anggota)
        .join(Paket, Transaksi.id_paket == Paket.id_paket)
        .join(Pengguna, Transaksi.id_pengguna == Pengguna.id_pengguna)
        .order_by(Transaksi.id_transaksi.desc())
    )
    return [
        {
            "id_transaksi": trx.id_transaksi,
            "tanggal_transaksi": trx.tanggal_transaksi,
            "anggota": nama_anggota,
            "paket": nama_paket,
            "jenis_paket": jenis_paket,
            "kasir": nama_kasir,
            "total_bayar": trx.total_bayar,
            "metode_pembayaran": trx.metode_pembayaran,
            "status_transaksi": trx.status_transaksi,
        }
        for trx, nama_anggota, nama_paket, jenis_paket, nama_kasir in db.execute(stmt).all()
    ]


@router.post("/api/v1/transaksi", status_code=201)
def create_transaksi(payload: TransaksiIn, db: Session = Depends(get_db)):
    """Beli paket -> cek baru/perpanjang -> terbit Membership/Daypass QR di MySQL + log MongoDB."""
    anggota = db.get(Anggota, payload.id_anggota)
    paket = db.get(Paket, payload.id_paket)
    kasir = db.get(Pengguna, payload.id_pengguna)
    if not anggota or not paket or not paket.is_active or not kasir or not kasir.is_active:
        raise HTTPException(404, "Anggota, paket, atau kasir tidak ditemukan.")

    biaya_daftar, kategori = Decimal("0.00"), "Daypass"
    if paket.jenis_paket == "Membership":
        is_new = db.scalar(select(Membership.id_membership).where(Membership.id_anggota == anggota.id_anggota)) is None
        biaya_daftar = paket.biaya_pendaftaran if is_new else Decimal("0.00")
        kategori = "Member Baru (+Biaya Pendaftaran)" if is_new else "Perpanjangan (Tanpa Biaya Pendaftaran)"

    total = paket.harga + biaya_daftar
    trx = Transaksi(
        id_anggota=anggota.id_anggota,
        id_paket=paket.id_paket,
        id_pengguna=kasir.id_pengguna,
        total_bayar=total,
        metode_pembayaran=payload.metode_pembayaran,
    )
    db.add(trx)
    db.flush()

    today = date.today()
    prefix = "MEM" if paket.jenis_paket == "Membership" else "DP"
    kode_qr = f"{prefix}-{today:%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"

    if paket.jenis_paket == "Membership":
        akses_obj = Membership(
            id_transaksi=trx.id_transaksi,
            id_anggota=anggota.id_anggota,
            kode_qr=kode_qr,
            tanggal_mulai=today,
            tanggal_kadaluarsa=today + timedelta(days=paket.durasi_hari - 1),
        )
    else:
        akses_obj = Daypass(
            id_transaksi=trx.id_transaksi,
            id_anggota=anggota.id_anggota,
            kode_qr=kode_qr,
            tanggal_berlaku=today,
        )

    db.add(akses_obj)
    db.commit()
    db.refresh(trx)
    db.refresh(akses_obj)

    log_activity(
        "TRANSAKSI",
        {
            "id_transaksi": trx.id_transaksi,
            "anggota": anggota.nama_lengkap,
            "paket": paket.nama_paket,
            "kategori": kategori,
            "total_bayar": float(total),
            "kode_qr": kode_qr,
        },
    )
    return {
        "message": "Transaksi berhasil",
        "kategori_pembeli": kategori,
        "transaksi": trx,
        "akses": {"tipe": paket.jenis_paket, "data": akses_obj},
    }
