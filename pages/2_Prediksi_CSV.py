"""Halaman 2 - Prediksi risiko gagal bayar banyak nasabah sekaligus dari file CSV."""
import io
import json
import re
import tempfile
import uuid
from pathlib import Path

import pandas as pd
from flask import Blueprint, Response, abort, render_template, request, send_file

from riwayat import simpan_riwayat
from utils import FIELDS, MODEL_NAMES, MODELS_DIR, PAY_HELP, load_meta, load_model

bp = Blueprint("prediksi_csv", __name__, url_prefix="/prediksi-csv")
NAV_TITLE = "Prediksi CSV"

MAX_BYTES = 5 * 1024 * 1024   # 5 MB
MAX_BARIS = 20000
TAMPIL_MAKS = 500             # baris yang ditampilkan di tabel (file unduhan tetap berisi semua)
HASIL_DIR = Path(tempfile.gettempdir()) / "credit_risk_hasil_csv"
FIELD_BY_NAME = {f["name"]: f for f in FIELDS}


class FileTidakValid(Exception):
    """Kesalahan pada file unggahan; pesannya aman ditampilkan ke pengguna."""

    def __init__(self, pesan: list):
        super().__init__("\n".join(pesan))
        self.pesan = pesan


# ---------------------------------------------------------------- baca & validasi
def baca_csv(raw: bytes) -> pd.DataFrame:
    """Bytes -> DataFrame (semua sel sebagai teks). Pemisah koma atau titik koma dideteksi otomatis."""
    try:
        teks = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        teks = raw.decode("latin-1")  # file dari Excel lama; latin-1 tidak pernah gagal
    if not teks.strip():
        raise FileTidakValid(["File kosong. Unduh template CSV untuk melihat format yang benar."])
    baris_pertama = teks.splitlines()[0]
    sep = ";" if baris_pertama.count(";") > baris_pertama.count(",") else ","
    try:
        df = pd.read_csv(io.StringIO(teks), sep=sep, dtype=str, keep_default_na=False, skipinitialspace=True)
    except pd.errors.ParserError as e:
        m = re.search(r"line (\d+)", str(e))
        lokasi = f" di baris {m.group(1)}" if m else ""
        raise FileTidakValid([f"Format CSV rusak{lokasi}: jumlah kolom tidak sama dengan header. "
                              "Pastikan setiap baris punya jumlah kolom yang sama."])
    except pd.errors.EmptyDataError:
        raise FileTidakValid(["File kosong. Unduh template CSV untuk melihat format yang benar."])
    return df


def _ringkas_baris(nomor: list, maks: int = 5) -> str:
    teks = ", ".join(str(n) for n in nomor[:maks])
    return teks + (f", dan {len(nomor) - maks} baris lain" if len(nomor) > maks else "")


def validasi(df: pd.DataFrame, features: list) -> pd.DataFrame:
    """Cek kolom & nilai. Return DataFrame fitur (float, urutan = training). Raise FileTidakValid jika ada masalah."""
    # Nama kolom: abaikan spasi & huruf besar/kecil ("limit_bal " dianggap LIMIT_BAL)
    norm = [str(c).strip().upper() for c in df.columns]
    dobel = sorted({c for c in norm if norm.count(c) > 1 and c in features})
    if dobel:
        raise FileTidakValid([f"Kolom muncul lebih dari sekali: {', '.join(dobel)}. Hapus salah satunya."])
    kurang = [c for c in features if c not in norm]
    if kurang:
        pesan = [f"Kolom wajib belum ada ({len(kurang)} dari {len(features)}): {', '.join(kurang)}."]
        if len(df.columns) == 1:
            pesan.append("File hanya terbaca 1 kolom. Pastikan pemisahnya koma (,) atau titik koma (;).")
        pesan.append("Gunakan nama kolom persis seperti di template CSV.")
        raise FileTidakValid(pesan)
    if len(df) == 0:
        raise FileTidakValid(["File hanya berisi header, belum ada data nasabah."])
    if len(df) > MAX_BARIS:
        raise FileTidakValid([f"File berisi {len(df):,} baris, maksimal {MAX_BARIS:,} baris per unggahan. "
                              "Pecah file menjadi beberapa bagian."])

    asli = dict(zip(norm, df.columns))
    X = pd.DataFrame(index=df.index)
    pesan = []
    pay_salah = False
    nomor_file = df.index + 2  # baris 1 = header
    for c in features:
        f = FIELD_BY_NAME[c]
        n_pesan = len(pesan)
        status_bayar = c.startswith("PAY_") and not c.startswith("PAY_AMT")  # PAY_1..PAY_6
        teks = df[asli[c]].astype(str).str.strip().str.replace(",", ".", regex=False)  # "1500,5" -> 1500.5
        angka = pd.to_numeric(teks, errors="coerce")
        kosong = teks.eq("")
        bukan_angka = angka.isna() & ~kosong
        if kosong.any():
            pesan.append(f"{c}: ada sel kosong di baris {_ringkas_baris(list(nomor_file[kosong]))}.")
        if bukan_angka.any():
            contoh = teks[bukan_angka].iloc[0]
            pesan.append(f"{c}: nilai bukan angka (mis. \"{contoh}\") di baris {_ringkas_baris(list(nomor_file[bukan_angka]))}.")
        ada = angka.notna()
        if f["kind"] == "select":
            sah = list(f["options"])
            salah = ada & ~angka.isin(sah)
            if salah.any():
                arti = ", ".join(f"{k}={v}" for k, v in f["options"].items())
                pesan.append(f"{c}: hanya boleh {arti}. Nilai lain di baris {_ringkas_baris(list(nomor_file[salah]))}.")
        else:
            luar = ada & ((angka < f["min"]) | (angka > f["max"]))
            if luar.any():
                pesan.append(f"{c}: harus antara {f['min']:,} dan {f['max']:,}. "
                             f"Di luar rentang di baris {_ringkas_baris(list(nomor_file[luar]))}.")
            if c == "AGE" or status_bayar:
                pecahan = ada & (angka % 1 != 0)
                if pecahan.any():
                    pesan.append(f"{c}: harus bilangan bulat. Ada pecahan di baris {_ringkas_baris(list(nomor_file[pecahan]))}.")
        pay_salah |= status_bayar and len(pesan) > n_pesan
        X[c] = angka
    if pesan:
        if pay_salah:
            pesan.append(f"Keterangan PAY_1..PAY_6: {PAY_HELP}.")
        raise FileTidakValid(pesan)
    return X[features].astype(float)


