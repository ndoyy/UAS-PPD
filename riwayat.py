"""Pencatatan riwayat prediksi ke riwayat.csv (dipakai halaman 1, 2, dan 3).

Cara pakai dari halaman mana pun:
    from riwayat import simpan_riwayat

    # satu nasabah (halaman Prediksi Individu)
    hasil = predict(values, nama_model)
    simpan_riwayat(hasil, sumber="Prediksi Individu")

    # banyak nasabah (halaman Prediksi CSV): list hasil predict() dengan model yang sama
    simpan_riwayat(list_hasil, sumber="Prediksi CSV", keterangan="nasabah_mei.csv")

Satu kali prediksi = satu baris riwayat:
    waktu, sumber, model, jumlah_nasabah, jumlah_berisiko, risiko_persen, label, keterangan
Untuk CSV, risiko_persen = rata-rata risiko semua baris dan label dikosongkan.
"""
import csv
import threading
from datetime import datetime
from pathlib import Path

import pandas as pd

RIWAYAT_PATH = Path(__file__).resolve().parent / "riwayat.csv"
KOLOM = ["waktu", "sumber", "model", "jumlah_nasabah", "jumlah_berisiko", "risiko_persen", "label", "keterangan"]
_lock = threading.Lock()  # cegah dua request menulis file bersamaan


def simpan_riwayat(hasil, sumber: str = "Prediksi Individu", keterangan: str = "") -> dict:
    """Tambahkan satu baris ke riwayat.csv.

    hasil      : dict dari utils.predict()  (1 nasabah), atau
                 list dict dari utils.predict() (banyak nasabah, model yang sama)
    sumber     : nama halaman, mis. "Prediksi Individu" / "Prediksi CSV"
    keterangan : teks bebas, mis. nama file yang diunggah
    return     : baris yang disimpan (dict)
    """
    daftar = [hasil] if isinstance(hasil, dict) else list(hasil)
    if not daftar:
        raise ValueError("simpan_riwayat(): hasil prediksi kosong.")
    n_berisiko = sum(r["label"] == "Berisiko" for r in daftar)
    rata = sum(r["risiko_persen"] for r in daftar) / len(daftar)
    baris = dict(
        waktu=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        sumber=sumber,
        model=daftar[0]["model"],
        jumlah_nasabah=len(daftar),
        jumlah_berisiko=n_berisiko,
        risiko_persen=round(rata, 2),
        label=daftar[0]["label"] if len(daftar) == 1 else "",
        keterangan=keterangan,
    )
    with _lock:
        baru = not RIWAYAT_PATH.exists() or RIWAYAT_PATH.stat().st_size == 0
        with RIWAYAT_PATH.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=KOLOM)
            if baru:
                w.writeheader()
            w.writerow(baris)
    return baris


def baca_riwayat() -> pd.DataFrame:
    """Seluruh riwayat sebagai DataFrame, terbaru di atas. Kosong jika belum ada prediksi."""
    if not RIWAYAT_PATH.exists() or RIWAYAT_PATH.stat().st_size == 0:
        df = pd.DataFrame(columns=KOLOM)
    else:
        with _lock:
            df = pd.read_csv(RIWAYAT_PATH, dtype={"label": str, "keterangan": str}, keep_default_na=False)
    df["waktu"] = pd.to_datetime(df["waktu"], errors="coerce")
    return df.iloc[::-1].reset_index(drop=True)  # file ditulis berurutan waktu, jadi dibalik = terbaru di atas
