import numpy as np
import pandas as pd
import mysql.connector
from datetime import date

koneksi = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="db_spk_portofolio_saham"
)
cursor = koneksi.cursor()

periode = date.today().strftime('%Y-%m-%d')

cursor.execute("SELECT id_saham, kode_saham FROM saham ORDER BY id_saham")
daftar_saham = cursor.fetchall()

cursor.execute("SELECT id_kriteria, nama_kriteria, jenis FROM kriteria ORDER BY id_kriteria")
daftar_kriteria = cursor.fetchall()

# Ambil bobot kriteria terbaru
bobot_dict = {}
for id_k, nama_k, jenis_k in daftar_kriteria:
    cursor.execute("""
        SELECT bobot FROM bobot_kriteria
        WHERE id_kriteria = %s ORDER BY tanggal_hitung DESC LIMIT 1
    """, (id_k,))
    bobot_dict[id_k] = float(cursor.fetchone()[0])

# Bangun matriks keputusan (saham x kriteria)
matriks = []
for id_saham, kode_saham in daftar_saham:
    baris = []
    for id_k, nama_k, jenis_k in daftar_kriteria:
        cursor.execute("""
            SELECT nilai FROM nilai_saham_kriteria
            WHERE id_saham = %s AND id_kriteria = %s
            ORDER BY periode DESC LIMIT 1
        """, (id_saham, id_k))
        nilai = float(cursor.fetchone()[0])
        baris.append(nilai)
    matriks.append(baris)

matriks = np.array(matriks)

# Normalisasi (vector normalization)
penyebut = np.sqrt((matriks ** 2).sum(axis=0))
matriks_normal = matriks / penyebut

# Matriks terbobot
bobot_array = np.array([bobot_dict[id_k] for id_k, _, _ in daftar_kriteria])
matriks_terbobot = matriks_normal * bobot_array

# Solusi ideal positif (A+) dan negatif (A-)
A_plus, A_minus = [], []
for idx, (id_k, nama_k, jenis_k) in enumerate(daftar_kriteria):
    kolom = matriks_terbobot[:, idx]
    if jenis_k == 'benefit':
        A_plus.append(kolom.max()); A_minus.append(kolom.min())
    else:
        A_plus.append(kolom.min()); A_minus.append(kolom.max())
A_plus, A_minus = np.array(A_plus), np.array(A_minus)

# Jarak ke solusi ideal & nilai preferensi
D_plus = np.sqrt(((matriks_terbobot - A_plus) ** 2).sum(axis=1))
D_minus = np.sqrt(((matriks_terbobot - A_minus) ** 2).sum(axis=1))
V = D_minus / (D_plus + D_minus)

hasil = pd.DataFrame({
    'kode_saham': [k for _, k in daftar_saham],
    'id_saham': [i for i, _ in daftar_saham],
    'nilai_preferensi': V
})
hasil['ranking'] = hasil['nilai_preferensi'].rank(ascending=False).astype(int)
hasil = hasil.sort_values('ranking')

print(hasil[['ranking', 'kode_saham', 'nilai_preferensi']].to_string(index=False))

for _, row in hasil.iterrows():
    cursor.execute("""
        INSERT INTO hasil_topsis (id_saham, nilai_preferensi, ranking, periode)
        VALUES (%s, %s, %s, %s)
    """, (int(row['id_saham']), float(row['nilai_preferensi']), int(row['ranking']), periode))

koneksi.commit()
cursor.close()
koneksi.close()