"""Halaman 3 - Riwayat semua prediksi (dari halaman Prediksi Individu dan Prediksi CSV)."""
from datetime import date

from flask import Blueprint, Response, render_template, request

from riwayat import baca_riwayat
from utils import MODEL_NAMES

bp = Blueprint("riwayat", __name__, url_prefix="/riwayat")
NAV_TITLE = "Riwayat"


def _tanggal(teks):
    try:
        return date.fromisoformat(teks) if teks else None
    except ValueError:
        return None


def filter_riwayat(args):
    """Terapkan filter dari query string. Return (df_terfilter, filter_aktif, pesan_error)."""
    df = baca_riwayat()
    f = dict(sumber=args.get("sumber", ""), model=args.get("model", ""),
             dari=args.get("dari", ""), sampai=args.get("sampai", ""))
    error = None
    dari, sampai = _tanggal(f["dari"]), _tanggal(f["sampai"])
    if (f["dari"] and dari is None) or (f["sampai"] and sampai is None):
        error = "Format tanggal tidak valid; filter tanggal diabaikan."
    if dari and sampai and dari > sampai:
        error = "Tanggal 'dari' lebih besar dari 'sampai'; keduanya ditukar."
        dari, sampai = sampai, dari
    if f["sumber"]:
        df = df[df["sumber"] == f["sumber"]]
    if f["model"]:
        df = df[df["model"] == f["model"]]
    if dari:
        df = df[df["waktu"].dt.date >= dari]
    if sampai:
        df = df[df["waktu"].dt.date <= sampai]
    return df, f, error


@bp.route("/")
def index():
    semua = baca_riwayat()
    df, f, error = filter_riwayat(request.args)
    sumber_list = sorted(semua["sumber"].dropna().unique()) or ["Prediksi Individu", "Prediksi CSV"]
    ringkas = dict(n_catatan=len(df), n_nasabah=int(df["jumlah_nasabah"].sum()) if len(df) else 0,
                   n_berisiko=int(df["jumlah_berisiko"].sum()) if len(df) else 0)
    rows = df.assign(waktu=df["waktu"].dt.strftime("%Y-%m-%d %H:%M:%S")).to_dict("records")
    return render_template("riwayat.html", rows=rows, f=f, error=error, ringkas=ringkas, total=len(semua),
                           models=MODEL_NAMES, sumber_list=sumber_list, query=request.query_string.decode())


@bp.route("/unduh")
def unduh():
    df, _, _ = filter_riwayat(request.args)
    df = df.assign(waktu=df["waktu"].dt.strftime("%Y-%m-%d %H:%M:%S"))
    return Response("﻿" + df.to_csv(index=False), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=riwayat_{date.today():%Y%m%d}.csv"})
