import numpy as np
import pandas as pd
import mysql.connector
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense
from datetime import timedelta

WINDOW = 60

koneksi = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="db_spk_portofolio_saham"
)
cursor = koneksi.cursor()

def ambil_data_saham(id_saham):
    cursor.execute("""
        SELECT tanggal, close FROM harga_historis
        WHERE id_saham = %s ORDER BY tanggal ASC
    """, (id_saham,))
    hasil = cursor.fetchall()
    return pd.DataFrame(hasil, columns=['tanggal', 'close'])

def buat_sequence(data, window):
    X, y = [], []
    for i in range(window, len(data)):
        X.append(data[i-window:i, 0])
        y.append(data[i, 0])
    return np.array(X), np.array(y)

def latih_lstm(kode_saham, id_saham):
    df = ambil_data_saham(id_saham)
    close_prices = df['close'].astype(float).values.reshape(-1, 1)

    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled = scaler.fit_transform(close_prices)

    X, y = buat_sequence(scaled, WINDOW)
    X = X.reshape(X.shape[0], X.shape[1], 1)

    split = int(len(X) * 0.8)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    model = Sequential()
    model.add(LSTM(50, return_sequences=True, input_shape=(WINDOW, 1)))
    model.add(LSTM(50, return_sequences=False))
    model.add(Dense(25))
    model.add(Dense(1))
    model.compile(optimizer='adam', loss='mean_squared_error')

    model.fit(X_train, y_train, batch_size=16, epochs=20, verbose=0)

    pred_test = model.predict(X_test, verbose=0)
    pred_test_asli = scaler.inverse_transform(pred_test)
    y_test_asli = scaler.inverse_transform(y_test.reshape(-1, 1))

    rmse = np.sqrt(mean_squared_error(y_test_asli, pred_test_asli))
    mae = mean_absolute_error(y_test_asli, pred_test_asli)
    mape = np.mean(np.abs((y_test_asli - pred_test_asli) / y_test_asli)) * 100

    data_60_terakhir = scaled[-WINDOW:].reshape(1, WINDOW, 1)
    prediksi_scaled = model.predict(data_60_terakhir, verbose=0)
    prediksi_harga = scaler.inverse_transform(prediksi_scaled)[0][0]

    harga_terakhir = close_prices[-1][0]
    return_prediksi = ((prediksi_harga - harga_terakhir) / harga_terakhir) * 100

    tanggal_prediksi = pd.to_datetime(df['tanggal'].iloc[-1]) + timedelta(days=1)

    cursor.execute("""
        INSERT INTO prediksi_lstm (id_saham, tanggal_prediksi, return_prediksi, rmse, mae, mape)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        id_saham, tanggal_prediksi.strftime('%Y-%m-%d'),
        float(return_prediksi), float(rmse), float(mae), float(mape)
    ))
    koneksi.commit()

    print(f"{kode_saham} -> Return Prediksi: {return_prediksi:.2f}% | RMSE: {rmse:.2f} | MAE: {mae:.2f} | MAPE: {mape:.2f}%")

cursor.execute("SELECT id_saham, kode_saham FROM saham")
daftar_saham = cursor.fetchall()

for id_saham, kode_saham in daftar_saham:
    print(f"Melatih model untuk {kode_saham}...")
    latih_lstm(kode_saham, id_saham)

cursor.close()
koneksi.close()