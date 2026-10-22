import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.shared.dependencies import get_current_user

from .schemas import IntentRequest, IntentResult


router = APIRouter(prefix="/assistant", tags=["Assistente"])


@router.post("/intent", response_model=IntentResult)
async def route_intent(
    payload: IntentRequest,
    current_user: dict = Depends(get_current_user),
) -> IntentResult:
    del current_user

    try:
        async with httpx.AsyncClient(
            base_url=settings.INTENT_ROUTER_URL,
            timeout=settings.INTENT_ROUTER_TIMEOUT_SECONDS,
        ) as client:
            response = await client.post(
                "/v1/intent",
                json={"question": payload.question},
            )
            response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="O roteador de intenção excedeu o tempo limite.",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="O roteador de intenção está indisponível.",
        ) from exc

    try:
        return IntentResult.model_validate(response.json())
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="O roteador retornou uma resposta inválida.",
        ) from exc
