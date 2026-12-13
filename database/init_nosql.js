// FitAccess NoSQL Initialization Script (MongoDB / mongosh)
// Menyiapkan database db_fitaccess_nosql, collection presensi & activity_logs, serta index-nya.
// Jalankan lewat mongosh: mongosh --file database/init_nosql.js

db = db.getSiblingDB("db_fitaccess_nosql");

const existingCollections = db.getCollectionNames();

if (!existingCollections.includes("presensi")) {
    db.createCollection("presensi");
}
if (!existingCollections.includes("activity_logs")) {
    db.createCollection("activity_logs");
}

db.presensi.createIndex({ status_kunjungan: 1, waktu_checkin: -1 });
db.presensi.createIndex({ id_anggota: 1, status_kunjungan: 1 });
db.activity_logs.createIndex({ timestamp: -1 });

print("Inisialisasi MongoDB db_fitaccess_nosql selesai (presensi & activity_logs siap).");
