from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_user
from app.config import Settings, get_settings
from app.repositories.roadmap_repository import (
    RoadmapRepository,
    RoadmapRepositoryError,
    get_roadmap_repository,
)
from app.schemas.assistant import AssistantChatRequest, AssistantChatResponse
from app.services.assistant_service import (
    AssistantProvider,
    GroqAccessError,
    GroqAssistantProvider,
    GroqConfigurationError,
    GroqCredentialsError,
    GroqModelError,
    GroqNetworkError,
    GroqProviderError,
    GroqRateLimitError,
    GroqRequestError,
    GroqServiceError,
    GroqTimeoutError,
    build_career_context,
)
from app.services.roadmap_service import RoadmapNotFoundError

router = APIRouter(prefix="/assistant", tags=["assistant"])


def get_assistant_provider(
    settings: Settings = Depends(get_settings),
) -> AssistantProvider:
    if settings.ai_provider != "groq":
        raise GroqConfigurationError("AI_PROVIDER must be set to groq.")
    return GroqAssistantProvider(settings)


@router.post(
    "/chat",
    response_model=AssistantChatResponse,
    summary="Ask the authenticated career assistant",
)
@router.post(
    "/messages",
    response_model=AssistantChatResponse,
    include_in_schema=False,
)
async def chat(
    request: AssistantChatRequest,
    current_user: dict = Depends(get_current_user),
    repository: RoadmapRepository = Depends(get_roadmap_repository),
    provider: AssistantProvider = Depends(get_assistant_provider),
    settings: Settings = Depends(get_settings),
) -> AssistantChatResponse:
    try:
        career_context, context_sources = build_career_context(
            request.roadmap_id,
            str(current_user["user_id"]),
            repository,
        )
        answer = await provider.generate_answer(request.message, career_context)
    except RoadmapNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The selected roadmap was not found.",
        ) from exc
    except RoadmapRepositoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Career context is temporarily unavailable.",
        ) from exc
    except GroqConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI assistant is not configured. Set GROQ_API_KEY.",
        ) from exc
    except GroqRateLimitError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Groq rate limit or usage quota reached. Try again later.",
            headers={"Retry-After": "30"},
        ) from exc
    except GroqTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Groq timed out while generating a response. Please try again.",
        ) from exc
    except GroqCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq rejected the API key. Verify GROQ_API_KEY in the backend environment.",
        ) from exc
    except GroqAccessError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Groq denied access for this key or model. Verify the key's project access and GROQ_MODEL.",
        ) from exc
    except GroqModelError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The configured Groq model is unavailable. Check GROQ_MODEL against Groq's supported models.",
        ) from exc
    except GroqRequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq rejected the request. Verify the configured model and request settings.",
        ) from exc
    except GroqNetworkError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cannot reach Groq Cloud right now. Check network connectivity and try again.",
        ) from exc
    except GroqServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Groq is temporarily unavailable. Please try again later.",
        ) from exc
    except GroqProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq could not complete the request. Please try again.",
        ) from exc

    return AssistantChatResponse(
        answer=answer,
        model=settings.groq_model,
        context_used=bool(context_sources),
        context_sources=context_sources,
    )
