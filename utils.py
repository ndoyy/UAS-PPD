"""Fungsi bersama untuk seluruh halaman: definisi form, load model, dan predict().

Cara pakai dari halaman mana pun:
    from utils import predict, MODEL_NAMES
    hasil = predict({"LIMIT_BAL": 50000, ... 23 kolom ...}, "Gradient Boosting")
    hasil["risiko_persen"]  # 23.4
    hasil["label"]          # "Aman" atau "Berisiko"
"""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / "models"
DATA_PATH = BASE_DIR / "data" / "credit_default_clean.csv"

MODEL_NAMES = ["Logistic Regression", "KNN", "Naive Bayes",
               "Decision Tree", "Random Forest", "Gradient Boosting"]

SEX = {1: "Laki-laki", 2: "Perempuan"}
EDUCATION = {1: "Pascasarjana", 2: "Universitas", 3: "SMA", 4: "Lainnya"}
MARRIAGE = {1: "Menikah", 2: "Lajang", 3: "Lainnya"}
MONTHS = ["Sep", "Agu", "Jul", "Jun", "Mei", "Apr"]  # indeks 1..6 = Sep ... Apr (2005)
PAY_HELP = "-2 = tidak ada tagihan, -1 = lunas tepat waktu, 0 = bayar minimum, 1-8 = telat n bulan"


def _fields():
    f = [
        dict(name="LIMIT_BAL", label="Limit kredit (NT$)", kind="number", min=10000, max=1000000, step=1, default=140000, group="Data diri"),
        dict(name="SEX", label="Jenis kelamin", kind="select", options=SEX, default=2, group="Data diri"),
        dict(name="EDUCATION", label="Pendidikan", kind="select", options=EDUCATION, default=2, group="Data diri"),
        dict(name="MARRIAGE", label="Status pernikahan", kind="select", options=MARRIAGE, default=2, group="Data diri"),
        dict(name="AGE", label="Usia (tahun)", kind="number", min=18, max=100, step=1, default=34, group="Data diri"),
    ]
    bill = [22000, 21000, 20000, 19000, 18000, 17000]
    pay = [2000, 2000, 1800, 1500, 1500, 1500]
    for i in range(6):
        f.append(dict(name=f"PAY_{i+1}", label=f"Status bayar {MONTHS[i]}", kind="number", min=-2, max=8, step=1, default=0, group="Status pembayaran"))
    for i in range(6):
        f.append(dict(name=f"BILL_AMT{i+1}", label=f"Tagihan {MONTHS[i]} (NT$)", kind="number", min=-400000, max=2000000, step=1, default=bill[i], group="Tagihan"))
    for i in range(6):
        f.append(dict(name=f"PAY_AMT{i+1}", label=f"Dibayar {MONTHS[i]} (NT$)", kind="number", min=0, max=2000000, step=1, default=pay[i], group="Jumlah dibayar"))
    return f


FIELDS = _fields()                                   # 23 isian
GROUPS = list(dict.fromkeys(f["group"] for f in FIELDS))  # 4 bagian


@lru_cache(maxsize=1)
def load_meta() -> dict:
    path = MODELS_DIR / "meta.json"
    if not path.exists():
        raise FileNotFoundError("Folder models/ belum ada. Jalankan dulu: python train_models.py")
    return json.loads(path.read_text())


@lru_cache(maxsize=None)
def load_model(nama_model: str):
    meta = load_meta()
    if nama_model not in meta["models"]:
        raise ValueError(f"Model '{nama_model}' tidak dikenal. Pilihan: {list(meta['models'])}")
    return joblib.load(MODELS_DIR / meta["models"][nama_model]["file"])


def predict(data, nama_model: str) -> dict:
    """Prediksi risiko gagal bayar SATU nasabah.

    data       : dict / pandas Series / DataFrame 1 baris berisi 23 fitur
    nama_model : salah satu dari MODEL_NAMES
    return     : dict(risiko_persen, label, proba, threshold, model)
    """
    meta = load_meta()
    features = meta["features"]
    if isinstance(data, pd.DataFrame):
        df = data.reset_index(drop=True)
    else:
        df = pd.DataFrame([dict(data)])
    if len(df) != 1:
        raise ValueError("predict() hanya untuk satu nasabah (satu baris data).")
    kurang = [c for c in features if c not in df.columns]
    if kurang:
        raise ValueError(f"Kolom belum lengkap, kurang: {kurang}")

    X = df[features].astype(float)               # urutan kolom = urutan saat training
    proba = float(load_model(nama_model).predict_proba(X)[0, 1])  # pipeline: scaler -> model
    thr = meta["models"][nama_model]["threshold"]
    return dict(model=nama_model, proba=proba, risiko_persen=proba * 100, threshold=thr,
                label="Berisiko" if proba >= thr else "Aman")
