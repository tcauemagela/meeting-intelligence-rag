#!/usr/bin/env python3
"""
Seed script for populating the database with sample data for testing.
"""

import os
import sys
from datetime import date, datetime, timedelta
from uuid import uuid4

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.config import get_settings
from app.models.database import get_session_factory, User, Video, Conversation, Message


def create_sample_users(db):
    """Create sample users."""
    print("👤 Creating sample users...")

    users = [
        User(
            id=uuid4(),
            email="admin@example.com",
            name="Admin User",
            provider="email",
            is_active=True,
            created_at=datetime.utcnow(),
        ),
        User(
            id=uuid4(),
            email="user@example.com",
            name="Test User",
            provider="email",
            is_active=True,
            created_at=datetime.utcnow(),
        ),
    ]

    for user in users:
        db.add(user)

    db.commit()
    print(f"  ✅ Created {len(users)} users")
    return users


def create_sample_videos(db):
    """Create sample video records."""
    print("🎬 Creating sample videos...")

    videos = [
        Video(
            id=uuid4(),
            notion_page_id=f"notion-{uuid4().hex[:8]}",
            title="Sprint Review 15/11",
            video_url="https://example.com/video1",
            notion_url="https://notion.so/page1",
            meeting_date=date.today() - timedelta(days=7),
            duration_minutes=45,
            participants=["João", "Maria", "Pedro"],
            project="Projeto Alpha",
            tags=["sprint", "review"],
            status="indexed",
            chunk_count=15,
            indexed_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
        ),
        Video(
            id=uuid4(),
            notion_page_id=f"notion-{uuid4().hex[:8]}",
            title="Planning Q4",
            video_url="https://example.com/video2",
            notion_url="https://notion.so/page2",
            meeting_date=date.today() - timedelta(days=14),
            duration_minutes=60,
            participants=["João", "Ana", "Carlos"],
            project="Projeto Alpha",
            tags=["planning", "q4"],
            status="indexed",
            chunk_count=20,
            indexed_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
        ),
        Video(
            id=uuid4(),
            notion_page_id=f"notion-{uuid4().hex[:8]}",
            title="Daily Standup 20/11",
            video_url="https://example.com/video3",
            notion_url="https://notion.so/page3",
            meeting_date=date.today() - timedelta(days=2),
            duration_minutes=15,
            participants=["João", "Maria"],
            project="Projeto Beta",
            tags=["daily"],
            status="pending",
            chunk_count=0,
            created_at=datetime.utcnow(),
        ),
    ]

    for video in videos:
        db.add(video)

    db.commit()
    print(f"  ✅ Created {len(videos)} videos")
    return videos


def create_sample_conversations(db, users):
    """Create sample conversations."""
    print("💬 Creating sample conversations...")

    conversations = []
    user = users[0]

    conv1 = Conversation(
        id=uuid4(),
        user_id=user.id,
        title="Pergunta sobre o deploy",
        created_at=datetime.utcnow() - timedelta(hours=2),
        updated_at=datetime.utcnow() - timedelta(hours=2),
    )
    db.add(conv1)
    conversations.append(conv1)

    conv2 = Conversation(
        id=uuid4(),
        user_id=user.id,
        title="Decisões do planning",
        created_at=datetime.utcnow() - timedelta(days=1),
        updated_at=datetime.utcnow() - timedelta(days=1),
    )
    db.add(conv2)
    conversations.append(conv2)

    db.commit()

    # Add messages
    messages = [
        Message(
            id=uuid4(),
            conversation_id=conv1.id,
            role="user",
            content="Quando foi decidido o deploy da versão 2.0?",
            created_at=datetime.utcnow() - timedelta(hours=2),
        ),
        Message(
            id=uuid4(),
            conversation_id=conv1.id,
            role="assistant",
            content="De acordo com a Sprint Review de 15/11, o deploy da versão 2.0 foi definido para sexta-feira, dia 22.\n\n📹 [Sprint Review 15/11 - 12:34](https://example.com/video1#t=754)\n> \"Decidimos fazer o deploy na sexta, dia 22, após os testes finais...\"",
            sources=[{
                "video_title": "Sprint Review 15/11",
                "timestamp": "12:34",
                "timestamp_seconds": 754,
                "deep_link": "https://example.com/video1#t=754",
                "excerpt": "Decidimos fazer o deploy na sexta, dia 22...",
                "relevance_score": 0.95
            }],
            tokens_used=350,
            latency_ms=1200,
            created_at=datetime.utcnow() - timedelta(hours=2, minutes=-1),
        ),
    ]

    for msg in messages:
        db.add(msg)

    db.commit()
    print(f"  ✅ Created {len(conversations)} conversations with {len(messages)} messages")
    return conversations


def main():
    """Main seed function."""
    print("="*50)
    print("🌱 Seeding database with sample data")
    print("="*50)

    SessionFactory = get_session_factory()
    db = SessionFactory()

    try:
        users = create_sample_users(db)
        videos = create_sample_videos(db)
        conversations = create_sample_conversations(db, users)

        print("\n" + "="*50)
        print("✅ Database seeded successfully!")
        print("="*50)
        print("\n📝 Sample credentials:")
        print("  • admin@example.com")
        print("  • user@example.com")

    except Exception as e:
        print(f"\n❌ Error seeding database: {e}")
        db.rollback()
        sys.exit(1)

    finally:
        db.close()


if __name__ == '__main__':
    main()
