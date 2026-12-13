-- FitAccess Database Schema (MySQL)
-- Polyglot Persistence:
--   MySQL   = Data Master, Transaksi & Hak Akses QR (6 Tabel 3NF / ACID)
--   MongoDB = Presensi QR, Monitoring Real-Time & Audit Log (otomatis dibuat oleh API)

CREATE DATABASE IF NOT EXISTS db_fitaccess
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE db_fitaccess;

-- 1. Pengguna (Admin & Kasir)
CREATE TABLE IF NOT EXISTS pengguna (
    id_pengguna INT AUTO_INCREMENT PRIMARY KEY,
    nama_pengguna VARCHAR(50) NOT NULL UNIQUE,
    kata_sandi_hash VARCHAR(255) NOT NULL,
    peran ENUM('Kasir', 'Admin') NOT NULL DEFAULT 'Kasir',
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- 2. Anggota
CREATE TABLE IF NOT EXISTS anggota (
    id_anggota INT AUTO_INCREMENT PRIMARY KEY,
    nama_lengkap VARCHAR(100) NOT NULL,
    nomor_telepon VARCHAR(15) NOT NULL UNIQUE,
    email VARCHAR(100) NULL UNIQUE,
    tanggal_daftar DATE NOT NULL DEFAULT (CURRENT_DATE)
);

-- 3. Paket (mendukung biaya pendaftaran member baru vs perpanjangan)
CREATE TABLE IF NOT EXISTS paket (
    id_paket INT AUTO_INCREMENT PRIMARY KEY,
    nama_paket VARCHAR(50) NOT NULL,
    jenis_paket ENUM('Daypass', 'Membership') NOT NULL,
    durasi_hari INT NOT NULL CHECK (durasi_hari > 0),
    harga DECIMAL(12, 2) NOT NULL CHECK (harga >= 0),
    biaya_pendaftaran DECIMAL(12, 2) NOT NULL DEFAULT 0 CHECK (biaya_pendaftaran >= 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- 4. Transaksi (murni bukti pembayaran, 3NF)
CREATE TABLE IF NOT EXISTS transaksi (
    id_transaksi INT AUTO_INCREMENT PRIMARY KEY,
    id_anggota INT NOT NULL,
    id_paket INT NOT NULL,
    id_pengguna INT NOT NULL,
    tanggal_transaksi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_bayar DECIMAL(12, 2) NOT NULL CHECK (total_bayar >= 0),
    metode_pembayaran ENUM('Tunai', 'QRIS', 'Transfer', 'Kartu') NOT NULL,
    status_transaksi ENUM('Lunas', 'Batal') NOT NULL DEFAULT 'Lunas',
    CONSTRAINT fk_transaksi_anggota FOREIGN KEY (id_anggota) REFERENCES anggota(id_anggota) ON DELETE RESTRICT,
    CONSTRAINT fk_transaksi_paket FOREIGN KEY (id_paket) REFERENCES paket(id_paket) ON DELETE RESTRICT,
    CONSTRAINT fk_transaksi_pengguna FOREIGN KEY (id_pengguna) REFERENCES pengguna(id_pengguna) ON DELETE RESTRICT
);

-- 5. Membership (berlaku periode via kode_qr)
CREATE TABLE IF NOT EXISTS membership (
    id_membership INT AUTO_INCREMENT PRIMARY KEY,
    id_transaksi INT NOT NULL UNIQUE,
    id_anggota INT NOT NULL,
    kode_qr VARCHAR(100) NOT NULL UNIQUE,
    tanggal_mulai DATE NOT NULL,
    tanggal_kadaluarsa DATE NOT NULL,
    status ENUM('Aktif', 'Kadaluarsa') NOT NULL DEFAULT 'Aktif',
    CHECK (tanggal_kadaluarsa >= tanggal_mulai),
    CONSTRAINT fk_membership_transaksi FOREIGN KEY (id_transaksi) REFERENCES transaksi(id_transaksi) ON DELETE RESTRICT,
    CONSTRAINT fk_membership_anggota FOREIGN KEY (id_anggota) REFERENCES anggota(id_anggota) ON DELETE RESTRICT
);

-- 6. Daypass (1x kunjungan via kode_qr)
CREATE TABLE IF NOT EXISTS daypass (
    id_daypass INT AUTO_INCREMENT PRIMARY KEY,
    id_transaksi INT NOT NULL UNIQUE,
    id_anggota INT NOT NULL,
    kode_qr VARCHAR(100) NOT NULL UNIQUE,
    tanggal_berlaku DATE NOT NULL,
    status_pakai ENUM('Belum Dipakai', 'Sudah Dipakai') NOT NULL DEFAULT 'Belum Dipakai',
    CONSTRAINT fk_daypass_transaksi FOREIGN KEY (id_transaksi) REFERENCES transaksi(id_transaksi) ON DELETE RESTRICT,
    CONSTRAINT fk_daypass_anggota FOREIGN KEY (id_anggota) REFERENCES anggota(id_anggota) ON DELETE RESTRICT
);

CREATE INDEX idx_membership_anggota_exp ON membership (id_anggota, tanggal_kadaluarsa);
CREATE INDEX idx_daypass_anggota_status ON daypass (id_anggota, status_pakai);

-- Seed Data Awal (SHA-256: admin123 & kasir123)
INSERT IGNORE INTO pengguna (id_pengguna, nama_pengguna, kata_sandi_hash, peran, is_active) VALUES
(1, 'admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'Admin', TRUE),
(2, 'kasir1', 'f02b7c1e519e4fa436147f7e1399974f9510aa9c8e0cb8be29151eb540f9d214', 'Kasir', TRUE);

INSERT IGNORE INTO paket (id_paket, nama_paket, jenis_paket, durasi_hari, harga, biaya_pendaftaran, is_active) VALUES
(1, 'Daypass Harian', 'Daypass', 1, 35000.00, 0.00, TRUE),
(2, 'Membership Bulanan', 'Membership', 30, 250000.00, 50000.00, TRUE),
(3, 'Membership 3 Bulan', 'Membership', 90, 650000.00, 50000.00, TRUE);

INSERT IGNORE INTO anggota (id_anggota, nama_lengkap, nomor_telepon, email, tanggal_daftar) VALUES
(1, 'Budi Santoso', '081234567890', 'budi@fitaccess.id', CURRENT_DATE),
(2, 'Siti Aminah', '081298765432', 'siti@fitaccess.id', CURRENT_DATE);
