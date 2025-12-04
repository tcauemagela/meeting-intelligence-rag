"""
Conversation Repository for chat history data access operations.
Extends BaseRepository with conversation-specific queries.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.database import Conversation, Message
from app.models.schemas import ConversationCreate, MessageCreate
from app.repositories.base_repository import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    """Repository for Conversation and Message model operations."""

    def __init__(self, db: Session):
        """Initialize ConversationRepository."""
        super().__init__(Conversation, db)

    def create_conversation(self, user_id: UUID, data: ConversationCreate) -> Conversation:
        """
        Create a new conversation for a user.

        Args:
            user_id: UUID of the user
            data: ConversationCreate schema

        Returns:
            Created Conversation instance
        """
        conversation_dict = data.model_dump()
        conversation_dict["user_id"] = user_id
        return self.create(conversation_dict)

    def get_user_conversations(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Conversation]:
        """
        Get all conversations for a user.

        Args:
            user_id: UUID of the user
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of Conversation instances
        """
        return (
            self.db.query(Conversation)
            .filter(Conversation.user_id == user_id)
            .order_by(desc(Conversation.updated_at))
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_conversation_with_messages(
        self,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Optional[Conversation]:
        """
        Get a conversation with all its messages.

        Args:
            conversation_id: UUID of the conversation
            user_id: UUID of the user (for authorization)

        Returns:
            Conversation instance with messages or None
        """
        return (
            self.db.query(Conversation)
            .filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
            .first()
        )

    def add_message(
        self,
        conversation_id: UUID,
        message_data: MessageCreate,
    ) -> Message:
        """
        Add a message to a conversation.

        Args:
            conversation_id: UUID of the conversation
            message_data: MessageCreate schema

        Returns:
            Created Message instance
        """
        message_dict = message_data.model_dump()
        message_dict["conversation_id"] = conversation_id

        message = Message(**message_dict)
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        # Update conversation's updated_at
        conversation = self.get_by_id(conversation_id)
        if conversation:
            from datetime import datetime

            conversation.updated_at = datetime.utcnow()
            self.db.commit()

        return message

    def get_messages(
        self,
        conversation_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Message]:
        """
        Get messages for a conversation.

        Args:
            conversation_id: UUID of the conversation
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of Message instances
        """
        return (
            self.db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_last_messages(
        self,
        conversation_id: UUID,
        count: int = 10,
    ) -> List[Message]:
        """
        Get the last N messages from a conversation.

        Args:
            conversation_id: UUID of the conversation
            count: Number of messages to retrieve

        Returns:
            List of Message instances (ordered chronologically)
        """
        messages = (
            self.db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(desc(Message.created_at))
            .limit(count)
            .all()
        )
        return list(reversed(messages))

    def update_conversation_title(
        self,
        conversation_id: UUID,
        title: str,
    ) -> Optional[Conversation]:
        """
        Update conversation title.

        Args:
            conversation_id: UUID of the conversation
            title: New title

        Returns:
            Updated Conversation instance
        """
        return self.update(conversation_id, {"title": title})

    def delete_conversation(self, conversation_id: UUID, user_id: UUID) -> bool:
        """
        Delete a conversation (cascade deletes messages).

        Args:
            conversation_id: UUID of the conversation
            user_id: UUID of the user (for authorization)

        Returns:
            True if deleted, False if not found or unauthorized
        """
        conversation = self.get_conversation_with_messages(conversation_id, user_id)
        if not conversation:
            return False

        self.db.delete(conversation)
        self.db.commit()
        return True

    def count_user_conversations(self, user_id: UUID) -> int:
        """
        Count total conversations for a user.

        Args:
            user_id: UUID of the user

        Returns:
            Number of conversations
        """
        return (
            self.db.query(Conversation)
            .filter(Conversation.user_id == user_id)
            .count()
        )

    def count_messages(self, conversation_id: UUID) -> int:
        """
        Count messages in a conversation.

        Args:
            conversation_id: UUID of the conversation

        Returns:
            Number of messages
        """
        return (
            self.db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .count()
        )
