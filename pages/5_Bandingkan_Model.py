"""Halaman 5 - Bandingkan Model: satu nasabah diprediksi oleh 2 sampai 6 model sekaligus (Orang 4)."""
import json

from flask import Blueprint, render_template, request

from charts import num
from riwayat import simpan_riwayat
from utils import FIELDS, GROUPS, MODELS_DIR, MODEL_NAMES, PAY_HELP, load_meta, predict

bp = Blueprint("bandingkan", __name__, url_prefix="/bandingkan")
NAV_TITLE = "Bandingkan Model"

MIN_MODEL = 2

# Ringkasan kelebihan dan kekurangan, mengacu pada metrik data uji hasil UTS (models/meta.json)
PROFIL = {
    "Logistic Regression": dict(
        kelebihan="Sederhana dan mudah dijelaskan: arah pengaruh tiap fitur terbaca dari koefisiennya.",
        kekurangan="Hanya menangkap hubungan yang cenderung lurus, ROC-AUC di bawah model ensemble."),
    "KNN": dict(
        kelebihan="Seimbang antara menemukan nasabah gagal bayar dan ketepatan tuduhan (F1 termasuk tinggi).",
        kekurangan="Harus membandingkan dengan seluruh data latih, sehingga prediksinya relatif lambat."),
    "Naive Bayes": dict(
        kelebihan="Paling banyak menangkap nasabah yang benar-benar gagal bayar (recall dan F1 tertinggi).",
        kekurangan="Terlalu percaya diri (sering mendekati 0% atau 100%), dan lebih banyak salah menandai nasabah lancar."),
    "Decision Tree": dict(
        kelebihan="Keputusannya berupa aturan jika-maka, cara kerjanya paling mudah dipahami.",
        kekurangan="Tanpa batas kedalaman cenderung overfit; metriknya paling rendah di antara enam model."),
    "Random Forest": dict(
        kelebihan="Gabungan banyak pohon, jauh lebih stabil daripada satu Decision Tree.",
        kekurangan="Recall rendah pada batas 50%, banyak nasabah gagal bayar yang lolos."),
    "Gradient Boosting": dict(
        kelebihan="Terbaik memisahkan nasabah berisiko dan lancar (ROC-AUC, accuracy, precision tertinggi).",
        kekurangan="Recall paling rendah pada batas 50%: jarang salah tuduh, tetapi banyak yang terlewat."),
}


def baca_form(form) -> dict:
    """Ambil 23 isian dari form. Raise ValueError jika kosong, bukan angka, atau di luar rentang."""
    values, salah = {}, []
    for f in FIELDS:
        try:
            v = float(form.get(f["name"], ""))
        except ValueError:
            salah.append(f["label"])
            continue
        # perbandingan berantai juga menolak nan dan inf
        sah = v in f["options"] if f["kind"] == "select" else f["min"] <= v <= f["max"]
        if sah:
            values[f["name"]] = v
        else:
            salah.append(f["label"])
    if salah:
        raise ValueError("Isian kosong atau di luar rentang: " + ", ".join(salah) + ".")
    return values


def kesimpulan(hasil: list) -> str:
    n, n_risk = len(hasil), sum(r["label"] == "Berisiko" for r in hasil)
    if n_risk == n:
        return f"Semua {n} model sepakat: nasabah ini Berisiko."
    if n_risk == 0:
        return f"Semua {n} model sepakat: nasabah ini Aman."
    return f"Model tidak sepakat: {n_risk} dari {n} menilai Berisiko, {n - n_risk} menilai Aman."


@bp.route("/", methods=["GET", "POST"])
def index():
    meta = load_meta()
    contoh = json.loads((MODELS_DIR / "contoh.json").read_text())
    values = {f["name"]: f["default"] for f in FIELDS}
    dipilih, hasil, ringkas, error = list(MODEL_NAMES), None, None, None

    if request.method == "POST":
        pilihan = request.form.getlist("model")
        dipilih = [m for m in MODEL_NAMES if m in pilihan]  # buang duplikat dan nama tak dikenal
        for f in FIELDS:  # kembalikan isian pengguna ke form, juga saat ada error
            values[f["name"]] = request.form.get(f["name"], "")
        try:
            if len(dipilih) < MIN_MODEL:
                raise ValueError(f"Pilih minimal {MIN_MODEL} model untuk dibandingkan.")
            data = baca_form(request.form)
            hasil = [predict(data, n) for n in dipilih]
            ringkas = kesimpulan(hasil)
            for r in hasil:
                simpan_riwayat(r, sumber=NAV_TITLE)
        except ValueError as e:
            error = str(e)

    ms = meta["models"]
    metrik = [("roc_auc", "ROC-AUC"), ("accuracy", "Accuracy"), ("precision", "Precision"),
              ("recall", "Recall"), ("f1", "F1")]
    tertinggi = {k: max(ms[n][k] for n in MODEL_NAMES) for k, _ in metrik}
    profil = [dict(nama=n, dipilih=n in dipilih, **PROFIL[n],
                   metrik=[dict(label=label, nilai=num(ms[n][k], 3), top=ms[n][k] == tertinggi[k]) for k, label in metrik])
              for n in MODEL_NAMES]

    return render_template("bandingkan_model.html", fields=FIELDS, groups=GROUPS, values=values, models=MODEL_NAMES,
                           dipilih=dipilih, hasil=hasil, ringkas=ringkas, error=error, contoh=contoh,
                           profil=profil, ms=ms, pay_help=PAY_HELP, min_model=MIN_MODEL, num=num)
