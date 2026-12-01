"""Cliente do Groq (API compatível com a da OpenAI).

Só recebe textos já pseudonimizados: quem chama é responsável por trocar os
nomes por apelidos antes (ver docs/assistente-ia.md).
"""

import json
from typing import Any

import httpx

from app.core.config import settings


class GroqError(Exception):
    """Falha ao usar o Groq; a mensagem pode ir para a tela."""


class GroqNotConfigured(GroqError):
    pass


class GroqUnavailable(GroqError):
    pass


class GroqRateLimited(GroqError):
    pass


class GroqInvalidResponse(GroqError):
    pass


Message = dict[str, str]


async def _chat(payload: dict[str, Any], transport: httpx.AsyncBaseTransport | None) -> dict:
    if not settings.GROQ_API_KEY:
        raise GroqNotConfigured("O assistente de IA não está configurado.")
    try:
        async with httpx.AsyncClient(
            base_url=settings.GROQ_BASE_URL,
            timeout=settings.GROQ_TIMEOUT_SECONDS,
            transport=transport,
        ) as client:
            response = await client.post(
                "/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
            )
    except httpx.TimeoutException as exc:
        raise GroqUnavailable("A IA demorou demais para responder.") from exc
    except httpx.HTTPError as exc:
        raise GroqUnavailable("Não foi possível falar com a IA.") from exc

    if response.status_code == 429:
        raise GroqRateLimited("Limite de uso da IA atingido. Tente de novo em um minuto.")
    if response.status_code in (401, 403):
        raise GroqNotConfigured("A chave do assistente de IA foi recusada.")
    if response.status_code >= 500:
        raise GroqUnavailable("A IA está fora do ar no momento.")
    if response.status_code >= 400:
        raise GroqInvalidResponse("A IA recusou o pedido.")
    try:
        return response.json()
    except ValueError as exc:
        raise GroqInvalidResponse("A IA devolveu uma resposta inválida.") from exc


def _content(data: dict) -> str:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise GroqInvalidResponse("A IA devolveu uma resposta inválida.") from exc
    if not isinstance(content, str) or not content.strip():
        raise GroqInvalidResponse("A IA devolveu uma resposta vazia.")
    return content.strip()


async def complete(
    messages: list[Message],
    *,
    model: str | None = None,
    max_tokens: int = 700,
    transport: httpx.AsyncBaseTransport | None = None,
) -> str:
    """Resposta em texto, com o modelo de respostas por padrão."""
    data = await _chat(
        {
            "model": model or settings.GROQ_ANSWER_MODEL,
            "messages": messages,
            "temperature": 0.2,
            "max_completion_tokens": max_tokens,
            "reasoning_effort": "low",
        },
        transport,
    )
    return _content(data)


async def complete_json(
    messages: list[Message],
    *,
    name: str,
    schema: dict[str, Any],
    model: str | None = None,
    max_tokens: int = 400,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    """Saída em JSON presa ao schema (strict), com o modelo de classificação."""
    data = await _chat(
        {
            "model": model or settings.GROQ_ROUTER_MODEL,
            "messages": messages,
            "temperature": 0,
            "max_completion_tokens": max_tokens,
            "reasoning_effort": "low",
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": name, "strict": True, "schema": schema},
            },
        },
        transport,
    )
    try:
        result = json.loads(_content(data))
    except ValueError as exc:
        raise GroqInvalidResponse("A IA devolveu um JSON inválido.") from exc
    if not isinstance(result, dict):
        raise GroqInvalidResponse("A IA devolveu um JSON inválido.")
    return result
