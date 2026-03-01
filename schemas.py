"""Pydantic request models for the unified API."""

from pydantic import BaseModel

try:
    from .mode import Mode
except ImportError:
    from mode import Mode


class TokenRequest(BaseModel):
    user_id: str
    name: str | None = None


class AgentSessionRequest(BaseModel):
    call_id: str
    call_type: str = "default"


class SessionRequest(BaseModel):
    call_id: str
    call_type: str = "default"
    mode: Mode = "guide"
