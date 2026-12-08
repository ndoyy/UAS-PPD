""" 
Jalankan:  python app.py   ->  http://127.0.0.1:5000
"""
import importlib.util
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from flask import Flask, redirect, url_for

app = Flask(__name__)
NAV = []  # [(judul, endpoint)]

for path in sorted((BASE_DIR / "pages").glob("[0-9]*_*.py"), key=lambda p: int(p.stem.split("_")[0])):
    spec = importlib.util.spec_from_file_location(f"pages_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app.register_blueprint(module.bp)
    NAV.append((module.NAV_TITLE, f"{module.bp.name}.index"))


@app.context_processor
def inject_nav():
    return dict(nav_items=NAV)


@app.route("/")
def home():
    return redirect(url_for(NAV[0][1]))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
