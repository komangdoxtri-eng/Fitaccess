# FitAccess — Sistem Pengelolaan Kehadiran Anggota Gym (Polyglot Persistence)

Backend RESTful API untuk pengelolaan keanggotaan, transaksi paket, dan presensi kehadiran anggota gym (**FitAccess**). Sistem menggunakan arsitektur **Polyglot Persistence** (gabungan **MySQL** dan **MongoDB** yang dijembatani satu API **FastAPI**), dengan validasi kehadiran berbasis **QR Code unik** untuk **Membership** maupun **Daypass (1x pakai)**, pembedaan harga **member baru vs perpanjangan**, serta **monitoring kapasitas gym real-time**. Stempel waktu di basis data disimpan dalam **UTC**.

---

## Arsitektur & Database

```mermaid
flowchart LR
    Bruno["Klien / Bruno (QR Code)"] --> API["RESTful API FastAPI (Single Gateway)"]
    API --> MySQL["MySQL: db_fitaccess (6 Tabel Master & Transaksi)"]
    API --> Mongo["MongoDB: db_fitaccess_nosql (2 Collection Presensi & Log)"]
```

- **MySQL (`db_fitaccess` — 6 Tabel 3NF & ACID):** `pengguna`, `anggota`, `paket` (memiliki `biaya_pendaftaran`), `transaksi` (murni bukti pembayaran tanpa tanggal masa aktif), `membership` (`kode_qr` unik & periode aktif), dan `daypass` (`kode_qr` unik & `status_pakai`). Dilengkapi `CHECK` constraint dan index pada `(id_anggota, tanggal_kadaluarsa)` serta `(id_anggota, status_pakai)`.
- **MongoDB (`db_fitaccess_nosql` — 2 Collection, `database/init_nosql.js`):**
  - `presensi` — menyimpan catatan check-in dan check-out via QR beserta *embedded snapshot* anggota, kasir, dan tipe akses (`Membership` atau `Daypass`) untuk monitoring real-time dan rekap kunjungan tanpa banyak `JOIN`.
  - `activity_logs` — mencatat seluruh jejak aktivitas (`LOGIN`, `TRANSAKSI`, `SCAN_BERHASIL`, `SCAN_DITOLAK`, `CHECKOUT`) dengan payload `detail` fleksibel.

---

## Alur Utama Sistem

```mermaid
flowchart TD
    A["Admin/Kasir login & daftarkan anggota baru"] --> B["Anggota pilih paket (Membership / Daypass)"]
    B --> C{"Pernah memiliki Membership?"}
    C -- "Belum" --> D["Bayar Harga Paket + Biaya Pendaftaran"]
    C -- "Sudah" --> E["Bayar Harga Perpanjangan saja"]
    D --> F["Simpan Transaksi & terbitkan kode_qr unik di MySQL"]
    E --> F
    F --> G["Anggota scan kode_qr saat Check-in"]
    G --> H{"QR valid & belum berstatus Di Dalam?"}
    H -- "Ya" --> I["Kunci Daypass Sudah Dipakai -> Catat Presensi di MongoDB"]
    H -- "Tidak" --> J["Tolak akses & catat SCAN_DITOLAK di MongoDB"]
    I --> K["Monitoring Aktif, Check-out (+ durasi) & Rekap Kunjungan"]
```

1. **Persiapan Master & Login:** Admin/Kasir login (`pengguna`) dan mendaftarkan data profil anggota baru (`anggota`).
2. **Pembelian Paket & Penerbitan QR:** Saat transaksi dibuat (`POST /api/v1/transaksi`), sistem mengecek riwayat `membership` anggota di MySQL — member baru dikenakan `harga + biaya_pendaftaran`, sedangkan perpanjangan hanya membayar `harga`. Transaksi disimpan secara atomik di MySQL dan otomatis menerbitkan `kode_qr` (`MEM-...` atau `DP-...`).
3. **Verifikasi Check-in QR:** Saat anggota memindai QR (`POST /api/v1/presensi/checkin`), server memvalidasi status `Membership` (masih aktif dan belum melewati `tanggal_kadaluarsa`) atau `Daypass` (`status_pakai == 'Belum Dipakai'` dan berlaku hari ini) di MySQL, lalu memastikan anggota belum berstatus `'Di Dalam'` di MongoDB `presensi`. Khusus **Daypass**, status langsung dikunci menjadi `'Sudah Dipakai'` di MySQL agar tidak dapat dipakai ulang.
4. **Check-out & Monitoring Real-Time:** Saat keluar (`POST /api/v1/presensi/checkout`), server mengisi `waktu_checkout`, menghitung `durasi_menit`, dan memperbarui status menjadi `'Selesai'`. Pengelola dapat memantau pengunjung yang masih di dalam gym (`GET /api/v1/presensi/aktif`).
5. **Rekap & Audit Log:** Pengelola melihat rekap kunjungan (`GET /api/v1/presensi/rekap` via agregasi MongoDB) serta riwayat log keamanan & transaksi (`GET /api/v1/logs`).

---

## Daftar Endpoint Utama (13 Endpoint)

| Kelompok | Endpoint | Fungsi & Database |
|---|---|---|
| **Sistem & Auth** | `GET /health`, `POST /api/v1/auth/login` | Cek koneksi MySQL + MongoDB; login kasir/admin (**MySQL** `pengguna` + log **MongoDB**) |
| **Anggota, Paket & Status** | `GET /api/v1/anggota`, `POST /api/v1/anggota`, `GET /api/v1/paket`, `GET /api/v1/membership/{id_anggota}` | Kelola data anggota, lihat paket gym, dan cek status + `kode_qr` membership (**MySQL**) |
| **Transaksi & QR** | `GET /api/v1/transaksi`, `POST /api/v1/transaksi` | Lihat riwayat transaksi (`JOIN` 4 tabel); beli paket (baru vs perpanjangan) & terbitkan QR (**MySQL** + log **MongoDB**) |
| **Presensi, Monitoring & Rekap** | `POST /api/v1/presensi/checkin`, `POST /api/v1/presensi/checkout`, `GET /api/v1/presensi/aktif`, `GET /api/v1/presensi/rekap` | Check-in QR (validasi **MySQL** → simpan **MongoDB**), check-out + durasi, monitoring real-time, & agregasi rekap (**MongoDB**) |
| **Audit Log** | `GET /api/v1/logs` | Lihat catatan aktivitas & percobaan scan ditolak (**MongoDB** `activity_logs`) |

---

## Panduan Instalasi & Pengujian

### 1. Prasyarat Aplikasi
- **Python 3.11+** (disarankan 3.13, centang *Add Python to PATH*)
- **MySQL 8.0+** (Laragon / XAMPP) & **DBeaver / phpMyAdmin**
- **MongoDB Community Server** *(opsional: **MongoDB Compass** untuk melihat isi dokumen secara visual)*
- **Bruno** untuk menguji API

### 2. Siapkan File Konfigurasi (`.env`)
Salin `api/.env.example` menjadi `api/.env`, lalu sesuaikan bila MySQL di laptop kamu memakai password:

```env
DATABASE_URL=mysql+pymysql://root@127.0.0.1:3306/db_fitaccess?charset=utf8mb4
MONGO_URI=mongodb://127.0.0.1:27017
MONGO_DB_NAME=db_fitaccess_nosql
```

### 3. Pasang Database MySQL & MongoDB
1. **MySQL (`db_fitaccess`):** Nyalakan MySQL di Laragon, buka `database/init_sql.sql` di DBeaver/phpMyAdmin pada koneksi `127.0.0.1:3306` (`root`), lalu eksekusi seluruh skrip.
2. **MongoDB (`db_fitaccess_nosql`):** Pastikan service **MongoDB** berjalan. Jalankan skrip inisialisasi collection & index lewat `mongosh --file database/init_nosql.js` (atau tempel isinya ke panel `_MONGOSH` di MongoDB Compass). Sebagai pengaman tambahan, API FastAPI juga memverifikasi index saat startup.

### 4. Jalankan Server API
Buka terminal (Git Bash / PowerShell) di dalam folder `api/`, pasang dependensi, lalu jalankan Uvicorn:

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000 --reload
```

Tunggu hingga muncul `Application startup complete` (dokumentasi interaktif tersedia di `http://127.0.0.1:8000/docs`).

### 5. Uji Menggunakan Bruno
1. Buka **Bruno** → **Open Collection** → pilih folder `bruno_collection/`.
2. Jalankan request secara berurutan dari **`01_health`** sampai **`13_activity_logs`**:
   - Dari respon **`06_create_transaksi`**, salin nilai `kode_qr` (`MEM-...` atau `DP-...`) atau cek ulang lewat **`08_check_membership`**.
   - Tempel `kode_qr` tersebut ke body **`09_checkin_qr`** dan **`11_checkout_qr`**.
3. Untuk mengulang pengujian dari awal, eksekusi ulang `database/init_sql.sql` di MySQL dan kosongkan collection `presensi` serta `activity_logs` melalui MongoDB Compass.

### Akun Seed Awal
- **Admin:** `admin` / `admin123`
- **Kasir:** `kasir1` / `kasir123`
