from datetime import date, datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import mongo_db
from app.models import Anggota, Daypass, Membership, Pengguna
from app.schemas import CheckinIn


def log_activity(event: str, detail: dict) -> None:
    """Mencatat event audit ke MongoDB collection activity_logs."""
    mongo_db["activity_logs"].insert_one(
        {"event": event, "timestamp": datetime.now(timezone.utc), "detail": detail}
    )


def serialize(doc: dict) -> dict:
    """Mengubah ObjectId MongoDB menjadi string."""
    return {**doc, "_id": str(doc["_id"])} if doc and "_id" in doc else doc


def process_checkin(db: Session, payload: CheckinIn) -> dict:
    """Sinkronisasi check-in QR: validasi hak akses di MySQL, simpan presensi & log di MongoDB."""

    def reject(reason: str, code: int = 400):
        log_activity("SCAN_DITOLAK", {"kode_qr": payload.kode_qr, "id_pengguna": payload.id_pengguna, "alasan": reason})
        raise HTTPException(code, reason)

    kasir = db.get(Pengguna, payload.id_pengguna)
    if not kasir or not kasir.is_active:
        reject("Petugas/kasir tidak valid.", 404)

    today = date.today()
    daypass_obj: Daypass | None = None

    mem = db.scalar(select(Membership).where(Membership.kode_qr == payload.kode_qr))
    if mem:
        if mem.status != "Aktif" or mem.tanggal_kadaluarsa < today:
            if mem.status == "Aktif" and mem.tanggal_kadaluarsa < today:
                mem.status = "Kadaluarsa"
                db.commit()
            reject("Membership sudah kadaluarsa atau tidak aktif.")
        id_anggota = mem.id_anggota
        akses = {"tipe": "Membership", "id_akses": mem.id_membership, "kode_qr": payload.kode_qr}
    else:
        daypass_obj = db.scalar(select(Daypass).where(Daypass.kode_qr == payload.kode_qr))
        if not daypass_obj:
            reject("Kode QR tidak ditemukan.", 404)
        if daypass_obj.status_pakai == "Sudah Dipakai" or daypass_obj.tanggal_berlaku != today:
            reject("Daypass sudah dipakai atau melewati tanggal berlaku.")
        id_anggota = daypass_obj.id_anggota
        akses = {"tipe": "Daypass", "id_akses": daypass_obj.id_daypass, "kode_qr": payload.kode_qr}

    if mongo_db["presensi"].find_one({"id_anggota": id_anggota, "status_kunjungan": "Di Dalam"}):
        reject("Anggota masih berstatus 'Di Dalam' (belum check-out).")

    anggota = db.get(Anggota, id_anggota)
    if daypass_obj is not None:
        daypass_obj.status_pakai = "Sudah Dipakai"
        db.commit()

    doc = {
        "id_anggota": id_anggota,
        "nama_anggota": anggota.nama_lengkap,
        "akses": akses,
        "petugas_checkin": kasir.nama_pengguna,
        "waktu_checkin": datetime.now(timezone.utc),
        "waktu_checkout": None,
        "durasi_menit": None,
        "status_kunjungan": "Di Dalam",
    }
    res = mongo_db["presensi"].insert_one(doc)
    kapasitas = mongo_db["presensi"].count_documents({"status_kunjungan": "Di Dalam"})
    log_activity(
        "SCAN_BERHASIL",
        {
            "id_presensi": str(res.inserted_id),
            "nama_anggota": anggota.nama_lengkap,
            "tipe_akses": akses["tipe"],
            "kapasitas_saat_ini": kapasitas,
        },
    )
    return {"message": "Check-in berhasil", "kapasitas_gym_saat_ini": kapasitas, "presensi": serialize(doc)}
