"""
API Client for communicating with the backend.
"""

import os
from typing import Any, Dict, List, Optional

import requests

API_URL = os.getenv("API_URL", "http://localhost:8000")


def _get_headers(token: Optional[str] = None) -> Dict[str, str]:
    """Get request headers."""
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def login(email: str, name: Optional[str] = None) -> Dict[str, Any]:
    """
    Login or register a user.

    Args:
        email: User email
        name: User name (optional)

    Returns:
        Token response
    """
    response = requests.post(
        f"{API_URL}/auth/login",
        json={"email": email, "name": name},
        headers=_get_headers(),
    )
    response.raise_for_status()
    return response.json()


def get_current_user(token: str) -> Dict[str, Any]:
    """
    Get current user info.

    Args:
        token: JWT token

    Returns:
        User info
    """
    response = requests.get(
        f"{API_URL}/auth/me",
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json()


def send_message(
    token: str,
    message: str,
    conversation_id: Optional[str] = None,
    filters: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    Send a chat message.

    Args:
        token: JWT token
        message: User message
        conversation_id: Optional conversation ID
        filters: Optional search filters

    Returns:
        Chat response with sources
    """
    payload = {"message": message}
    if conversation_id:
        payload["conversation_id"] = conversation_id
    if filters:
        payload["filters"] = filters

    response = requests.post(
        f"{API_URL}/chat",
        json=payload,
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json()


def get_conversations(token: str) -> List[Dict[str, Any]]:
    """
    Get user's conversations.

    Args:
        token: JWT token

    Returns:
        List of conversations
    """
    response = requests.get(
        f"{API_URL}/conversations",
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json()


def get_conversation_messages(token: str, conversation_id: str) -> List[Dict[str, Any]]:
    """
    Get messages for a conversation.

    Args:
        token: JWT token
        conversation_id: Conversation ID

    Returns:
        List of messages
    """
    response = requests.get(
        f"{API_URL}/conversations/{conversation_id}",
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json()


def delete_conversation(token: str, conversation_id: str) -> bool:
    """
    Delete a conversation.

    Args:
        token: JWT token
        conversation_id: Conversation ID

    Returns:
        True if deleted
    """
    response = requests.delete(
        f"{API_URL}/conversations/{conversation_id}",
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return True


def get_videos(token: str, status: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Get indexed videos.

    Args:
        token: JWT token
        status: Optional status filter

    Returns:
        List of videos
    """
    params = {}
    if status:
        params["status"] = status

    response = requests.get(
        f"{API_URL}/admin/videos",
        params=params,
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json()


def trigger_sync(token: str) -> Dict[str, Any]:
    """
    Trigger a sync from Notion.

    Args:
        token: JWT token

    Returns:
        Sync status
    """
    response = requests.post(
        f"{API_URL}/admin/sync",
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json()


def get_sync_status(token: str) -> Dict[str, Any]:
    """
    Get sync status.

    Args:
        token: JWT token

    Returns:
        Sync status
    """
    response = requests.get(
        f"{API_URL}/admin/sync/status",
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json()


def get_stats(token: str) -> Dict[str, Any]:
    """
    Get ingestion stats.

    Args:
        token: JWT token

    Returns:
        Stats
    """
    response = requests.get(
        f"{API_URL}/admin/stats",
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json()


def get_suggestions(token: str) -> List[str]:
    """
    Get query suggestions.

    Args:
        token: JWT token

    Returns:
        List of suggested queries
    """
    response = requests.get(
        f"{API_URL}/chat/suggestions",
        headers=_get_headers(token),
    )
    response.raise_for_status()
    return response.json().get("suggestions", [])
