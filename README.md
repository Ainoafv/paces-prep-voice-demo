# PACES Prep — Simulated Patient (Voice Demo)

A working proof-of-concept for an AI-powered MRCP **PACES** practice tool: a doctor
speaks to an AI **simulated patient** in voice, then receives **structured, PACES-style
feedback** on the consultation.

This demonstrates the exact product loop — **speech → LLM patient persona → speech →
scored feedback** — that scales into the full PACES Prep build.

## What it does

1. Pick a station/case (chest pain, breathlessness, headache).
2. **Hold to talk** — speak as the doctor. Whisper transcribes your question.
3. The **simulated patient** (an in-character LLM persona) replies in voice (TTS).
   - Stays in character, has a hidden agenda + ICE, never reveals the diagnosis.
4. **End & get feedback** — an examiner LLM scores you 1–4 across five PACES-style
   domains with specific, evidence-based comments and a did-well / to-improve list.

## Stack (demo vs production)

| Layer | This demo | Full product |
|---|---|---|
| Transport | Browser MediaRecorder → HTTP | LiveKit WebRTC (streaming, barge-in) |
| STT | OpenAI Whisper | Streaming Whisper |
| Patient brain | GPT (persona prompt) | LangChain + GPT-4/Claude + RAG case library |
| TTS | OpenAI TTS | ElevenLabs (streaming) |
| Cases | 3 inline personas | 30 admin-editable cases, pgvector/Pinecone |

The architecture is intentionally identical in shape; only the components are upgraded
for sub-second latency and an editable case library.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add your OPENAI_API_KEY
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000 (allow microphone access).

## Deploy (Railway / Fly — Docker)

1. Push this folder to a GitHub repo.
2. Railway → New Project → Deploy from GitHub repo (Dockerfile auto-detected).
3. Set env vars: `OPENAI_API_KEY`, `CHAT_MODEL=gpt-4o-mini`, `PORT=8000`.
4. Use the public URL as the live demo link.

> Cost note: every turn calls Whisper + GPT + TTS on your OpenAI key. Set a hard
> spending limit in your OpenAI account before sharing a public URL.

## Author

Ainoa Figueroa Vidal — conversational clinical AI, voice agents & RAG.
