from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.cases import get_case, list_cases
from app.patient import generate_feedback, patient_reply
from app.store import store
from app.voice import speak_text_data_uri, transcribe_audio

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.cache = None  # avoid Jinja LRUCache issue on Python 3.14
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="PACES Prep - Voice Demo", version="0.1.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {"cases": list_cases()},
    )


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/api/session")
async def start_session(case_id: str = Form(...)) -> dict:
    case = get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    session = store.create(case_id)
    store.add_turn(session.id, "patient", case.opening_line)
    return {
        "session_id": session.id,
        "case": case.model_dump(),
        "patient_text": case.opening_line,
        "patient_audio": speak_text_data_uri(case.opening_line),
    }


@app.post("/api/turn")
async def take_turn(
    session_id: str = Form(...),
    audio: UploadFile = File(...),
) -> dict:
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    case = get_case(session.case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    raw = await audio.read()
    doctor_text = transcribe_audio(raw, audio.filename or "turn.webm")
    store.add_turn(session_id, "doctor", doctor_text)

    reply = patient_reply(case, session.turns)
    store.add_turn(session_id, "patient", reply)

    return {
        "doctor_text": doctor_text,
        "patient_text": reply,
        "patient_audio": speak_text_data_uri(reply),
    }


@app.post("/api/feedback")
async def feedback(session_id: str = Form(...)) -> dict:
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    case = get_case(session.case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return generate_feedback(case, session.turns)
