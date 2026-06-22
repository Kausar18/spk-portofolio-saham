from flask import Flask, render_template, abort
import mysql.connector
import numpy as np

app = Flask(__name__)

def get_koneksi():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="db_spk_portofolio_saham"
    )

@app.route('/')
def dashboard():
    koneksi = get_koneksi()
    cursor = koneksi.cursor(dictionary=True)

    cursor.execute("""
        SELECT s.kode_saham, s.nama_saham, s.sektor, h.nilai_preferensi, h.ranking
        FROM hasil_topsis h
        JOIN saham s ON h.id_saham = s.id_saham
        WHERE h.periode = (SELECT MAX(periode) FROM hasil_topsis)
        ORDER BY h.ranking ASC
    """)
    hasil_ranking = cursor.fetchall()

    cursor.execute("""
        SELECT k.nama_kriteria, k.jenis, b.bobot, b.consistency_ratio
        FROM bobot_kriteria b
        JOIN kriteria k ON b.id_kriteria = k.id_kriteria
        WHERE b.tanggal_hitung = (SELECT MAX(tanggal_hitung) FROM bobot_kriteria)
    """)
    bobot_kriteria = cursor.fetchall()

    cursor.execute("""
        SELECT s.kode_saham, k.nama_kriteria, n.nilai
        FROM nilai_saham_kriteria n
        JOIN saham s ON n.id_saham = s.id_saham
        JOIN kriteria k ON n.id_kriteria = k.id_kriteria
        WHERE n.periode = (SELECT MAX(periode) FROM nilai_saham_kriteria)
        ORDER BY s.kode_saham
    """)
    detail_raw = cursor.fetchall()
    detail_kriteria = {}
    for row in detail_raw:
        detail_kriteria.setdefault(row['kode_saham'], {})[row['nama_kriteria']] = float(row['nilai'])

    cursor.close()
    koneksi.close()

    chart_data = [{'kode': s['kode_saham'], 'skor': float(s['nilai_preferensi'])} for s in hasil_ranking]

    return render_template('dashboard.html', active='dashboard',
                            hasil_ranking=hasil_ranking,
                            bobot_kriteria=bobot_kriteria,
                            detail_kriteria=detail_kriteria,
                            chart_data=chart_data)

@app.route('/historis/<kode>')
def data_historis(kode):
    koneksi = get_koneksi()
    cursor = koneksi.cursor(dictionary=True)
    cursor.execute("SELECT id_saham, kode_saham, nama_saham FROM saham WHERE kode_saham = %s", (kode,))
    saham = cursor.fetchone()
    if not saham:
        cursor.close(); koneksi.close()
        abort(404)

    cursor.execute("""
        SELECT tanggal, open, high, low, close, volume
        FROM harga_historis
        WHERE id_saham = %s
        ORDER BY tanggal DESC
    """, (saham['id_saham'],))
    data = cursor.fetchall()
    cursor.close()
    koneksi.close()

    data_asc = list(reversed(data))
    chart_tanggal = [row['tanggal'].strftime('%Y-%m-%d') for row in data_asc]
    chart_close = [float(row['close']) for row in data_asc]

    return render_template('historis.html', active='saham', saham=saham, data=data,
                            chart_tanggal=chart_tanggal, chart_close=chart_close)

@app.route('/saham')
def daftar_saham():
    koneksi = get_koneksi()
    cursor = koneksi.cursor(dictionary=True)
    cursor.execute("""
        SELECT s.id_saham, s.kode_saham, s.nama_saham, s.sektor,
               COUNT(h.id) AS jumlah_data,
               MIN(h.tanggal) AS tanggal_awal,
               MAX(h.tanggal) AS tanggal_akhir
        FROM saham s
        LEFT JOIN harga_historis h ON s.id_saham = h.id_saham
        GROUP BY s.id_saham
        ORDER BY s.kode_saham
    """)
    daftar = cursor.fetchall()
    cursor.close()
    koneksi.close()
    return render_template('saham.html', active='saham', daftar=daftar)


@app.route('/prediksi-lstm')
def prediksi_lstm():
    koneksi = get_koneksi()
    cursor = koneksi.cursor(dictionary=True)
    cursor.execute("""
        SELECT s.kode_saham, s.nama_saham, p.tanggal_prediksi, p.return_prediksi,
               p.rmse, p.mae, p.mape
        FROM prediksi_lstm p
        JOIN saham s ON p.id_saham = s.id_saham
        WHERE p.id IN (SELECT MAX(id) FROM prediksi_lstm GROUP BY id_saham)
        ORDER BY p.return_prediksi DESC
    """)
    data = cursor.fetchall()
    cursor.close()
    koneksi.close()
    return render_template('prediksi_lstm.html', active='lstm', data=data)

