# SPK Hybrid Portofolio Saham LQ45

Sistem Pendukung Keputusan (SPK) hybrid untuk seleksi portofolio saham LQ45, menggabungkan LSTM, AHP, dan TOPSIS.

## Fitur
- **LSTM** — prediksi harga saham berdasarkan data historis
- **AHP** — pembobotan kriteria penilaian saham
- **TOPSIS** — perangkingan saham berdasarkan kriteria terbobot
- Dashboard web berbasis Flask untuk menampilkan hasil

## Struktur Project
```
├── app.py                  # Aplikasi Flask utama
├── fetch_data.py           # Ambil data saham dari Yahoo Finance
├── train_lstm.py           # Training model LSTM
├── hitung_ahp.py           # Perhitungan bobot AHP
├── hitung_topsis.py        # Perhitungan ranking TOPSIS
├── hitung_kriteria.py      # Perhitungan kriteria penilaian
├── templates/              # Template HTML (Flask/Jinja2)
└── static/                 # CSS
```

## Teknologi
- Python, Flask
- MySQL (mysql-connector-python)
- TensorFlow/Keras (LSTM)
- yfinance (data saham)
- scikit-learn

## Setup
1. Install dependencies:
   ```
   pip install flask mysql-connector-python numpy pandas scikit-learn tensorflow yfinance
   ```
2. Buat database MySQL `db_spk_portofolio_saham` dan sesuaikan kredensial di setiap file (`host`, `user`, `password`).
3. Jalankan `fetch_data.py` untuk mengambil data saham.
4. Jalankan `train_lstm.py` untuk training model prediksi.
5. Jalankan aplikasi:
   ```
   python app.py
   ```

## Catatan
Saham yang digunakan: BBCA, BBRI, BMRI, BBNI, ASII, TLKM, ICBP, ANTM, AMRT, AKRA (kode Yahoo Finance dengan suffix `.JK`).
