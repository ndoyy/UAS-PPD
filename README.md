# Credit Default - Flask (Orang 1: fondasi model + prediksi individu)

    pip install -r requirements.txt
    python train_models.py     # opsional: model sudah ada di models/. Menjalankan ulang = melatih ulang + verifikasi
    python app.py              # http://127.0.0.1:5000

## Struktur
    app.py                         # memuat otomatis semua pages/<angka>_<Nama>.py
    utils.py                       # predict(data, nama_model), load_model, FIELDS (23 isian), MODEL_NAMES
    train_models.py                # latih + simpan 6 model + verifikasi hasil = notebook
    models/*.joblib, meta.json     # 6 Pipeline (scaler+model untuk LR/KNN/NB), threshold, metrik, urutan kolom
    models/contoh.json             # 2 contoh data asli untuk tombol "Isi contoh"
    pages/1_Prediksi_Individu.py   # halaman form + hasil
    templates/, static/            # tampilan

## predict()
    from utils import predict
    predict(dict_23_kolom, "Gradient Boosting")
    # -> {"model":..., "risiko_persen": 82.5, "proba": 0.825, "threshold": 0.5, "label": "Berisiko"}

Label "Berisiko" jika proba >= threshold model. Threshold: LR 0.29, KNN 0.25, Naive Bayes 0.71 (hasil tuning di
Modeling_A); Decision Tree / Random Forest / Gradient Boosting 0.50 (UTS, tanpa tuning).

## Untuk Orang 2, 3, ... menambah halaman
Buat `pages/2_Nama.py` berisi `bp = Blueprint("nama", __name__, url_prefix="/nama")`, `NAV_TITLE = "..."`,
dan route `index`. Menu navigasi otomatis muncul; `app.py` tidak perlu diubah. Template ditaruh di `templates/`
(extends "base.html"). Pakai `from utils import predict, load_meta, load_model`.

## Orang 2: Prediksi CSV + Riwayat
    riwayat.py                     # simpan_riwayat(), baca_riwayat() -> menulis/membaca riwayat.csv
    pages/2_Prediksi_CSV.py        # unggah CSV, validasi, tabel hasil, ringkasan, unduh hasil & template
    pages/3_Riwayat.py             # tabel riwayat + filter (halaman, model, tanggal) + unduh
    templates/prediksi_csv.html, templates/riwayat.html
    riwayat.csv                    # dibuat otomatis saat prediksi pertama

Untuk Orang 1, cukup tambahkan dua baris di `pages/1_Prediksi_Individu.py`:

    from riwayat import simpan_riwayat
    ...
    result = predict(values, nama_model)
    simpan_riwayat(result, sumber="Prediksi Individu")

Satu prediksi = satu baris riwayat: waktu, sumber, model, jumlah_nasabah, jumlah_berisiko, risiko_persen, label,
keterangan. Untuk unggahan CSV, risiko_persen = rata-rata semua baris dan keterangan = nama file.

## Catatan
- Flask memuat font dari Google Fonts (butuh internet; tanpa internet tampilan memakai font cadangan).
- Jangan ubah urutan 23 kolom; urutannya disimpan di meta.json dan dipakai predict().