@app.route('/ahp')
def ahp():
    koneksi = get_koneksi()
    cursor = koneksi.cursor(dictionary=True)

    cursor.execute("SELECT id_kriteria, nama_kriteria, jenis FROM kriteria ORDER BY id_kriteria")
    daftar_kriteria = cursor.fetchall()

    cursor.execute("SELECT id_kriteria_baris, id_kriteria_kolom, nilai FROM matriks_ahp ORDER BY id DESC LIMIT 16")
    matriks_raw = cursor.fetchall()
    matriks_dict = {(r['id_kriteria_baris'], r['id_kriteria_kolom']): float(r['nilai']) for r in matriks_raw}

    matriks_tampil = []
    for baris in daftar_kriteria:
        row = {'nama': baris['nama_kriteria'], 'nilai': []}
        for kolom in daftar_kriteria:
            row['nilai'].append(matriks_dict.get((baris['id_kriteria'], kolom['id_kriteria']), 0))
        matriks_tampil.append(row)

    cursor.execute("""
        SELECT k.nama_kriteria, k.jenis, b.bobot, b.consistency_ratio
        FROM bobot_kriteria b
        JOIN kriteria k ON b.id_kriteria = k.id_kriteria
        WHERE b.tanggal_hitung = (SELECT MAX(tanggal_hitung) FROM bobot_kriteria)
    """)
    bobot_kriteria = cursor.fetchall()

    cursor.close()
    koneksi.close()
    return render_template('ahp.html', active='ahp',
                            daftar_kriteria=daftar_kriteria,
                            matriks_tampil=matriks_tampil,
                            bobot_kriteria=bobot_kriteria)

@app.route('/topsis')
def topsis():
    koneksi = get_koneksi()
    cursor = koneksi.cursor(dictionary=True)

    cursor.execute("SELECT id_saham, kode_saham FROM saham ORDER BY id_saham")
    daftar_saham = cursor.fetchall()
    cursor.execute("SELECT id_kriteria, nama_kriteria, jenis FROM kriteria ORDER BY id_kriteria")
    daftar_kriteria = cursor.fetchall()

    bobot_dict = {}
    for k in daftar_kriteria:
        cursor.execute("""
            SELECT bobot FROM bobot_kriteria
            WHERE id_kriteria = %s ORDER BY tanggal_hitung DESC LIMIT 1
        """, (k['id_kriteria'],))
        bobot_dict[k['id_kriteria']] = float(cursor.fetchone()['bobot'])

    matriks = []
    for s in daftar_saham:
        baris = []
        for k in daftar_kriteria:
            cursor.execute("""
                SELECT nilai FROM nilai_saham_kriteria
                WHERE id_saham = %s AND id_kriteria = %s
                ORDER BY periode DESC LIMIT 1
            """, (s['id_saham'], k['id_kriteria']))
            baris.append(float(cursor.fetchone()['nilai']))
        matriks.append(baris)
    matriks = np.array(matriks)

    penyebut = np.sqrt((matriks ** 2).sum(axis=0))
    matriks_normal = matriks / penyebut
    bobot_array = np.array([bobot_dict[k['id_kriteria']] for k in daftar_kriteria])
    matriks_terbobot = matriks_normal * bobot_array

    A_plus, A_minus = [], []
    for idx, k in enumerate(daftar_kriteria):
        kolom = matriks_terbobot[:, idx]
        if k['jenis'] == 'benefit':
            A_plus.append(kolom.max()); A_minus.append(kolom.min())
        else:
            A_plus.append(kolom.min()); A_minus.append(kolom.max())
    A_plus, A_minus = np.array(A_plus), np.array(A_minus)

    D_plus = np.sqrt(((matriks_terbobot - A_plus) ** 2).sum(axis=1))
    D_minus = np.sqrt(((matriks_terbobot - A_minus) ** 2).sum(axis=1))
    V = D_minus / (D_plus + D_minus)

    urutan = np.argsort(-V)
    hasil = []
    for rank, idx in enumerate(urutan, start=1):
        hasil.append({
            'kode_saham': daftar_saham[idx]['kode_saham'],
            'matriks': matriks[idx].tolist(),
            'normal': matriks_normal[idx].tolist(),
            'terbobot': matriks_terbobot[idx].tolist(),
            'd_plus': float(D_plus[idx]),
            'd_minus': float(D_minus[idx]),
            'preferensi': float(V[idx]),
            'rank': rank
        })

    cursor.close()
    koneksi.close()
    return render_template('topsis.html', active='topsis',
                            daftar_kriteria=daftar_kriteria,
                            hasil=hasil,
                            A_plus=A_plus.tolist(),
                            A_minus=A_minus.tolist())

if __name__ == '__main__':
    app.run(debug=True)