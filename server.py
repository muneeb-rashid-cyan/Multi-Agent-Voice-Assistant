"""
FastAPI server — serves the frontend and voice API.

Run:
    python server.py
    OR
    uvicorn server:app --reload --port 8000

Then open: http://localhost:8000
"""

import uuid
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from agents import set_tracing_disabled

from src.voice_research_assistant.api.voice_handler import process_voice_request


@asynccontextmanager
async def lifespan(app: FastAPI):
    set_tracing_disabled(True)
    yield


app = FastAPI(
    title="Voice Research Assistant",
    description="Multi-agent voice assistant powered by OpenAI Agents SDK",
    lifespan=lifespan,
)

# Serve static files (JS, CSS)
FRONTEND_DIR = Path(__file__).parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    """Serve the main frontend page."""
    html_path = FRONTEND_DIR / "index.html"
    return HTMLResponse(content=html_path.read_text())


@app.post("/api/voice")
async def voice_endpoint(
    audio: UploadFile = File(...),
    session_id: str = Form(default="default-user"),
):
    """
    Accepts an audio file from the browser, runs the full agent pipeline,
    and returns transcript + response text + TTS audio as base64.
    """
    if not audio.content_type or not audio.content_type.startswith("audio"):
        raise HTTPException(status_code=400, detail="File must be an audio type.")

    audio_bytes = await audio.read()
    if len(audio_bytes) < 100:
        raise HTTPException(status_code=400, detail="Audio file is too small.")

    result = await process_voice_request(
        audio_bytes=audio_bytes,
        session_id=session_id,
        filename=audio.filename or "audio.webm",
    )
    return JSONResponse(content=result)


@app.get("/api/session/new")
async def new_session():
    """Generate a fresh session ID for the client."""
    return {"session_id": str(uuid.uuid4())}


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
