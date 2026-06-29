from __future__ import annotations

import json

from openai import OpenAI

from app.cases import Case
from app.config import settings
from app.store import Turn


def _client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def patient_reply(case: Case, turns: list[Turn]) -> str:
    """Generate the simulated patient's next spoken line, in character."""
    messages: list[dict] = [{"role": "system", "content": case.persona}]
    for turn in turns:
        # The doctor (exam candidate) is the "user"; the patient is the "assistant".
        role = "user" if turn.role == "doctor" else "assistant"
        messages.append({"role": role, "content": turn.text})

    response = _client().chat.completions.create(
        model=settings.chat_model,
        temperature=0.8,
        max_tokens=160,
        messages=messages,
    )
    return (response.choices[0].message.content or "").strip()


FEEDBACK_SYSTEM = (
    "You are an MRCP PACES examiner. You are given the full transcript of a candidate "
    "doctor taking a history from a simulated patient. Score the candidate against a "
    "PACES-style rubric and return STRICT JSON only, with this exact shape:\n"
    "{\n"
    '  "overall": "<one-line summary>",\n'
    '  "domains": [\n'
    '    {"name": "Clinical communication", "score": <1-4>, "comment": "<specific, evidence-based>"},\n'
    '    {"name": "Data gathering", "score": <1-4>, "comment": "..."},\n'
    '    {"name": "Clinical reasoning", "score": <1-4>, "comment": "..."},\n'
    '    {"name": "Managing patient concerns", "score": <1-4>, "comment": "..."},\n'
    '    {"name": "Maintaining patient welfare", "score": <1-4>, "comment": "..."}\n'
    "  ],\n"
    '  "did_well": ["...", "..."],\n'
    '  "improve": ["...", "..."]\n'
    "}\n"
    "Score 1 = clear fail, 4 = excellent. Base every comment on what the candidate "
    "actually said or failed to ask. Reward open questions, empathy, exploring ICE "
    "(ideas, concerns, expectations) and safety-netting; penalise missed red flags."
)


def generate_feedback(case: Case, turns: list[Turn]) -> dict:
    transcript_lines = []
    for turn in turns:
        speaker = "DOCTOR" if turn.role == "doctor" else "PATIENT"
        transcript_lines.append(f"{speaker}: {turn.text}")
    transcript = "\n".join(transcript_lines) or "(no conversation took place)"

    response = _client().chat.completions.create(
        model=settings.chat_model,
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": FEEDBACK_SYSTEM},
            {
                "role": "user",
                "content": (
                    f"Case: {case.title} ({case.station}). "
                    f"Scenario: {case.summary}\n\nTranscript:\n{transcript}"
                ),
            },
        ],
    )
    raw = response.choices[0].message.content or "{}"
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"overall": "Could not parse feedback.", "domains": [], "did_well": [], "improve": []}
