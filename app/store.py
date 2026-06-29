from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field


class Turn(BaseModel):
    role: str  # "doctor" | "patient"
    text: str
    at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class Session(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    case_id: str
    turns: list[Turn] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}

    def create(self, case_id: str) -> Session:
        session = Session(case_id=case_id)
        self._sessions[session.id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    def add_turn(self, session_id: str, role: str, text: str) -> None:
        session = self._sessions.get(session_id)
        if session:
            session.turns.append(Turn(role=role, text=text))


store = SessionStore()
