from typing import Any, Literal

from pydantic import BaseModel, Field


class IntentRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=4000)


class IntentResult(BaseModel):
    intent: str
    needs_data: bool
    entities: dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(..., ge=0, le=1)
    question: str | None = None
    allowed_data_source: Literal[
        "none",
        "project_performance",
        "peer_evaluations",
    ] = "none"
