"""Grafik SVG sederhana untuk halaman Dashboard (Orang 3).

Dibuat manual dengan SVG supaya tidak butuh library tambahan dan tetap tampil tanpa internet.
Semua fungsi mengembalikan Markup (aman dipakai langsung di template Jinja).
"""
from html import escape

from markupsafe import Markup

OK, BAD, MID, INK, MUTED, LINE = "#0F766E", "#C2410C", "#B7791F", "#1B2A2F", "#6B726F", "#E6E1D6"
MODEL_COLORS = {"Gradient Boosting": BAD, "Random Forest": MID, "KNN": OK,
                "Naive Bayes": "#2563EB", "Logistic Regression": INK, "Decision Tree": "#9CA3AF"}


def num(x, d=1):
    """Format angka gaya Indonesia: koma desimal."""
    return f"{x:.{d}f}".replace(".", ",")


def ribuan(n):
    return f"{int(n):,}".replace(",", ".")


def _svg(w, h, body, label):
    return Markup(f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}" '
                  f'style="width:100%;height:auto;display:block" font-family="IBM Plex Sans, system-ui, sans-serif">{body}</svg>')


def donut(pct, label_center, label):
    """Donut proporsi kelas (pct = persen gagal bayar)."""
    r, c = 70, 2 * 3.14159265 * 70
    dash = c * pct / 100
    body = (f'<circle cx="100" cy="100" r="{r}" fill="none" stroke="{OK}" stroke-width="26" opacity=".85"/>'
            f'<circle cx="100" cy="100" r="{r}" fill="none" stroke="{BAD}" stroke-width="26" '
            f'stroke-dasharray="{dash:.2f} {c - dash:.2f}" transform="rotate(-90 100 100)"/>'
            f'<text x="100" y="98" text-anchor="middle" font-size="28" font-weight="600" fill="{INK}" '
            f'font-family="Fraunces, Georgia, serif">{escape(label_center)}</text>'
            f'<text x="100" y="118" text-anchor="middle" font-size="11" fill="{MUTED}">gagal bayar</text>')
    return _svg(200, 200, body, label)


def columns(items, baseline=None, title="", unit="%", highlight=None, height=230):
    """Diagram batang vertikal. items = [dict(label, rate, n)]. baseline = garis rata-rata (persen)."""
    w, h, ml, mr, mt, mb = 520, height, 40, 10, 14, 46
    pw, ph = w - ml - mr, h - mt - mb
    top = max(max(i["rate"] for i in items), baseline or 0) * 1.15
    top = max(10, (int(top / 10) + 1) * 10)
    parts = []
    for t in range(0, int(top) + 1, int(top / 4) or 1):
        y = mt + ph - ph * t / top
        parts.append(f'<line x1="{ml}" x2="{w - mr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{LINE}"/>'
                     f'<text x="{ml - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{t}{unit}</text>')
    n = len(items)
    slot = pw / n
    bw = min(46, slot * 0.62)
    for k, it in enumerate(items):
        x = ml + slot * k + (slot - bw) / 2
        bh = ph * it["rate"] / top
        y = mt + ph - bh
        hot = (baseline is not None and it["rate"] > baseline) if highlight is None else (it["label"] in highlight)
        col = BAD if hot else OK
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(bh, 0.5):.1f}" rx="3" fill="{col}">'
                     f'<title>{escape(it["label"])}: {num(it["rate"])}% gagal bayar dari {ribuan(it["n"])} nasabah</title></rect>'
                     f'<text x="{x + bw / 2:.1f}" y="{y - 4:.1f}" text-anchor="middle" font-size="10.5" font-weight="600" '
                     f'fill="{INK}">{num(it["rate"])}</text>'
                     f'<text x="{x + bw / 2:.1f}" y="{h - mb + 15}" text-anchor="middle" font-size="10.5" fill="{INK}">{escape(it["label"])}</text>'
                     f'<text x="{x + bw / 2:.1f}" y="{h - mb + 28}" text-anchor="middle" font-size="9" fill="{MUTED}">n={ribuan(it["n"])}</text>')
    if baseline is not None:
        y = mt + ph - ph * baseline / top
        parts.append(f'<line x1="{ml}" x2="{w - mr}" y1="{y:.1f}" y2="{y:.1f}" stroke="{INK}" stroke-dasharray="5 4"/>'
                     f'<text x="{w - mr}" y="{y - 4:.1f}" text-anchor="end" font-size="10" fill="{INK}">rata-rata {num(baseline)}%</text>')
    return _svg(w, h, "".join(parts), title)


def hbars(items, title="", signed=False, fmt=None):
    """Diagram batang horizontal. items = [(nama, nilai)]. signed=True untuk koefisien (+/-)."""
    w, rowh, ml, mr = 520, 26, 110, 50
    h = rowh * len(items) + 10
    mx = max(abs(v) for _, v in items) or 1
    fmt = fmt or (lambda v: num(v, 3))
    pw = w - ml - mr
    zero = ml + (pw / 2 if signed else 0)
    scale = (pw / 2 if signed else pw) / mx
    parts = []
    if signed:
        parts.append(f'<line x1="{zero}" x2="{zero}" y1="0" y2="{h}" stroke="{MUTED}"/>')
    for k, (name, v) in enumerate(items):
        y = 5 + k * rowh
        bw = abs(v) * scale
        x = zero if v >= 0 else zero - bw
        col = BAD if v >= 0 else OK
        if not signed:
            col = BAD if k == 0 else OK
        parts.append(f'<text x="{ml - 8}" y="{y + 15}" text-anchor="end" font-size="11.5" fill="{INK}">{escape(name)}</text>'
                     f'<rect x="{x:.1f}" y="{y + 3}" width="{max(bw, 1):.1f}" height="16" rx="3" fill="{col}"/>'
                     f'<text x="{(x + bw + 5) if v >= 0 else (x - 5):.1f}" y="{y + 15}" '
                     f'text-anchor="{"start" if v >= 0 else "end"}" font-size="10.5" fill="{MUTED}">{fmt(v)}</text>')
    return _svg(w, h, "".join(parts), title)


def auc_bars(models, best, title="ROC-AUC tiap model"):
    """Batang horizontal ROC-AUC. models = [(nama, auc)] terurut menurun."""
    w, rowh, ml, mr = 520, 30, 130, 56
    h = rowh * len(models) + 28
    lo, hi = 0.5, 0.8  # skala dimulai dari 0,5 (= tebakan acak)
    pw = w - ml - mr
    parts = [f'<line x1="{ml}" x2="{ml}" y1="2" y2="{h - 22}" stroke="{MUTED}"/>']
    for t in (0.5, 0.6, 0.7, 0.8):
        x = ml + pw * (t - lo) / (hi - lo)
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="2" y2="{h - 22}" stroke="{LINE}"/>'
                     f'<text x="{x:.1f}" y="{h - 8}" text-anchor="middle" font-size="10" fill="{MUTED}">{num(t, 1)}</text>')
    for k, (name, auc) in enumerate(models):
        y = 6 + k * rowh
        bw = pw * (auc - lo) / (hi - lo)
        col = BAD if name == best else OK
        parts.append(f'<text x="{ml - 8}" y="{y + 17}" text-anchor="end" font-size="11.5" font-weight="{600 if name == best else 400}" fill="{INK}">{escape(name)}</text>'
                     f'<rect x="{ml}" y="{y + 4}" width="{bw:.1f}" height="18" rx="3" fill="{col}"/>'
                     f'<text x="{ml + bw + 6:.1f}" y="{y + 17}" font-size="11" font-weight="600" fill="{INK}">{num(auc, 4)}</text>')
    return _svg(w, h, "".join(parts), title)


def roc(curves, title="Kurva ROC"):
    """Kurva ROC semua model. curves = {nama: dict(fpr, tpr, auc)}."""
    w, h, ml, mb, mt, mr = 460, 400, 46, 44, 10, 12
    pw, ph = w - ml - mr, h - mt - mb
    X = lambda v: ml + pw * v
    Y = lambda v: mt + ph * (1 - v)
    parts = []
    for t in (0, 0.25, 0.5, 0.75, 1):
        parts.append(f'<line x1="{X(0)}" x2="{X(1)}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{LINE}"/>'
                     f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{Y(0)}" y2="{Y(1)}" stroke="{LINE}"/>'
                     f'<text x="{ml - 6}" y="{Y(t) + 4:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{num(t, 2)}</text>'
                     f'<text x="{X(t):.1f}" y="{h - mb + 15}" text-anchor="middle" font-size="10" fill="{MUTED}">{num(t, 2)}</text>')
    parts.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(1)}" y2="{Y(1)}" stroke="{MUTED}" stroke-dasharray="5 4"/>')
    order = sorted(curves, key=lambda n: curves[n]["auc"])  # yang terbaik digambar paling akhir (di atas)
    for n in order:
        c = curves[n]
        pts = " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(c["fpr"], c["tpr"]))
        wd = 3 if n == "Gradient Boosting" else 1.8
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{MODEL_COLORS[n]}" stroke-width="{wd}" '
                     f'stroke-linejoin="round"><title>{escape(n)}: AUC {num(c["auc"], 4)}</title></polyline>')
    parts.append(f'<text x="{ml + pw / 2}" y="{h - 6}" text-anchor="middle" font-size="11" fill="{INK}">False Positive Rate (nasabah aman yang salah ditandai)</text>'
                 f'<text transform="translate(12 {mt + ph / 2}) rotate(-90)" text-anchor="middle" font-size="11" fill="{INK}">True Positive Rate (Recall)</text>')
    return _svg(w, h, "".join(parts), title)
