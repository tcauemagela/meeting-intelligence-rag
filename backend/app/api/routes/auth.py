"""
Authentication routes.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.core.security import create_access_token
from app.models.database import User
from app.models.schemas import Token, UserCreate, UserResponse
from app.repositories.user_repository import UserRepository

router = APIRouter()


class LoginRequest(BaseModel):
    """Login request schema."""
    email: EmailStr
    name: str | None = None
    provider: str = "email"
    provider_id: str | None = None


@router.post("/login", response_model=Token)
async def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    """
    Login or register a user.

    For OAuth flows, this endpoint receives the validated user info
    and returns a JWT token.
    """
    user_repo = UserRepository(db)

    # Get or create user
    user_data = UserCreate(
        email=request.email,
        name=request.name,
        provider=request.provider,
        provider_id=request.provider_id,
    )
    user, created = user_repo.get_or_create_by_email(user_data)

    # Update last login
    user_repo.update_last_login(user.id)

    # Create token
    token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        name=user.name,
    )

    return Token(
        access_token=token,
        token_type="bearer",
        expires_in=60 * 60 * 24,  # 24 hours
    )


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
):
    """
    Logout the current user.

    Since we use stateless JWT tokens, this endpoint just returns success.
    Client should discard the token.
    """
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """
    Get current user information.
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        avatar_url=current_user.avatar_url,
        is_active=current_user.is_active,
        last_login_at=current_user.last_login_at,
        created_at=current_user.created_at,
    )


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    name: str | None = None,
    avatar_url: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update current user information.
    """
    user_repo = UserRepository(db)

    update_data = {}
    if name is not None:
        update_data["name"] = name
    if avatar_url is not None:
        update_data["avatar_url"] = avatar_url

    if update_data:
        user = user_repo.update(current_user.id, update_data)
    else:
        user = current_user

    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )
