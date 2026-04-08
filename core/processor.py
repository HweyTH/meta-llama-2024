import os
import sqlite3
import PyPDF2
import requests
import json
import re
from typing import List

# ── Model Configuration ────────────────────────────────────────────────────────
# Default: LLaMA 3.3 70B (reliable, 131k context, fast on Groq)
# Alternatives on Groq: llama-4-scout-17bx16e, llama-3.1-8b-instant (faster/cheaper)
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


class ApplicationProcessor:
    def __init__(self):
        self.groq_api_url = "https://api.groq.com/openai/v1/chat/completions"
        self.elevenlabs_api_url = "https://api.elevenlabs.io/v1/text-to-speech"
        self.init_db()

    def get_groq_key(self) -> str:
        key = os.getenv("GROQ_API_KEY", "").strip()
        if not key:
            raise RuntimeError("GROQ_API_KEY is not set. Add it to your .env file.")
        return key

    def get_elevenlabs_key(self) -> str:
        key = os.getenv("ELEVENLABS_API_KEY", "").strip()
        if not key:
            raise RuntimeError("ELEVENLABS_API_KEY is not set. Add it to your .env file.")
        return key

    def init_db(self):
        os.makedirs("data", exist_ok=True)
        conn = sqlite3.connect("data/pdf_summaries.db")
        c = conn.cursor()
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                original_text TEXT NOT NULL,
                summary TEXT NOT NULL,
                audio_path TEXT,
                audio_status TEXT DEFAULT 'pending',
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
        )
        conn.commit()
        conn.close()

    def get_all_documents(self):
        conn = sqlite3.connect("data/pdf_summaries.db")
        c = conn.cursor()
        c.execute(
            "SELECT id, filename, summary, audio_path, audio_status, upload_date "
            "FROM documents ORDER BY upload_date DESC"
        )
        docs = c.fetchall()
        conn.close()
        return docs

    def extract_text_from_pdf(self, file_path: str) -> str:
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            text = "".join(page.extract_text() or "" for page in reader.pages)
        if not text.strip():
            raise ValueError("Could not extract text from PDF. The file may be scanned or image-based.")
        return text

    def chunk_text(self, text: str, chunk_size: int = 8000) -> List[str]:
        words = text.split()
        chunks, current_chunk, current_length = [], [], 0
        for word in words:
            word_length = len(word) + 1
            if current_length + word_length > chunk_size:
                chunks.append(" ".join(current_chunk))
                current_chunk = [word]
                current_length = word_length
            else:
                current_chunk.append(word)
                current_length += word_length
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        return chunks

    def _groq_chat(self, messages: list, temperature: float = 0.3, max_tokens: int = 1000) -> str:
        headers = {
            "Authorization": f"Bearer {self.get_groq_key()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": GROQ_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        resp = requests.post(self.groq_api_url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def summarize_text(self, text: str, status_callback=None) -> str:
        chunks = self.chunk_text(text)
        summaries = []

        for i, chunk in enumerate(chunks):
            if status_callback:
                status_callback(f"Summarizing chunk {i + 1} of {len(chunks)}...")
            summary = self._groq_chat(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional document summarizer. Provide clear, accurate summaries focused on key concepts and insights.",
                    },
                    {
                        "role": "user",
                        "content": f"Summarize the following text concisely, preserving the main points:\n\n{chunk}",
                    },
                ],
                temperature=0.3,
                max_tokens=1000,
            )
            summaries.append(summary)

        if len(summaries) == 1:
            return summaries[0]

        if status_callback:
            status_callback("Combining summaries...")

        combined = "\n\n".join(summaries)
        if len(combined) <= 4000:
            return combined

        return self._groq_chat(
            messages=[
                {
                    "role": "system",
                    "content": "You are a professional document summarizer.",
                },
                {
                    "role": "user",
                    "content": f"Combine these section summaries into one cohesive summary:\n\n{combined}",
                },
            ],
            temperature=0.3,
            max_tokens=1500,
        )

    def generate_podcast_script(self, summary: str, status_callback=None) -> list:
        if status_callback:
            status_callback("Writing podcast script...")

        prompt = f"""You are a podcast script writer. Generate a natural, engaging dialogue between two speakers discussing the following topic.

TOPIC SUMMARY:
{summary}

RULES:
- Speaker 1 is curious and asks probing questions
- Speaker 2 is knowledgeable and explains concepts clearly
- Keep it conversational, avoid jargon without explanation
- Aim for ~10-15 exchanges (about 5 minutes of audio)
- Output ONLY valid JSON — no markdown, no commentary

OUTPUT FORMAT:
[
  {{"speaker": "Speaker 1", "text": "..."}},
  {{"speaker": "Speaker 2", "text": "..."}}
]"""

        content = self._groq_chat(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=2000,
        )

        match = re.search(r"\[.*\]", content, re.DOTALL)
        if not match:
            raise ValueError("Model did not return valid JSON script. Try again.")

        return json.loads(match.group(0))

    def generate_podcast(self, document_id: int, summary: str, status_callback=None) -> str:
        script_lines = self.generate_podcast_script(summary, status_callback)

        elevenlabs_key = self.get_elevenlabs_key()

        # ElevenLabs voice IDs (free tier voices)
        voice_map = {
            "Speaker 1": "iP95p4xoKVk53GoZ742B",  # Chris
            "Speaker 2": "cgSgspJ2msm6clMCkdW9",  # Daniel
        }

        os.makedirs("data/audio", exist_ok=True)
        temp_files = []

        for i, line in enumerate(script_lines):
            if status_callback:
                status_callback(f"Generating audio... ({i + 1}/{len(script_lines)})")

            speaker = line.get("speaker", "Speaker 1")
            text = line.get("text", "")
            voice_id = voice_map.get(speaker, voice_map["Speaker 1"])

            resp = requests.post(
                f"{self.elevenlabs_api_url}/{voice_id}",
                headers={"xi-api-key": elevenlabs_key, "Content-Type": "application/json"},
                json={"text": text, "voice_settings": {"stability": 0.75, "similarity_boost": 0.9}},
                timeout=30,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"ElevenLabs error on line {i + 1}: {resp.text}")

            tmp = f"data/audio/tmp_{document_id}_{i}.mp3"
            with open(tmp, "wb") as f:
                f.write(resp.content)
            temp_files.append(tmp)

        if status_callback:
            status_callback("Compiling final podcast...")

        final_path = f"data/audio/podcast_{document_id}.mp3"
        with open(final_path, "wb") as out:
            for tmp in temp_files:
                with open(tmp, "rb") as f:
                    out.write(f.read())

        for tmp in temp_files:
            try:
                os.remove(tmp)
            except OSError:
                pass

        return final_path

    def process_document(self, filename: str, filepath: str, status_callback=None) -> int:
        if status_callback:
            status_callback("Extracting text from PDF...")

        text = self.extract_text_from_pdf(filepath)
        summary = self.summarize_text(text, status_callback)

        conn = sqlite3.connect("data/pdf_summaries.db")
        c = conn.cursor()
        c.execute(
            "INSERT INTO documents (filename, original_text, summary, audio_status) VALUES (?, ?, ?, 'pending')",
            (filename, text, summary),
        )
        doc_id = c.lastrowid
        conn.commit()
        conn.close()

        try:
            audio_path = self.generate_podcast(doc_id, summary, status_callback)

            conn = sqlite3.connect("data/pdf_summaries.db")
            c = conn.cursor()
            c.execute(
                "UPDATE documents SET audio_path = ?, audio_status = 'ready' WHERE id = ?",
                (audio_path, doc_id),
            )
            conn.commit()
            conn.close()

            if status_callback:
                status_callback("Done!")
            return doc_id

        except Exception as e:
            conn = sqlite3.connect("data/pdf_summaries.db")
            c = conn.cursor()
            c.execute("UPDATE documents SET audio_status = 'failed' WHERE id = ?", (doc_id,))
            conn.commit()
            conn.close()
            raise e
