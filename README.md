# Credit Risk Monitor: Pendeteksi Nasabah Berpotensi Gagal Bayar Kartu Kredit

Website (Flask) untuk memprediksi apakah seorang nasabah kartu kredit berpotensi **gagal bayar pada bulan berikutnya**,
memakai model machine learning yang dikembangkan pada proyek UTS Penambangan Data. Proyek UAS ini berfokus pada
*deployment*: membungkus model menjadi aplikasi web yang bisa dipakai dan didemonstrasikan.

- **Dataset:** [Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) (UCI),
  nasabah kartu kredit di Taiwan, 29.965 baris setelah pembersihan, 23 fitur, 22,1% gagal bayar.
- **Rujukan:** Yeh & Lien (2009), *The comparisons of data mining techniques for the predictive accuracy of probability of
  default of credit card clients*, Expert Systems with Applications.
- **Model:** Logistic Regression, KNN, Naive Bayes, Decision Tree, Random Forest, Gradient Boosting.
  Model terbaik berdasarkan ROC-AUC adalah Gradient Boosting (0,7723), dan ini model default aplikasi.

## Halaman website

| Halaman | Alamat | Fungsi |
|---|---|---|
| Beranda | `/beranda/` | Penjelasan proyek, cara memakai website, daftar model, keterbatasan |
| Prediksi Individu | `/prediksi/` | Isi 23 data satu nasabah, pilih model, lihat peluang gagal bayar dan label Aman/Berisiko |
| Prediksi CSV | `/prediksi-csv/` | Unggah CSV banyak nasabah, validasi, tabel hasil, unduh hasil dan template |
| Riwayat | `/riwayat/` | Catatan semua prediksi (waktu, model, hasil) dengan filter dan unduh |
| Dashboard | `/dashboard/` | Gambaran data, perbandingan 6 model, kurva ROC, confusion matrix, fitur paling berpengaruh |
| Bandingkan Model | `/bandingkan/` | Satu nasabah diprediksi 2 sampai 6 model berdampingan, plus kelebihan tiap model |

## Cara menjalankan

    pip install -r requirements.txt
    python app.py              # buka http://127.0.0.1:5000

Model sudah tersimpan di `models/`, jadi tidak perlu melatih ulang. Dua skrip opsional:

    python train_models.py            # latih ulang 6 model + verifikasi hasilnya sama dengan notebook
    python build_dashboard_data.py    # buat ulang data/dashboard.json (jalankan jika model dilatih ulang)

Versi `scikit-learn` dikunci di `requirements.txt` sama dengan saat model disimpan, supaya model bisa dimuat tanpa error.

Butuh Python 3.12 atau lebih baru.

## Deploy online (Render)

1. Masuk ke [render.com](https://render.com) memakai akun GitHub.
2. Pilih **New > Web Service > Public Git Repository**, isi `https://github.com/ndoyy/UAS-PPD`.
3. Isi Build Command `pip install -r requirements.txt`, Start Command `gunicorn app:app --workers 1 --threads 4 --timeout 120`,
   pilih paket **Free**, lalu tambahkan environment variable `PYTHON_VERSION=3.12.8` dan `TZ=Asia/Jakarta`.

Pengaturan yang sama tersimpan di `render.yaml` (untuk **New > Blueprint**, khusus pemilik repo).

Catatan paket gratis: server tidur setelah sekitar 15 menit tidak dipakai (buka website beberapa menit sebelum demo),
dan `riwayat.csv` terhapus setiap server dimulai ulang.

## Cadangan demo

Tangkapan layar semua halaman ada di `cadangan_demo/`. Tanpa internet, aplikasi juga bisa dijalankan lokal dengan `python app.py`.

## Struktur folder

    app.py                       # memuat otomatis semua pages/<angka>_<Nama>.py dan membuat menu
    utils.py                     # predict(), load_model(), FIELDS (23 isian), MODEL_NAMES
    riwayat.py                   # simpan_riwayat(), baca_riwayat() -> riwayat.csv
    charts.py                    # grafik SVG untuk Dashboard (tanpa library tambahan)
    train_models.py              # melatih dan menyimpan 6 model
    build_dashboard_data.py      # membuat data/dashboard.json
    pages/                       # satu file per halaman (0_Beranda, 1_Prediksi_Individu, ...)
    templates/, static/          # tampilan (HTML dan CSS)
    models/                      # 6 file .joblib, meta.json (threshold, metrik, urutan kolom), contoh.json
    data/                        # credit_default_clean.csv, dashboard.json

## Pembagian tugas

| Anggota | Tugas | File utama |
|---|---|---|
| Orang 1 | Menyimpan model dari notebook UTS, fungsi `predict()`, halaman Prediksi Individu | `train_models.py`, `utils.py`, `models/`, `pages/1_Prediksi_Individu.py` |
| Orang 2 | Halaman Prediksi CSV (unggah, validasi, hasil, unduh) dan halaman Riwayat | `pages/2_Prediksi_CSV.py`, `pages/3_Riwayat.py`, `riwayat.py` |
| Orang 3 | Halaman Beranda, halaman Dashboard, dan README | `pages/0_Beranda.py`, `pages/4_Dashboard.py`, `charts.py`, `build_dashboard_data.py`, `README.md` |
| Orang 4 | Halaman Bandingkan Model, `requirements.txt`, deployment online, dan cadangan demo | `pages/5_Bandingkan_Model.py`, `requirements.txt` |

Semua anggota juga menyiapkan slide untuk halamannya, saling menguji halaman, dan ikut latihan presentasi.

## Catatan untuk pengembang

**Memakai `predict()`**

    from utils import predict
    predict(dict_23_kolom, "Gradient Boosting")
    # -> {"model": ..., "risiko_persen": 82.5, "proba": 0.825, "threshold": 0.5, "label": "Berisiko"}

Label "Berisiko" jika `proba >= threshold` model. Threshold: Logistic Regression 0,29, KNN 0,25, Naive Bayes 0,71
(hasil tuning di notebook Modeling A); Decision Tree, Random Forest, dan Gradient Boosting 0,50 (UTS, tanpa tuning).

**Menambah halaman baru.** Buat `pages/<angka>_<Nama>.py` berisi `bp = Blueprint("nama", __name__, url_prefix="/nama")`,
`NAV_TITLE = "..."`, dan route `index`. Menu muncul otomatis, `app.py` tidak perlu diubah. Template ditaruh di `templates/`
dan memakai `{% extends "base.html" %}`.

**Riwayat.** Setiap prediksi dicatat lewat `simpan_riwayat(result, sumber="...")` menjadi satu baris di `riwayat.csv`
(waktu, sumber, model, jumlah nasabah, jumlah berisiko, risiko, label, keterangan). File dibuat otomatis saat prediksi pertama.

**Hal yang perlu diperhatikan**
- Jangan ubah urutan 23 kolom; urutannya disimpan di `models/meta.json` dan dipakai `predict()`.
- Metrik di Dashboard dibaca dari `models/meta.json`, jadi selalu sama dengan model yang dipakai aplikasi.
- Font dimuat dari Google Fonts (butuh internet). Tanpa internet tampilan memakai font cadangan, grafik tetap tampil.
- Model mengenali pola dari data, bukan sebab-akibat. Hasil prediksi adalah alat bantu, bukan keputusan akhir.