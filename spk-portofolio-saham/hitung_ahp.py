import numpy as np
import mysql.connector
from datetime import date

koneksi = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="db_spk_portofolio_saham"
)
cursor = koneksi.cursor()

# Urutan kriteria harus sama dengan nama di tabel `kriteria`
nama_kriteria = ['Return Prediksi', 'Risk (Volatilitas)', 'Sharpe Ratio', 'Likuiditas']

# Matriks perbandingan berpasangan (skala Saaty 1-9)
matriks = np.array([
    [1,    2,    1,    5  ],
    [1/2,  1,    1/2,  3  ],
    [1,    2,    1,    4  ],
    [1/5,  1/3,  1/4,  1  ]
])

n = len(nama_kriteria)

# Normalisasi kolom & hitung bobot
kolom_sum = matriks.sum(axis=0)
matriks_normal = matriks / kolom_sum
bobot = matriks_normal.mean(axis=1)

# Uji konsistensi
weighted_sum = matriks @ bobot
consistency_vector = weighted_sum / bobot
lambda_max = consistency_vector.mean()
CI = (lambda_max - n) / (n - 1)
RI_table = {1: 0, 2: 0, 3: 0.58, 4: 0.90, 5: 1.12}
RI = RI_table[n]
CR = CI / RI if RI != 0 else 0

print("Bobot kriteria:")
for nama, b in zip(nama_kriteria, bobot):
    print(f"  {nama}: {b:.4f}")
print(f"Lambda Max: {lambda_max:.4f}")
print(f"CI: {CI:.4f}")
print(f"CR: {CR:.4f} -> {'KONSISTEN' if CR < 0.1 else 'TIDAK KONSISTEN, perlu revisi matriks'}")

def get_id_kriteria(nama):
    cursor.execute("SELECT id_kriteria FROM kriteria WHERE nama_kriteria = %s", (nama,))
    return cursor.fetchone()[0]

tanggal_hitung = date.today().strftime('%Y-%m-%d')

for i in range(n):
    for j in range(n):
        id_baris = get_id_kriteria(nama_kriteria[i])
        id_kolom = get_id_kriteria(nama_kriteria[j])
        cursor.execute("""
            INSERT INTO matriks_ahp (id_kriteria_baris, id_kriteria_kolom, nilai)
            VALUES (%s, %s, %s)
        """, (id_baris, id_kolom, float(matriks[i][j])))

for nama, b in zip(nama_kriteria, bobot):
    id_kriteria = get_id_kriteria(nama)
    cursor.execute("""
        INSERT INTO bobot_kriteria (id_kriteria, bobot, consistency_ratio, tanggal_hitung)
        VALUES (%s, %s, %s, %s)
    """, (id_kriteria, float(b), float(CR), tanggal_hitung))

koneksi.commit()
cursor.close()
koneksi.close()