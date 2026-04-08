"""Flashnote AI — PDF to Podcast (Flask Backend)"""
import os
import sys
import sqlite3
import webbrowser
from flask import Flask, send_from_directory, jsonify, request, abort
from dotenv import load_dotenv
from core.processor import ApplicationProcessor

load_dotenv()

# ── Startup validation ─────────────────────────────────────────────────────────
def check_env():
    missing = [k for k in ("GROQ_API_KEY", "ELEVENLABS_API_KEY") if not os.getenv(k, "").strip()]
    if missing:
        print("\n  ERROR: Missing required environment variables:")
        for k in missing:
            print(f"    - {k}")
        print("\n  Copy .env.example to .env and fill in your API keys.\n")
        sys.exit(1)

check_env()

app = Flask(__name__, static_folder="ui", static_url_path="")
processor = ApplicationProcessor()

# ── Routes ─────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory("ui", "index.html")

@app.route("/api/documents")
def get_documents():
    docs = processor.get_all_documents()
    return jsonify([
        {
            "id": d[0],
            "filename": d[1],
            "summary": d[2],
            "audio_path": d[3],
            "status": d[4],
            "date": d[5],
        }
        for d in docs
    ])

@app.route("/api/audio/<int:doc_id>")
def get_audio(doc_id):
    conn = sqlite3.connect("data/pdf_summaries.db")
    c = conn.cursor()
    c.execute("SELECT audio_path FROM documents WHERE id = ?", (doc_id,))
    row = c.fetchone()
    conn.close()

    if not row or not row[0]:
        abort(404)

    audio_path = row[0]
    if not os.path.exists(audio_path):
        abort(404)

    directory = os.path.dirname(os.path.abspath(audio_path))
    filename = os.path.basename(audio_path)
    return send_from_directory(directory, filename, mimetype="audio/mpeg")

@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    f = request.files["file"]
    if not f.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are supported"}), 400

    os.makedirs("data/uploads", exist_ok=True)
    path = os.path.join("data/uploads", f.filename)
    f.save(path)

    try:
        doc_id = processor.process_document(f.filename, path)
        return jsonify({"id": doc_id, "status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    print("\n  Flashnote AI running at http://localhost:5000\n")
    webbrowser.open("http://localhost:5000")
    app.run(debug=False, port=5000)
