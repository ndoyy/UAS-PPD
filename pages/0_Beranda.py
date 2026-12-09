"""Halaman 0 - Beranda: penjelasan singkat proyek dan petunjuk memakai website (Orang 3)."""
from flask import Blueprint, render_template

from charts import num, ribuan
from utils import MODEL_NAMES, load_meta

bp = Blueprint("beranda", __name__, url_prefix="/beranda")
NAV_TITLE = "Beranda"


@bp.route("/")
def index():
    meta = load_meta()
    ms = meta["models"]
    terbaik = max(MODEL_NAMES, key=lambda n: ms[n]["roc_auc"])
    return render_template("beranda.html", meta=meta, ms=ms, terbaik=terbaik, n_model=len(MODEL_NAMES),
                           n_fitur=len(meta["features"]), n_total=meta["n_train"] + meta["n_test"],
                           base=meta["base_rate"] * 100, num=num, ribuan=ribuan)
