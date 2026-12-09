"""Halaman 4 - Dashboard: gambaran data, perbandingan 6 model, ROC, dan fitur paling berpengaruh (Orang 3).

Angka metrik dibaca dari models/meta.json (model yang benar-benar dipakai aplikasi). Grafik dibaca dari
data/dashboard.json, yang dibuat oleh `python build_dashboard_data.py`.
"""
import json

from flask import Blueprint, render_template, request

import charts
from utils import BASE_DIR, MODEL_NAMES, load_meta

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")
NAV_TITLE = "Dashboard"

_cache = {}


def _data():
    if "d" not in _cache:
        path = BASE_DIR / "data" / "dashboard.json"
        if not path.exists():
            raise FileNotFoundError("data/dashboard.json belum ada. Jalankan dulu: python build_dashboard_data.py")
        _cache["d"] = json.loads(path.read_text())
    return _cache["d"]


@bp.route("/")
def index():
    d, meta = _data(), load_meta()
    ms = meta["models"]
    base = d["pct_default"]
    urut = sorted(MODEL_NAMES, key=lambda n: -ms[n]["roc_auc"])
    terbaik = urut[0]

    # tabel metrik: tandai nilai tertinggi tiap kolom
    kolom = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    best = {k: max(ms[n][k] for n in MODEL_NAMES) for k in kolom}
    tabel = [dict(nama=n, thr=ms[n]["threshold"], **{k: ms[n][k] for k in kolom},
                  top={k: ms[n][k] == best[k] for k in kolom}) for n in urut]

    # confusion matrix untuk model pilihan (default: model terbaik)
    pilih = request.args.get("model", terbaik)
    if pilih not in MODEL_NAMES:
        pilih = terbaik
    (tn, fp), (fn, tp) = d["cm"][pilih]
    cm = dict(tn=tn, fp=fp, fn=fn, tp=tp, recall=tp / (tp + fn), precision=tp / (tp + fp) if tp + fp else 0,
              total_gagal=tp + fn, thr=ms[pilih]["threshold"])

    pay1 = [i for i in d["by_pay1"] if i["n"] >= 100]  # buang kelompok sangat kecil (PAY_1 = 5-8)
    gb_imp = [(k, v) for k, v in d["importance"]["Gradient Boosting"]]
    lr_imp = [(k, v) for k, v in d["importance"]["Logistic Regression"]]
    top_pay1 = d["importance"]["Gradient Boosting"][0][1] * 100

    charts_ = dict(
        donut=charts.donut(base, f"{charts.num(base)}%", "Proporsi nasabah gagal bayar"),
        pay1=charts.columns(pay1, baseline=base, title="Tingkat gagal bayar menurut status bayar bulan terakhir"),
        limit=charts.columns(d["by_limit"], baseline=base, title="Tingkat gagal bayar menurut limit kredit"),
        age=charts.columns(d["by_age"], baseline=base, title="Tingkat gagal bayar menurut usia"),
        edu=charts.columns(d["by_edu"], baseline=base, title="Tingkat gagal bayar menurut pendidikan"),
        auc=charts.auc_bars([(n, ms[n]["roc_auc"]) for n in urut], terbaik),
        roc=charts.roc(d["roc"]),
        gb=charts.hbars(gb_imp, "Fitur terpenting Gradient Boosting"),
        lr=charts.hbars(lr_imp, "Koefisien terbesar Logistic Regression", signed=True,
                        fmt=lambda v: ("+" if v > 0 else "") + charts.num(v, 2)),
    )
    return render_template("dashboard.html", d=d, base=base, tabel=tabel, terbaik=terbaik, ms=ms, models=MODEL_NAMES,
                           pilih=pilih, cm=cm, c=charts_, fmt=charts.num, ribuan=charts.ribuan, colors=charts.MODEL_COLORS,
                           roc_auc=d["roc"], urut=urut, top_pay1=top_pay1, n_berisiko_all=d["n_default"])
