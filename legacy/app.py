import os
import sqlite3
import requests
import json
import re
from typing import List, Tuple
from flask import Flask, render_template, request, jsonify, send_from_directory, flash, redirect, url_for
from werkzeug.utils import secure_filename
from generatePodcast_v2_0 import process_document, get_all_documents, get_document_by_id

# Initialize Flask app
app = Flask(__name__)
app.secret_key = "supersecretkey"

# Database path
DATABASE_PATH = 'pdf_summaries.db'

# Configuration for image and audio directories
IMAGE_FOLDER = 'static/images'
AUDIO_FOLDER = 'backend/audio'
UPLOAD_FOLDER = 'uploads'

# Ensure necessary directories exist
os.makedirs(IMAGE_FOLDER, exist_ok=True)
os.makedirs(AUDIO_FOLDER, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Configuration
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

@app.route('/')
def index():
    """Main dashboard showing all uploaded documents."""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, filename, summary, audio_path, audio_status, upload_date FROM documents ORDER BY upload_date DESC")
    documents = cursor.fetchall()
    conn.close()
    return render_template('index.html', documents=documents)

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle PDF file uploads and start processing."""
    if 'pdf' not in request.files:
        flash("No file part")
        return redirect(request.url)
    
    file = request.files['pdf']
    if file.filename == '':
        flash("No selected file")
        return redirect(request.url)
    
    if file and file.filename.endswith('.pdf'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Start processing in a background or immediate call
        # In this legacy version, it's a direct call to the processing logic
        try:
            doc_id = process_document(filename, filepath)
            flash(f"File uploaded and processed successfully! Document ID: {doc_id}")
        except Exception as e:
            flash(f"Error processing document: {str(e)}")
            
        return redirect(url_for('index'))
    else:
        flash("Allowed file types are PDF")
        return redirect(request.url)

@app.route('/document/<int:doc_id>')
def view_document(doc_id):
    """View details and script of a specific document."""
    doc = get_document_by_id(doc_id)
    if not doc:
        flash("Document not found")
        return redirect(url_for('index'))
    return render_template('document.html', document=doc)

@app.route('/audio/<filename>')
def serve_audio(filename):
    """Serve audio files from the backend/audio directory."""
    return send_from_directory(AUDIO_FOLDER, filename)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
