from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import requests
import json

# Note: imported files config.py and utils.py are missing in repo
# but included here by reference if they were expected to exist locally
try:
    from config import Config
    from utils import check_system_resources, serialize
except ImportError:
    print("Warning: config.py or utils.py not found. Some functionality may be limited.")

app = FastAPI()

class SummaryRequest(BaseModel):
    text: str

class PodcastRequest(BaseModel):
    document_id: int
    summary: str

@app.get("/")
async def root():
    return {"message": "Flashnote Legacy Backend API (Hackathon Version)"}

@app.post("/summarize")
async def summarize(request: SummaryRequest):
    # Original hackathon backend logic for direct inference
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not set")
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "messages": [{"role": "user", "content": f"Summarize: {request.text[:4000]}"}],
        "model": "llama3-8b-8192"
    }
    
    response = requests.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload)
    return response.json()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
