import yfinance as yf
import mysql.connector

# Kode saham Yahoo Finance pakai suffix .JK untuk emiten Indonesia
daftar_saham = ['BBCA.JK', 'BBRI.JK', 'BMRI.JK', 'BBNI.JK', 'ASII.JK',
                 'TLKM.JK', 'ICBP.JK', 'ANTM.JK', 'AMRT.JK', 'AKRA.JK']

koneksi = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="db_spk_portofolio_saham"
)
cursor = koneksi.cursor()

def get_id_saham(kode):
    kode_db = kode.replace('.JK', '')
    cursor.execute("SELECT id_saham FROM saham WHERE kode_saham = %s", (kode_db,))
    hasil = cursor.fetchone()
    return hasil[0] if hasil else None

def fetch_dan_simpan(kode, periode="5y"):
    id_saham = get_id_saham(kode)
    if not id_saham:
        print(f"Saham {kode} tidak ditemukan di database")
        return

    ticker = yf.Ticker(kode)
    data = ticker.history(period=periode, interval="1d")

    for tanggal, row in data.iterrows():
        cursor.execute("""
            INSERT INTO harga_historis (id_saham, tanggal, open, high, low, close, volume)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                open = VALUES(open), high = VALUES(high),
                low = VALUES(low), close = VALUES(close), volume = VALUES(volume)
        """, (
            id_saham,
            tanggal.strftime('%Y-%m-%d'),
            float(row['Open']), float(row['High']),
            float(row['Low']), float(row['Close']),
            int(row['Volume'])
        ))
    koneksi.commit()
    print(f"Data {kode} berhasil disimpan: {len(data)} baris")

for kode in daftar_saham:
    fetch_dan_simpan(kode)

cursor.close()
koneksi.close()