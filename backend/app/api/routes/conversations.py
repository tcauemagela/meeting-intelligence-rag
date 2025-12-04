"""
Conversations routes - Chat history management.
"""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_chat_service, get_current_user, get_db
from app.models.database import User
from app.models.schemas import ConversationResponse, MessageResponse
from app.services.chat_service import ChatService

router = APIRouter()


@router.get("", response_model=List[dict])
async def list_conversations(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    List user's conversations.

    Returns conversations ordered by most recent activity.
    """
    conversations = chat_service.get_conversations(
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )
    return conversations


@router.get("/{conversation_id}", response_model=List[MessageResponse])
async def get_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    Get messages for a specific conversation.
    """
    messages = chat_service.get_conversation_messages(
        user_id=current_user.id,
        conversation_id=conversation_id,
    )

    if not messages:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    return messages


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    Delete a conversation and all its messages.
    """
    deleted = chat_service.delete_conversation(
        user_id=current_user.id,
        conversation_id=conversation_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    return {"message": "Conversation deleted successfully"}
