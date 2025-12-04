"""
Chat routes - Main RAG interaction endpoint.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.dependencies import get_chat_service, get_current_user, get_db
from app.models.database import User
from app.models.schemas import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

router = APIRouter()


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    Send a message and get a RAG-powered response.

    The response includes:
    - Generated answer based on meeting transcriptions
    - Source citations with timestamps and video links
    - Token usage and latency metrics
    """
    try:
        response = chat_service.process_message(
            user_id=current_user.id,
            request=request,
        )
        return response

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing message: {str(e)}",
        )


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    Send a message and get a streaming response (SSE).

    Uses Server-Sent Events for real-time response streaming.
    """
    async def generate():
        try:
            # For now, we'll just return the full response
            # TODO: Implement actual streaming with LLM
            response = chat_service.process_message(
                user_id=current_user.id,
                request=request,
            )

            # Yield the response as SSE
            import json
            yield f"data: {json.dumps(response.model_dump(), default=str)}\n\n"
            yield "data: [DONE]\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.get("/suggestions")
async def get_suggestions(
    current_user: User = Depends(get_current_user),
):
    """
    Get suggested questions based on recent meetings.
    """
    # TODO: Implement dynamic suggestions based on recent indexed content
    suggestions = [
        "Quais foram as decisões tomadas na última reunião de sprint?",
        "O que foi discutido sobre o deploy?",
        "Quais são os action items pendentes?",
        "Quando foi a última discussão sobre o projeto X?",
        "O que o João falou sobre o bug reportado?",
    ]

    return {"suggestions": suggestions}
