"""
User Repository for user data access operations.
Extends BaseRepository with user-specific queries.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.database import User
from app.models.schemas import UserCreate
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for User model operations."""

    def __init__(self, db: Session):
        """Initialize UserRepository."""
        super().__init__(User, db)

    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.

        Args:
            email: User email address

        Returns:
            User instance or None if not found
        """
        return self.db.query(User).filter(User.email == email).first()

    def get_by_provider_id(self, provider: str, provider_id: str) -> Optional[User]:
        """
        Get user by provider and provider ID.

        Args:
            provider: Auth provider name (e.g., 'azure_ad')
            provider_id: Provider-specific user ID

        Returns:
            User instance or None if not found
        """
        return (
            self.db.query(User)
            .filter(User.provider == provider, User.provider_id == provider_id)
            .first()
        )

    def create_user(self, user_data: UserCreate) -> User:
        """
        Create a new user.

        Args:
            user_data: UserCreate schema with user data

        Returns:
            Created User instance
        """
        return self.create(user_data.model_dump())

    def update_last_login(self, user_id) -> Optional[User]:
        """
        Update user's last login timestamp.

        Args:
            user_id: UUID of the user

        Returns:
            Updated User instance
        """
        return self.update(user_id, {"last_login_at": datetime.utcnow()})

    def deactivate_user(self, user_id) -> Optional[User]:
        """
        Deactivate a user account.

        Args:
            user_id: UUID of the user

        Returns:
            Updated User instance
        """
        return self.update(user_id, {"is_active": False})

    def get_or_create_by_email(self, user_data: UserCreate) -> tuple[User, bool]:
        """
        Get existing user by email or create a new one.

        Args:
            user_data: UserCreate schema with user data

        Returns:
            Tuple of (User instance, created: bool)
        """
        existing_user = self.get_by_email(user_data.email)
        if existing_user:
            return existing_user, False

        new_user = self.create_user(user_data)
        return new_user, True