# ---------------------------------------------------------------- prediksi
def prediksi_banyak(X: pd.DataFrame, nama_model: str):
    """Sama dengan utils.predict(), tetapi sekaligus untuk banyak baris."""
    meta = load_meta()
    proba = load_model(nama_model).predict_proba(X[meta["features"]])[:, 1]
    thr = meta["models"][nama_model]["threshold"]
    label = ["Berisiko" if p >= thr else "Aman" for p in proba]
    hasil = [dict(model=nama_model, proba=float(p), risiko_persen=float(p) * 100, threshold=thr, label=l)
             for p, l in zip(proba, label)]
    return hasil, thr


def _path_hasil(token: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", token):
        abort(404)
    return HASIL_DIR / f"{token}.csv"


# ---------------------------------------------------------------- routes
@bp.route("/", methods=["GET", "POST"])
def index():
    meta = load_meta()
    nama_model = meta["default_model"]
    ctx = dict(models=MODEL_NAMES, nama_model=nama_model, errors=None, ringkasan=None, baris=None,
               kolom_ekstra=[], token=None, max_mb=MAX_BYTES // (1024 * 1024), max_baris=MAX_BARIS)
    if request.method == "GET":
        return render_template("prediksi_csv.html", **ctx)

    nama_model = request.form.get("model", nama_model)
    ctx["nama_model"] = nama_model
    file = request.files.get("file")
    try:
        if nama_model not in MODEL_NAMES:
            raise FileTidakValid(["Model tidak dikenal. Pilih model dari daftar."])
        if file is None or not file.filename:
            raise FileTidakValid(["Belum ada file yang dipilih."])
        if not file.filename.lower().endswith(".csv"):
            raise FileTidakValid([f"File \"{file.filename}\" bukan CSV. Jika data ada di Excel, "
                                  "simpan dulu lewat File > Save As > CSV (Comma delimited)."])
        raw = file.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise FileTidakValid([f"Ukuran file melebihi {ctx['max_mb']} MB."])
        df = baca_csv(raw)
        X = validasi(df, meta["features"])
    except FileTidakValid as e:
        ctx["errors"] = e.pesan
        return render_template("prediksi_csv.html", **ctx), 400

    try:
        hasil, thr = prediksi_banyak(X, nama_model)
    except Exception:  # model gagal dimuat dll.; jangan tampilkan layar error mentah
        ctx["errors"] = ["Prediksi gagal dijalankan di server. Pastikan folder models/ lengkap "
                         "(jalankan python train_models.py), lalu coba lagi."]
        return render_template("prediksi_csv.html", **ctx), 500

    # File hasil = data asli (termasuk kolom tambahan seperti ID) + RISIKO_PERSEN, LABEL, MODEL
    out = df.copy()
    out["RISIKO_PERSEN"] = [round(r["risiko_persen"], 2) for r in hasil]
    out["LABEL"] = [r["label"] for r in hasil]
    out["MODEL"] = nama_model
    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    out.to_csv(_path_hasil(token), index=False, encoding="utf-8-sig")

    simpan_riwayat(hasil, sumber="Prediksi CSV", keterangan=file.filename)

    n = len(hasil)
    n_risk = sum(r["label"] == "Berisiko" for r in hasil)
    fitur_upper = {c.strip().upper() for c in df.columns} & set(meta["features"])
    ekstra = [c for c in df.columns if c.strip().upper() not in fitur_upper][:2]  # mis. ID / nama nasabah
    baris = [dict(no=i + 1, ekstra=[df.at[i, c] for c in ekstra], limit=X.at[i, "LIMIT_BAL"], age=X.at[i, "AGE"],
                  pay1=X.at[i, "PAY_1"], **hasil[i]) for i in range(min(n, TAMPIL_MAKS))]
    ctx.update(ringkasan=dict(n=n, n_risk=n_risk, persen_risk=n_risk / n * 100,
                              rata=sum(r["risiko_persen"] for r in hasil) / n, thr=thr * 100,
                              file=file.filename, terpotong=n > TAMPIL_MAKS, tampil=TAMPIL_MAKS),
               baris=baris, kolom_ekstra=ekstra, token=token)
    return render_template("prediksi_csv.html", **ctx)


@bp.route("/unduh/<token>")
def unduh(token):
    path = _path_hasil(token)
    if not path.exists():
        abort(404)
    return send_file(path, mimetype="text/csv", as_attachment=True, download_name="hasil_prediksi.csv")


@bp.route("/template")
def template():
    """Template CSV: 23 kolom wajib + 2 contoh nasabah asli (dari models/contoh.json)."""
    features = load_meta()["features"]
    contoh = json.loads((MODELS_DIR / "contoh.json").read_text())
    df = pd.DataFrame([c["data"] for c in contoh])[features]
    return Response("﻿" + df.to_csv(index=False), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=template_prediksi.csv"})
