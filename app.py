"""Lab 06 FET Bias & Q-Point Analyzer - served as a web page via Flask.

Run:
    py -3 -m pip install -r requirements.txt
    py -3 app.py
Then open http://127.0.0.1:5000
"""

from __future__ import annotations

from pathlib import Path

from flask import Flask, send_from_directory

BASE_DIR = Path(__file__).resolve().parent

# Serve the project root as static content so index.html and assets work as-is.
app = Flask(__name__, static_folder=str(BASE_DIR), static_url_path="")


@app.get("/")
def index():
    """Serve the Lab 06 analyzer page."""
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    # host=0.0.0.0 allows access from other devices on the same network.
    app.run(host="0.0.0.0", port=5000, debug=False)
