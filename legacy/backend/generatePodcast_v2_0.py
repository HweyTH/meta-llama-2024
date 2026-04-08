import os
import sqlite3
import PyPDF2
import requests
import json
import re
from typing import List, Tuple

# Configuration
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
ELEVENLABS_API_URL = "https://api.elevenlabs.io/v1/text-to-speech"
DATABASE_PATH = 'pdf_summaries.db'

def get_groq_key():
    return os.getenv("GROQ_API_KEY")

def get_elevenlabs_key():
    return os.getenv("ELEVENLABS_API_KEY")

def init_db():
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            original_text TEXT NOT NULL,
            summary TEXT NOT NULL,
            audio_path TEXT,
            audio_status TEXT DEFAULT 'pending',
            upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def get_all_documents():
    init_db()
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute("SELECT id, filename, summary, audio_path, audio_status, upload_date FROM documents ORDER BY upload_date DESC")
    docs = c.fetchall()
    conn.close()
    return docs

def get_document_by_id(doc_id):
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute("SELECT id, filename, summary, audio_path, audio_status, upload_date FROM documents WHERE id = ?", (doc_id,))
    doc = c.fetchone()
    conn.close()
    return doc

def extract_text_from_pdf(file_path):
    with open(file_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        text = ''
        for page in reader.pages:
            text += page.extract_text()
    return text

def summarize_text(text):
    key = get_groq_key()
    if not key:
        return "Stub Summary: API Key missing. Please set GROQ_API_KEY in .env"
    
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json"
    }
    
    prompt = f"Please provide a concise summary of the following text:\n\n{text[:8000]}"
    payload = {
        "messages": [{"role": "user", "content": prompt}],
        "model": "llama3-70b-8192",
        "temperature": 0.5
    }
    
    response = requests.post(GROQ_API_URL, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()['choices'][0]['message']['content']

def generate_podcast(doc_id, summary):
    # This is a simplified version of the podcast generator
    key = get_elevenlabs_key()
    if not key:
        return None
    
    # In the hackathon version, we skipped multiple segments for simplicity in some branches
    # Mocking standard path
    output_path = f"backend/audio/podcast_{doc_id}.mp3"
    
    voice_id = "21m00Tcm4TlvDq8ikWAM" # Rachel
    headers = {
        "xi-api-key": key,
        "Content-Type": "application/json"
    }
    data = {
        "text": summary[:1000], # ElevenLabs limit check
        "model_id": "eleven_monolingual_v1",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.5}
    }
    
    response = requests.post(f"{ELEVENLABS_API_URL}/{voice_id}", headers=headers, json=data)
    if response.status_code == 200:
        with open(output_path, 'wb') as f:
            f.write(response.content)
        return output_path
    return None

def process_document(filename, filepath):
    init_db()
    text = extract_text_from_pdf(filepath)
    summary = summarize_text(text)
    
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO documents (filename, original_text, summary, audio_status) VALUES (?, ?, ?, 'pending')",
              (filename, text, summary))
    doc_id = c.lastrowid
    conn.commit()
    conn.close()
    
    audio_path = generate_podcast(doc_id, summary)
    
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    if audio_path:
        c.execute("UPDATE documents SET audio_path = ?, audio_status = 'ready' WHERE id = ?", (audio_path, doc_id))
    else:
        c.execute("UPDATE documents SET audio_status = 'failed' WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()
    
    return doc_id
