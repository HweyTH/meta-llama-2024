# Flashnote

> Upload a PDF. Get a podcast.

Flashnote is a local web app that ingests PDF documents, summarizes them with **LLaMA 3.3 70B** via Groq, generates a two-speaker conversational script, and synthesizes it into a real MP3 using **ElevenLabs**.

![Flashnote — Document View](./assets/screenshot.png)

---

## How it works

1. Upload a PDF through the UI
2. Text is extracted and chunked
3. LLaMA 3.3 (via Groq) summarizes the content
4. LLaMA 3.3 generates a two-speaker podcast script from the summary
5. ElevenLabs synthesizes each line with distinct voices
6. The final MP3 is playable directly in the app

---

## Features

- **PDF Ingestion** — Extracts and chunks text from any text-based PDF
- **AI Summarization** — LLaMA 3.3 70B produces concise, structured summaries
- **Podcast Script Generation** — Converts summaries into natural two-speaker dialogue
- **Audio Synthesis** — ElevenLabs TTS with two distinct voices, stitched into one MP3
- **In-browser Playback** — Real audio player with progress bar, no external player needed
- **Document Library** — SQLite-backed history of all processed documents

---

## Quick Start

```bash
# Clone
git clone https://github.com/HweyTH/meta-llama-2024.git
cd meta-llama-2024

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # macOS / Linux

# Install dependencies
pip install flask python-dotenv PyPDF2 requests

# Configure API keys
cp .env.example .env
# Edit .env and fill in your keys

# Run
python main.py
```

The app opens automatically at [http://localhost:5000](http://localhost:5000).

---

## Configuration

Create a `.env` file from the example:

```bash
cp .env.example .env
```

```ini
GROQ_API_KEY=your_groq_api_key
ELEVENLABS_API_KEY=your_elevenlabs_api_key

```

| Key | Purpose | Get it at |
|---|---|---|
| `GROQ_API_KEY` | LLM inference (summarization + script) | [console.groq.com](https://console.groq.com) |
| `ELEVENLABS_API_KEY` | Text-to-speech synthesis | [elevenlabs.io](https://elevenlabs.io) |

Both keys are required. The app will exit on startup with a clear error if either is missing.

### Swapping the model

The default model is `llama-3.3-70b-versatile`. To use a different Groq-hosted model, set `GROQ_MODEL` in your `.env`:

```ini
GROQ_MODEL=llama-4-scout-17bx16e   # LLaMA 4 Scout — newer, MoE architecture
GROQ_MODEL=llama-3.1-8b-instant    # Faster and cheaper, lower quality
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Vanilla HTML / CSS / JS |
| Backend | Flask (Python) |
| LLM | LLaMA 3.3 70B via Groq API |
| TTS | ElevenLabs |
| Storage | SQLite3 |

---

## Project Structure

```
meta-llama-2024/
├── main.py              # Flask server + API routes
├── core/
│   └── processor.py     # PDF parsing, summarization, script gen, TTS
├── ui/
│   └── index.html       # Single-page frontend
├── data/                # SQLite DB + generated audio (gitignored)
├── assets/              # Screenshots
├── legacy/              # Original hackathon submission (unmodified)
├── .env.example
└── .gitignore
```

---

## License

MIT
