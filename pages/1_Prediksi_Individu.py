"""Halaman 1 - Prediksi risiko gagal bayar satu nasabah (form 23 isian)."""
import json

from flask import Blueprint, render_template, request

from utils import FIELDS, GROUPS, MODELS_DIR, MODEL_NAMES, PAY_HELP, load_meta, predict

bp = Blueprint("prediksi_individu", __name__, url_prefix="/prediksi")
NAV_TITLE = "Prediksi Individu"


def jelaskan(r: dict, meta: dict) -> list:
    """Penjelasan singkat arti angka hasil prediksi."""
    m = meta["models"][r["model"]]
    p, thr, base = r["risiko_persen"], r["threshold"] * 100, meta["base_rate"] * 100
    teks = [f"Angka {p:.1f}% adalah perkiraan peluang nasabah ini gagal bayar bulan depan. Artinya, dari 100 nasabah "
            f"dengan profil serupa, sekitar {round(p)} diperkirakan gagal bayar. Sebagai pembanding, rata-rata di data latih: {base:.1f}%."]
    if r["label"] == "Berisiko":
        teks.append(f"Label Berisiko karena {p:.1f}% sudah mencapai batas keputusan {r['model']} ({thr:.0f}%).")
    else:
        teks.append(f"Label Aman karena {p:.1f}% masih di bawah batas keputusan {r['model']} ({thr:.0f}%). "
                    "Aman berarti belum melewati batas, bukan jaminan pasti lancar.")
    if round(thr) != 50:
        teks.append(f"Batas ini bukan 50% karena disetel di notebook Modeling A agar F1 kelas gagal bayar maksimal "
                    f"(model dilatih pada data yang hanya ~{base:.0f}% gagal bayar).")
    if m.get("note"):
        teks.append(m["note"])
    return teks


@bp.route("/", methods=["GET", "POST"])
def index():
    meta = load_meta()
    values = {f["name"]: f["default"] for f in FIELDS}
    nama_model, result, semua, error, penjelasan = meta["default_model"], None, None, None, None
    if request.method == "POST":
        nama_model = request.form.get("model", nama_model)
        try:
            for f in FIELDS:
                values[f["name"]] = float(request.form[f["name"]])
            result = predict(values, nama_model)
            penjelasan = jelaskan(result, meta)
            semua = [predict(values, n) for n in MODEL_NAMES]
        except (KeyError, ValueError):
            error = "Semua 23 isian wajib diisi dengan angka yang valid."
    contoh = json.loads((MODELS_DIR / "contoh.json").read_text())
    return render_template("prediksi_individu.html", fields=FIELDS, groups=GROUPS, values=values, models=MODEL_NAMES,
                           nama_model=nama_model, result=result, semua=semua, penjelasan=penjelasan, error=error,
                           contoh=contoh, pay_help=PAY_HELP)
