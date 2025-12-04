"""
Notion Service for interacting with Notion API.
Handles fetching and parsing meeting data from Notion database.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from notion_client import Client

from app.config import get_settings
from app.models.schemas import TranscriptSegment, VideoCreate

logger = logging.getLogger(__name__)


class NotionService:
    """
    Service for Notion API operations.

    Follows Single Responsibility Principle - handles only Notion-related operations.
    """

    def __init__(self, api_key: Optional[str] = None, database_id: Optional[str] = None):
        """
        Initialize NotionService.

        Args:
            api_key: Notion API key (optional, uses settings if not provided)
            database_id: Notion database ID (optional, uses settings if not provided)
        """
        settings = get_settings()
        self.api_key = api_key or settings.notion_api_key
        self.database_id = database_id or settings.notion_database_id

        if not self.api_key:
            raise ValueError("Notion API key is required")
        if not self.database_id:
            raise ValueError("Notion database ID is required")

        self.client = Client(auth=self.api_key)

    def get_modified_pages(self, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Get pages modified since a given datetime.

        Args:
            since: Datetime to filter from (None for all pages)

        Returns:
            List of Notion page objects
        """
        filter_params = {}

        if since:
            filter_params["filter"] = {
                "property": "last_edited_time",
                "date": {"after": since.isoformat()},
            }

        all_pages = []
        has_more = True
        start_cursor = None

        while has_more:
            response = self.client.databases.query(
                database_id=self.database_id,
                start_cursor=start_cursor,
                **filter_params,
            )

            all_pages.extend(response.get("results", []))
            has_more = response.get("has_more", False)
            start_cursor = response.get("next_cursor")

        logger.info(f"Found {len(all_pages)} pages from Notion")
        return all_pages

    def get_page_content(self, page_id: str) -> str:
        """
        Get the content of a Notion page.

        Args:
            page_id: Notion page ID

        Returns:
            Page content as text
        """
        blocks = self._get_all_blocks(page_id)
        content = self._blocks_to_text(blocks)
        return content

    def _get_all_blocks(self, block_id: str) -> List[Dict[str, Any]]:
        """
        Get all blocks from a page recursively.

        Args:
            block_id: Block/Page ID

        Returns:
            List of block objects
        """
        all_blocks = []
        has_more = True
        start_cursor = None

        while has_more:
            response = self.client.blocks.children.list(
                block_id=block_id,
                start_cursor=start_cursor,
                page_size=100,
            )

            blocks = response.get("results", [])
            all_blocks.extend(blocks)

            # Recursively get children for blocks that have them
            for block in blocks:
                if block.get("has_children", False):
                    child_blocks = self._get_all_blocks(block["id"])
                    all_blocks.extend(child_blocks)

            has_more = response.get("has_more", False)
            start_cursor = response.get("next_cursor")

        return all_blocks

    def _blocks_to_text(self, blocks: List[Dict[str, Any]]) -> str:
        """
        Convert Notion blocks to plain text.

        Args:
            blocks: List of Notion block objects

        Returns:
            Text content
        """
        text_parts = []

        for block in blocks:
            block_type = block.get("type")

            if block_type == "paragraph":
                text = self._extract_rich_text(block.get("paragraph", {}).get("rich_text", []))
                if text:
                    text_parts.append(text)

            elif block_type == "heading_1":
                text = self._extract_rich_text(block.get("heading_1", {}).get("rich_text", []))
                if text:
                    text_parts.append(f"# {text}")

            elif block_type == "heading_2":
                text = self._extract_rich_text(block.get("heading_2", {}).get("rich_text", []))
                if text:
                    text_parts.append(f"## {text}")

            elif block_type == "heading_3":
                text = self._extract_rich_text(block.get("heading_3", {}).get("rich_text", []))
                if text:
                    text_parts.append(f"### {text}")

            elif block_type == "bulleted_list_item":
                text = self._extract_rich_text(
                    block.get("bulleted_list_item", {}).get("rich_text", [])
                )
                if text:
                    text_parts.append(f"• {text}")

            elif block_type == "numbered_list_item":
                text = self._extract_rich_text(
                    block.get("numbered_list_item", {}).get("rich_text", [])
                )
                if text:
                    text_parts.append(f"- {text}")

            elif block_type == "code":
                text = self._extract_rich_text(block.get("code", {}).get("rich_text", []))
                if text:
                    text_parts.append(f"```\n{text}\n```")

            elif block_type == "quote":
                text = self._extract_rich_text(block.get("quote", {}).get("rich_text", []))
                if text:
                    text_parts.append(f"> {text}")

            elif block_type == "callout":
                text = self._extract_rich_text(block.get("callout", {}).get("rich_text", []))
                if text:
                    text_parts.append(f"📌 {text}")

            elif block_type == "toggle":
                text = self._extract_rich_text(block.get("toggle", {}).get("rich_text", []))
                if text:
                    text_parts.append(text)

        return "\n".join(text_parts)

    def _extract_rich_text(self, rich_text: List[Dict[str, Any]]) -> str:
        """
        Extract plain text from Notion rich text array.

        Args:
            rich_text: Notion rich text array

        Returns:
            Plain text string
        """
        return "".join(item.get("plain_text", "") for item in rich_text)

    def parse_page_properties(self, page: Dict[str, Any]) -> VideoCreate:
        """
        Parse Notion page properties into VideoCreate schema.

        Args:
            page: Notion page object

        Returns:
            VideoCreate schema
        """
        properties = page.get("properties", {})
        page_id = page.get("id", "")

        # Extract title
        title = ""
        title_prop = properties.get("Título") or properties.get("Title") or properties.get("Name")
        if title_prop:
            if title_prop.get("type") == "title":
                title = self._extract_rich_text(title_prop.get("title", []))

        # Extract video URL
        video_url = None
        url_prop = properties.get("Link do Vídeo") or properties.get("Video URL") or properties.get("URL")
        if url_prop and url_prop.get("type") == "url":
            video_url = url_prop.get("url")

        # Extract meeting date
        meeting_date = None
        date_prop = properties.get("Data") or properties.get("Date")
        if date_prop and date_prop.get("type") == "date":
            date_value = date_prop.get("date")
            if date_value and date_value.get("start"):
                meeting_date = datetime.fromisoformat(date_value["start"]).date()

        # Extract participants
        participants = []
        participants_prop = properties.get("Participantes") or properties.get("Participants")
        if participants_prop and participants_prop.get("type") == "multi_select":
            participants = [
                item.get("name", "") for item in participants_prop.get("multi_select", [])
            ]

        # Extract project
        project = None
        project_prop = properties.get("Projeto") or properties.get("Project")
        if project_prop and project_prop.get("type") == "select":
            select_value = project_prop.get("select")
            if select_value:
                project = select_value.get("name")

        # Extract tags
        tags = []
        tags_prop = properties.get("Tags")
        if tags_prop and tags_prop.get("type") == "multi_select":
            tags = [item.get("name", "") for item in tags_prop.get("multi_select", [])]

        # Extract duration
        duration_minutes = None
        duration_prop = properties.get("Duração") or properties.get("Duration")
        if duration_prop and duration_prop.get("type") == "number":
            duration_minutes = duration_prop.get("number")

        # Build Notion URL
        notion_url = f"https://notion.so/{page_id.replace('-', '')}"

        return VideoCreate(
            notion_page_id=page_id,
            title=title or "Untitled Meeting",
            video_url=video_url,
            notion_url=notion_url,
            meeting_date=meeting_date,
            duration_minutes=duration_minutes,
            participants=participants,
            project=project,
            tags=tags,
        )

    def parse_transcription(self, content: str) -> List[TranscriptSegment]:
        """
        Parse transcription content into segments.

        Expected format:
        [00:00:00] Speaker: Text...
        [00:01:30] Another Speaker: More text...

        Args:
            content: Raw transcription text

        Returns:
            List of TranscriptSegment
        """
        import re

        segments = []
        # Pattern: [HH:MM:SS] Speaker: Text
        pattern = r"\[(\d{1,2}:\d{2}:\d{2})\]\s*([^:]+):\s*(.+?)(?=\[\d{1,2}:\d{2}:\d{2}\]|$)"

        matches = re.findall(pattern, content, re.DOTALL)

        for match in matches:
            timestamp, speaker, text = match
            timestamp = timestamp.strip()
            speaker = speaker.strip()
            text = text.strip()

            # Convert timestamp to seconds
            timestamp_seconds = self._timestamp_to_seconds(timestamp)

            segments.append(
                TranscriptSegment(
                    timestamp=timestamp,
                    timestamp_seconds=timestamp_seconds,
                    speaker=speaker,
                    text=text,
                )
            )

        # If no structured format found, try simpler pattern
        if not segments:
            # Try pattern without speaker: [00:00:00] Text
            simple_pattern = r"\[(\d{1,2}:\d{2}:\d{2})\]\s*(.+?)(?=\[\d{1,2}:\d{2}:\d{2}\]|$)"
            matches = re.findall(simple_pattern, content, re.DOTALL)

            for match in matches:
                timestamp, text = match
                timestamp = timestamp.strip()
                text = text.strip()
                timestamp_seconds = self._timestamp_to_seconds(timestamp)

                segments.append(
                    TranscriptSegment(
                        timestamp=timestamp,
                        timestamp_seconds=timestamp_seconds,
                        speaker=None,
                        text=text,
                    )
                )

        # If still no segments, treat entire content as one segment
        if not segments and content.strip():
            segments.append(
                TranscriptSegment(
                    timestamp="00:00:00",
                    timestamp_seconds=0,
                    speaker=None,
                    text=content.strip(),
                )
            )

        logger.info(f"Parsed {len(segments)} transcription segments")
        return segments

    def _timestamp_to_seconds(self, timestamp: str) -> int:
        """
        Convert timestamp string to seconds.

        Args:
            timestamp: Timestamp in format HH:MM:SS or MM:SS

        Returns:
            Total seconds
        """
        parts = timestamp.split(":")
        if len(parts) == 3:
            hours, minutes, seconds = map(int, parts)
            return hours * 3600 + minutes * 60 + seconds
        elif len(parts) == 2:
            minutes, seconds = map(int, parts)
            return minutes * 60 + seconds
        else:
            return 0
