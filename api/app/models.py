from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Pengguna(Base):
    __tablename__ = "pengguna"

    id_pengguna: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_pengguna: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    kata_sandi_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    peran: Mapped[str] = mapped_column(Enum("Kasir", "Admin"), nullable=False, default="Kasir")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Anggota(Base):
    __tablename__ = "anggota"

    id_anggota: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_lengkap: Mapped[str] = mapped_column(String(100), nullable=False)
    nomor_telepon: Mapped[str] = mapped_column(String(15), nullable=False, unique=True)
    email: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)
    tanggal_daftar: Mapped[date] = mapped_column(Date, nullable=False, server_default=func.current_date())


class Paket(Base):
    __tablename__ = "paket"

    id_paket: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_paket: Mapped[str] = mapped_column(String(50), nullable=False)
    jenis_paket: Mapped[str] = mapped_column(Enum("Daypass", "Membership"), nullable=False)
    durasi_hari: Mapped[int] = mapped_column(Integer, nullable=False)
    harga: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    biaya_pendaftaran: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Transaksi(Base):
    __tablename__ = "transaksi"

    id_transaksi: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_anggota: Mapped[int] = mapped_column(ForeignKey("anggota.id_anggota"), nullable=False)
    id_paket: Mapped[int] = mapped_column(ForeignKey("paket.id_paket"), nullable=False)
    id_pengguna: Mapped[int] = mapped_column(ForeignKey("pengguna.id_pengguna"), nullable=False)
    tanggal_transaksi: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    total_bayar: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    metode_pembayaran: Mapped[str] = mapped_column(Enum("Tunai", "QRIS", "Transfer", "Kartu"), nullable=False)
    status_transaksi: Mapped[str] = mapped_column(Enum("Lunas", "Batal"), nullable=False, default="Lunas")

    anggota: Mapped["Anggota"] = relationship()
    paket: Mapped["Paket"] = relationship()
    pengguna: Mapped["Pengguna"] = relationship()


class Membership(Base):
    __tablename__ = "membership"

    id_membership: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_transaksi: Mapped[int] = mapped_column(ForeignKey("transaksi.id_transaksi"), nullable=False, unique=True)
    id_anggota: Mapped[int] = mapped_column(ForeignKey("anggota.id_anggota"), nullable=False)
    kode_qr: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    tanggal_mulai: Mapped[date] = mapped_column(Date, nullable=False)
    tanggal_kadaluarsa: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(Enum("Aktif", "Kadaluarsa"), nullable=False, default="Aktif")


class Daypass(Base):
    __tablename__ = "daypass"

    id_daypass: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_transaksi: Mapped[int] = mapped_column(ForeignKey("transaksi.id_transaksi"), nullable=False, unique=True)
    id_anggota: Mapped[int] = mapped_column(ForeignKey("anggota.id_anggota"), nullable=False)
    kode_qr: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    tanggal_berlaku: Mapped[date] = mapped_column(Date, nullable=False)
    status_pakai: Mapped[str] = mapped_column(Enum("Belum Dipakai", "Sudah Dipakai"), nullable=False, default="Belum Dipakai")
