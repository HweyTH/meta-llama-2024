# Flashnote AI: Meta LLaMA Hackathon Edition (Legacy)

This directory contains the original codebase for **Flashnote**, as submitted to the **Meta LLaMA Hackathon 2024**. It is preserved here "as-is" to represent the project's roots.

## 🏛 Project Roots
Flashnote was initially designed as a web-integrated tool that bridged a Flask-based frontend with a FastAPI inference backend. It demonstrated the early application of LLaMA 3.3 for academic synthesis.

## 📁 Directory Structure
- `app.py`: The main Flask entry point for the user dashboard.
- `backend/main.py`: A FastAPI inference server for summary requests.
- `backend/generatePodcast_v2.0.py`: The core synthesis script that handles PDF extraction and TTS.
- `templates/`: HTML templates for the legacy dashboard.

## 🛠 Setup & Execution
The legacy version requires a dedicated environment with dependencies like `Flask`, `FastAPI`, `uvicorn`, and `ElevenLabs`.

1. **Inference Backend**:
   ```bash
   python legacy/backend/main.py
   ```
2. **Web Dashboard**:
   ```bash
   python legacy/app.py
   ```

> [!NOTE]
> Some utility files (`config.py`, `utils.py`) referenced in the code are missing from this repository branch, reflecting the state of the original hackathon submission.

---
*For the modern, polished Streamlit version, please return to the root directory.*
