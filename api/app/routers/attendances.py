from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db, mongo_db
from app.schemas import CheckinIn, CheckoutIn
from app.services.attendance_sync import log_activity, process_checkin, serialize

router = APIRouter()


@router.post("/api/v1/presensi/checkin", status_code=201, tags=["Presensi & Monitoring (MongoDB + MySQL)"])
def checkin(payload: CheckinIn, db: Session = Depends(get_db)):
    """Check-in QR: validasi MySQL Membership/Daypass -> simpan MongoDB presensi & log."""
    return process_checkin(db, payload)


@router.post("/api/v1/presensi/checkout", tags=["Presensi & Monitoring (MongoDB + MySQL)"])
def checkout(payload: CheckoutIn):
    """Check-out QR: update MongoDB presensi & hitung durasi kunjungan."""
    aktif = mongo_db["presensi"].find_one({"akses.kode_qr": payload.kode_qr, "status_kunjungan": "Di Dalam"})
    if not aktif:
        raise HTTPException(404, "Data check-in aktif ('Di Dalam') tidak ditemukan.")

    now_utc = datetime.now(timezone.utc)
    checkin_dt = aktif["waktu_checkin"].replace(tzinfo=timezone.utc) if aktif["waktu_checkin"].tzinfo is None else aktif["waktu_checkin"]
    durasi = max(0, int((now_utc - checkin_dt).total_seconds() // 60))
    mongo_db["presensi"].update_one(
        {"_id": aktif["_id"]},
        {"$set": {"waktu_checkout": now_utc, "durasi_menit": durasi, "status_kunjungan": "Selesai"}},
    )
    kapasitas = mongo_db["presensi"].count_documents({"status_kunjungan": "Di Dalam"})
    log_activity(
        "CHECKOUT",
        {"id_presensi": str(aktif["_id"]), "nama_anggota": aktif["nama_anggota"], "durasi_menit": durasi, "kapasitas_saat_ini": kapasitas},
    )
    return {
        "message": "Check-out berhasil",
        "kapasitas_gym_saat_ini": kapasitas,
        "presensi": serialize(mongo_db["presensi"].find_one({"_id": aktif["_id"]})),
    }


@router.get("/api/v1/presensi/aktif", tags=["Presensi & Monitoring (MongoDB + MySQL)"])
def monitoring_aktif():
    """Monitoring real-time pengunjung yang masih 'Di Dalam' gym (MongoDB)."""
    docs = [serialize(d) for d in mongo_db["presensi"].find({"status_kunjungan": "Di Dalam"}).sort("waktu_checkin", -1)]
    return {"total_di_dalam": len(docs), "pengunjung": docs}


@router.get("/api/v1/presensi/rekap", tags=["Presensi & Monitoring (MongoDB + MySQL)"])
def rekap_kunjungan():
    """Rekap total kunjungan gym berdasarkan tipe akses (Agregasi MongoDB)."""
    col = mongo_db["presensi"]
    by_tipe = {x["_id"]: x["jumlah"] for x in col.aggregate([{"$group": {"_id": "$akses.tipe", "jumlah": {"$sum": 1}}}])}
    return {
        "total_kunjungan": col.count_documents({}),
        "sedang_di_dalam": col.count_documents({"status_kunjungan": "Di Dalam"}),
        "berdasarkan_tipe_akses": by_tipe,
    }


@router.get("/api/v1/logs", tags=["Activity Logs (MongoDB)"])
def get_logs(event: str | None = Query(default=None), limit: int = Query(default=50, ge=1, le=200)):
    """Lihat audit log aktivitas dari MongoDB `activity_logs`."""
    docs = mongo_db["activity_logs"].find({"event": event} if event else {}).sort("timestamp", -1).limit(limit)
    return [serialize(d) for d in docs]
