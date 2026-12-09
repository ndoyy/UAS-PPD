"""Membuat data/dashboard.json untuk halaman Dashboard (Orang 3).

Dijalankan sekali:  python build_dashboard_data.py
Hasilnya (ROC, feature importance, distribusi data) dibaca halaman Dashboard, jadi halaman cepat dan
tidak perlu memprediksi ulang 6 model setiap dibuka. Memakai split yang sama dengan notebook UTS
(test_size=0.2, random_state=42, stratify=y).
"""
import json

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import confusion_matrix, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split

import utils

df = pd.read_csv(utils.DATA_PATH)
X, y = df.drop("default", axis=1), df["default"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
meta = utils.load_meta()

out = dict(n_total=len(df), n_default=int(y.sum()), n_train=len(X_tr), n_test=len(X_te),
           pct_default=float(y.mean() * 100), roc={}, cm={}, importance={})

# ---- ROC + confusion matrix tiap model (pada data uji, dengan threshold model masing-masing)
for nama in utils.MODEL_NAMES:
    model = utils.load_model(nama)
    p = model.predict_proba(X_te)[:, 1]
    fpr, tpr, _ = roc_curve(y_te, p)
    idx = np.unique(np.linspace(0, len(fpr) - 1, 120).astype(int))  # kurangi titik agar JSON kecil
    out["roc"][nama] = dict(fpr=[round(float(v), 4) for v in fpr[idx]], tpr=[round(float(v), 4) for v in tpr[idx]],
                            auc=float(roc_auc_score(y_te, p)))
    thr = meta["models"][nama]["threshold"]
    out["cm"][nama] = confusion_matrix(y_te, (p >= thr).astype(int)).tolist()

# ---- Fitur paling berpengaruh: Gradient Boosting (model terbaik) pakai feature_importances_ bawaan,
#      Logistic Regression pakai |koefisien| pada fitur yang sudah distandarkan
gb = utils.load_model("Gradient Boosting").named_steps["model"]
imp = sorted(zip(X.columns, gb.feature_importances_), key=lambda t: -t[1])[:10]
out["importance"]["Gradient Boosting"] = [[k, round(float(v), 4)] for k, v in imp]
lr = utils.load_model("Logistic Regression").named_steps["model"]
coef = sorted(zip(X.columns, lr.coef_[0]), key=lambda t: -abs(t[1]))[:10]
out["importance"]["Logistic Regression"] = [[k, round(float(v), 4)] for k, v in coef]

# ---- Tingkat gagal bayar per kelompok (dari seluruh data bersih)
def rate_by(col, labels=None):
    g = df.groupby(col)["default"].agg(["mean", "count"]).reset_index()
    return [dict(label=(labels or {}).get(int(r[col]), str(int(r[col]))), rate=round(float(r["mean"]) * 100, 2),
                 n=int(r["count"])) for _, r in g.iterrows()]

out["by_pay1"] = rate_by("PAY_1")
out["by_edu"] = rate_by("EDUCATION", utils.EDUCATION)
out["by_sex"] = rate_by("SEX", utils.SEX)
out["by_marriage"] = rate_by("MARRIAGE", utils.MARRIAGE)
bins = pd.cut(df["AGE"], [20, 30, 40, 50, 60, 100], right=False, labels=["20-29", "30-39", "40-49", "50-59", "60+"])
g = df.groupby(bins, observed=True)["default"].agg(["mean", "count"])
out["by_age"] = [dict(label=str(i), rate=round(float(r["mean"]) * 100, 2), n=int(r["count"])) for i, r in g.iterrows()]
lim = pd.qcut(df["LIMIT_BAL"], 5)
g = df.groupby(lim, observed=True)["default"].agg(["mean", "count"])
out["by_limit"] = [dict(label=f"{int(i.left / 1000)}-{int(i.right / 1000)} rb", rate=round(float(r["mean"]) * 100, 2),
                        n=int(r["count"])) for i, r in g.iterrows()]

(utils.BASE_DIR / "data" / "dashboard.json").write_text(json.dumps(out, ensure_ascii=False))
print("OK data/dashboard.json ditulis")
for k in ("by_pay1", "by_age", "by_limit"):
    print(k, [(d["label"], d["rate"]) for d in out[k]])
print({n: round(v["auc"], 4) for n, v in out["roc"].items()})
print(out["importance"]["Gradient Boosting"][:5])
