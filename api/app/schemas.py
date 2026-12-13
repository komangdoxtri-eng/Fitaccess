from typing import Literal
from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    nama_pengguna: str = Field(..., examples=["kasir1"])
    kata_sandi: str = Field(..., examples=["kasir123"])


class AnggotaIn(BaseModel):
    nama_lengkap: str = Field(..., min_length=2, examples=["Andi Wijaya"])
    nomor_telepon: str = Field(..., min_length=6, examples=["081355551234"])
    email: str | None = Field(default=None, examples=["andi@fitaccess.id"])


class TransaksiIn(BaseModel):
    id_anggota: int = Field(..., examples=[1])
    id_paket: int = Field(..., examples=[2])
    id_pengguna: int = Field(..., examples=[2])
    metode_pembayaran: Literal["Tunai", "QRIS", "Transfer", "Kartu"] = "QRIS"


class CheckinIn(BaseModel):
    kode_qr: str = Field(..., min_length=3, examples=["MEM-20261213-XXXXXX"])
    id_pengguna: int = Field(..., examples=[2])


class CheckoutIn(BaseModel):
    kode_qr: str = Field(..., min_length=3, examples=["MEM-20261213-XXXXXX"])
