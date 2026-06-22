import pandas as pd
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

periode = date.today().strftime('%Y-%m-%d')

def get_id_kriteria(nama):
    cursor.execute("SELECT id_kriteria FROM kriteria WHERE nama_kriteria = %s", (nama,))
    return cursor.fetchone()[0]

id_return = get_id_kriteria('Return Prediksi')
id_risk = get_id_kriteria('Risk (Volatilitas)')
id_sharpe = get_id_kriteria('Sharpe Ratio')
id_likuiditas = get_id_kriteria('Likuiditas')

def simpan_nilai(id_saham, id_kriteria, nilai):
    cursor.execute("""
        INSERT INTO nilai_saham_kriteria (id_saham, id_kriteria, nilai, periode)
        VALUES (%s, %s, %s, %s)
    """, (id_saham, id_kriteria, float(nilai), periode))

cursor.execute("SELECT id_saham, kode_saham FROM saham")
daftar_saham = cursor.fetchall()

for id_saham, kode_saham in daftar_saham:
    cursor.execute("""
        SELECT close, volume FROM harga_historis
        WHERE id_saham = %s ORDER BY tanggal ASC
    """, (id_saham,))
    data = cursor.fetchall()
    df = pd.DataFrame(data, columns=['close', 'volume']).astype(float)

    daily_return = df['close'].pct_change().dropna()

    # Risk = std deviasi return harian (dalam persen)
    risk = daily_return.std() * 100

    # Sharpe Ratio (risk free rate diasumsikan 0, dianualisasi 252 hari trading)
    sharpe = (daily_return.mean() / daily_return.std()) * np.sqrt(252)

    # Likuiditas = rata-rata volume harian
    likuiditas = df['volume'].mean()

    # Return prediksi dari hasil LSTM
    cursor.execute("""
        SELECT return_prediksi FROM prediksi_lstm
        WHERE id_saham = %s ORDER BY tanggal_prediksi DESC LIMIT 1
    """, (id_saham,))
    return_prediksi = cursor.fetchone()[0]

    simpan_nilai(id_saham, id_return, return_prediksi)
    simpan_nilai(id_saham, id_risk, risk)
    simpan_nilai(id_saham, id_sharpe, sharpe)
    simpan_nilai(id_saham, id_likuiditas, likuiditas)

    print(f"{kode_saham} -> Return: {float(return_prediksi):.2f}% | Risk: {risk:.2f}% | Sharpe: {sharpe:.2f} | Likuiditas: {likuiditas:,.0f}")

koneksi.commit()
cursor.close()
koneksi.close()