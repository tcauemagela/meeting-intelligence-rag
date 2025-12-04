"""
Chat Service - Handles chat interactions and conversation management.
"""

import logging
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    MessageCreate,
    MessageResponse,
    SearchFilters,
)
from app.repositories.conversation_repository import ConversationRepository
from app.services.rag_orchestrator import RAGOrchestrator

logger = logging.getLogger(__name__)


class ChatService:
    """
    Service for chat operations.

    Follows Single Responsibility Principle - handles chat logic only.
    """

    def __init__(
        self,
        db: Session,
        rag_orchestrator: Optional[RAGOrchestrator] = None,
    ):
        """
        Initialize ChatService.

        Args:
            db: Database session
            rag_orchestrator: RAGOrchestrator instance
        """
        self.db = db
        self.conversation_repo = ConversationRepository(db)
        self.rag = rag_orchestrator or RAGOrchestrator()

    def process_message(
        self,
        user_id: UUID,
        request: ChatRequest,
    ) -> ChatResponse:
        """
        Process a chat message and generate response.

        Args:
            user_id: User ID
            request: ChatRequest with message and optional conversation_id

        Returns:
            ChatResponse with response and sources
        """
        # Get or create conversation
        if request.conversation_id:
            conversation = self.conversation_repo.get_conversation_with_messages(
                request.conversation_id, user_id
            )
            if not conversation:
                # Create new if not found
                conversation = self.conversation_repo.create_conversation(
                    user_id, ConversationCreate()
                )
        else:
            conversation = self.conversation_repo.create_conversation(
                user_id, ConversationCreate()
            )

        # Get conversation history
        history = self._get_conversation_history(conversation.id)

        # Parse filters from request
        filters = None
        if request.filters:
            filters = SearchFilters(**request.filters)

        # Save user message
        self.conversation_repo.add_message(
            conversation.id,
            MessageCreate(role="user", content=request.message),
        )

        # Process through RAG
        response_text, sources, tokens_used, latency_ms = self.rag.process_query(
            query=request.message,
            filters=filters,
            conversation_history=history,
        )

        # Save assistant message
        self.conversation_repo.add_message(
            conversation.id,
            MessageCreate(
                role="assistant",
                content=response_text,
                sources=[s.model_dump() for s in sources],
                tokens_used=tokens_used,
                latency_ms=latency_ms,
            ),
        )

        # Update conversation title if first message
        if len(history) == 0:
            title = self._generate_title(request.message)
            self.conversation_repo.update_conversation_title(conversation.id, title)

        return ChatResponse(
            response=response_text,
            conversation_id=conversation.id,
            sources=sources,
            tokens_used=tokens_used,
            latency_ms=latency_ms,
        )

    def _get_conversation_history(self, conversation_id: UUID) -> List[dict]:
        """
        Get conversation history for context.

        Args:
            conversation_id: Conversation ID

        Returns:
            List of message dictionaries
        """
        messages = self.conversation_repo.get_last_messages(conversation_id, count=10)
        return [{"role": m.role, "content": m.content} for m in messages]

    def _generate_title(self, first_message: str) -> str:
        """
        Generate a title for the conversation based on first message.

        Args:
            first_message: First user message

        Returns:
            Generated title
        """
        # Simple truncation for now
        title = first_message[:50]
        if len(first_message) > 50:
            title += "..."
        return title

    def get_conversations(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> List[dict]:
        """
        Get user's conversations.

        Args:
            user_id: User ID
            skip: Pagination skip
            limit: Pagination limit

        Returns:
            List of conversation dictionaries
        """
        conversations = self.conversation_repo.get_user_conversations(
            user_id, skip=skip, limit=limit
        )
        return [
            {
                "id": str(c.id),
                "title": c.title,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
            }
            for c in conversations
        ]

    def get_conversation_messages(
        self,
        user_id: UUID,
        conversation_id: UUID,
    ) -> List[MessageResponse]:
        """
        Get messages for a conversation.

        Args:
            user_id: User ID
            conversation_id: Conversation ID

        Returns:
            List of MessageResponse
        """
        conversation = self.conversation_repo.get_conversation_with_messages(
            conversation_id, user_id
        )
        if not conversation:
            return []

        messages = self.conversation_repo.get_messages(conversation_id)
        return [
            MessageResponse(
                id=m.id,
                conversation_id=m.conversation_id,
                role=m.role,
                content=m.content,
                sources=m.sources,
                tokens_used=m.tokens_used,
                latency_ms=m.latency_ms,
                created_at=m.created_at,
            )
            for m in messages
        ]

    def delete_conversation(self, user_id: UUID, conversation_id: UUID) -> bool:
        """
        Delete a conversation.

        Args:
            user_id: User ID
            conversation_id: Conversation ID

        Returns:
            True if deleted
        """
        return self.conversation_repo.delete_conversation(conversation_id, user_id)
