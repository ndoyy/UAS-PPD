import json

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

import utils

df = pd.read_csv(utils.DATA_PATH)
assert df.shape == (29965, 24)
X, y = df.drop("default", axis=1), df["default"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
assert X_tr.shape == (23972, 23) and X_te.shape == (5993, 23)  # sama dengan notebook

scaled = lambda m: Pipeline([("scaler", StandardScaler()), ("model", m)])
unscaled = lambda m: Pipeline([("model", m)])  # model pohon tidak butuh scaling

# (pipeline, threshold, catatan)
SPEC = {
    "Logistic Regression": (scaled(LogisticRegression(C=1, max_iter=1000, random_state=42)), 0.29, None),
    "KNN": (scaled(KNeighborsClassifier(n_neighbors=101, weights="uniform", n_jobs=-1)), 0.25, None),
    "Naive Bayes": (scaled(GaussianNB(var_smoothing=1e-6)), 0.71,
                    "Naive Bayes cenderung terlalu percaya diri, makanya batas keputusannya tinggi (71%)."),
    "Decision Tree": (unscaled(DecisionTreeClassifier(random_state=42)), 0.50,
                      "Decision Tree tanpa batas kedalaman menghasilkan probabilitas kasar (sering 0% atau 100%) dan cenderung overfit."),
    "Random Forest": (unscaled(RandomForestClassifier(random_state=42)), 0.50, None),
    "Gradient Boosting": (unscaled(GradientBoostingClassifier(random_state=42)), 0.50, None),
}
# Confusion matrix dari output notebook Modeling A, dipakai sebagai cek kesamaan
NOTEBOOK_CM = {
    ("Logistic Regression", 0.50): [[4543, 124], [995, 331]], ("Logistic Regression", 0.29): [[4144, 523], [712, 614]],
    ("KNN", 0.50): [[4471, 196], [950, 376]], ("KNN", 0.25): [[4059, 608], [663, 663]],
    ("Naive Bayes", 0.50): [[3255, 1412], [437, 889]], ("Naive Bayes", 0.71): [[3880, 787], [598, 728]],
}

meta = dict(features=list(X.columns), base_rate=float(y_tr.mean()), n_train=len(X_tr), n_test=len(X_te),
            sklearn_version=sklearn.__version__, default_model="Gradient Boosting", models={})
fitted, test_proba = {}, {}

for nama, (pipe, thr, note) in SPEC.items():
    pipe.fit(X_tr, y_tr)
    p = pipe.predict_proba(X_te)[:, 1]
    fitted[nama], test_proba[nama] = pipe, p
    fname = nama.lower().replace(" ", "_") + ".joblib"
    joblib.dump(pipe, utils.MODELS_DIR / fname, compress=3)  # compress: RF jadi jauh lebih kecil
    pred = (p >= thr).astype(int)
    meta["models"][nama] = dict(file=fname, threshold=thr, note=note, roc_auc=roc_auc_score(y_te, p),
                                accuracy=accuracy_score(y_te, pred), precision=precision_score(y_te, pred, zero_division=0),
                                recall=recall_score(y_te, pred, zero_division=0), f1=f1_score(y_te, pred, zero_division=0))
    m = meta["models"][nama]
    print(f"{nama:20s} thr={thr:.2f} AUC={m['roc_auc']:.4f} acc={m['accuracy']:.4f} recall={m['recall']:.4f} F1={m['f1']:.4f}")

# Dua contoh nyata dari data uji untuk tombol "Isi contoh" (satu default, satu tidak)
avg = np.mean([test_proba[n] for n in ["Logistic Regression", "KNN", "Gradient Boosting"]], axis=0)
idx_risk = y_te.index[(y_te.values == 1)][np.argmax(avg[y_te.values == 1])]
idx_safe = y_te.index[(y_te.values == 0)][np.argmin(avg[y_te.values == 0])]
contoh = [dict(judul="Contoh nasabah berisiko (data asli, aktual gagal bayar)", data={k: int(v) for k, v in X.loc[idx_risk].items()}),
          dict(judul="Contoh nasabah aman (data asli, aktual lancar)", data={k: int(v) for k, v in X.loc[idx_safe].items()})]
(utils.MODELS_DIR / "contoh.json").write_text(json.dumps(contoh, indent=1))
(utils.MODELS_DIR / "meta.json").write_text(json.dumps(meta, indent=2))
utils.load_meta.cache_clear(); utils.load_model.cache_clear()

# ---- Verifikasi 1: predict() == predict_proba notebook (pipeline di memori) untuk 25 baris uji, semua model
for nama in SPEC:
    for i in range(25):
        r = utils.predict(X_te.iloc[i], nama)
        assert abs(r["proba"] - test_proba[nama][i]) < 1e-12, (nama, i)
        assert r["label"] == ("Berisiko" if test_proba[nama][i] >= SPEC[nama][1] else "Aman")
print("\nOK  predict() identik dengan predict_proba pipeline untuk 25 baris data uji x 6 model")

# ---- Verifikasi 2: confusion matrix 3 model Modeling A sama persis dengan output notebook
for (nama, thr), cm_nb in NOTEBOOK_CM.items():
    cm = confusion_matrix(y_te, (test_proba[nama] >= thr).astype(int)).tolist()
    status = "OK " if cm == cm_nb else "BEDA"
    print(f"{status} confusion matrix {nama} thr={thr:.2f}: {cm}" + ("" if cm == cm_nb else f"  (notebook: {cm_nb})"))
