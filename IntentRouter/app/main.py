import json
import os
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
OLLAMA_TIMEOUT_SECONDS = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "90"))

app = FastAPI(title="Culture OS Intent Router")


class IntentRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=4000)


class IntentResult(BaseModel):
    intent: str
    needs_data: bool
    entities: dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(..., ge=0, le=1)
    question: str | None = None
    allowed_data_source: str = "none"


SYSTEM_PROMPT = """
Você é um roteador de intenção do Culture OS. Não responda à pergunta do usuário.
Classifique a intenção e extraia entidades. Nunca gere SQL, nunca invente dados e
nunca solicite acesso ao banco. Responda somente JSON válido, sem markdown, com:
{
  "intent": "employee_performance_summary|clarification_required|unknown",
  "needs_data": true ou false,
  "entities": {
    "project": string ou null,
    "period": string ou null,
    "evaluation_type": string ou null
  },
  "confidence": número entre 0 e 1,
  "question": string ou null,
  "allowed_data_source": "project_performance|peer_evaluations|none"
}

Use employee_performance_summary quando a pergunta pedir desempenho de pessoas,
projeto, período ou avaliação com pares. Se faltarem dados essenciais, use
clarification_required e escreva em question o que precisa ser esclarecido.
Use unknown quando não houver relação com dados de colaboradores ou avaliações.
""".strip()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/intent", response_model=IntentResult)
async def route_intent(payload: IntentRequest) -> IntentResult:
    request_body = {
        "model": OLLAMA_MODEL,
        "system": SYSTEM_PROMPT,
        "prompt": payload.question,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
    }

    try:
        async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT_SECONDS) as client:
            response = await client.post(
                f"{OLLAMA_URL}/api/generate",
                json=request_body,
            )
            response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="O modelo demorou demais para classificar a pergunta.",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="O modelo de IA está indisponível.",
        ) from exc

    try:
        generated = response.json()["response"]
        return IntentResult.model_validate(json.loads(generated))
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="O modelo retornou uma intenção inválida.",
        ) from exc
