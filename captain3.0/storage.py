"""Storage utilities for Captain chat history and feedback."""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class ChatMessage:
    """Represents a single chat message."""

    id: str
    timestamp: float
    sender: str
    text: str
    feedback_rating: Optional[str] = None
    feedback_note: Optional[str] = None


class ChatStorage:
    """Lightweight JSON-backed storage for chat transcripts and feedback."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.messages: List[ChatMessage] = []
        self.feedback_stats: Dict[str, int] = {"up": 0, "down": 0}
        self._load()

    def add_exchange(self, user_msg: str, captain_msg: str) -> str:
        """Store a user message followed by Captain's response and return Captain's id."""

        user_entry = ChatMessage(
            id=str(uuid.uuid4()), timestamp=time.time(), sender="user", text=user_msg
        )
        captain_entry = ChatMessage(
            id=str(uuid.uuid4()), timestamp=time.time(), sender="captain", text=captain_msg
        )
        self.messages.extend([user_entry, captain_entry])
        self._save()
        return captain_entry.id

    def add_message(self, sender: str, text: str) -> str:
        """Add a single message without pairing (used for auto-suggestions)."""

        entry = ChatMessage(
            id=str(uuid.uuid4()), timestamp=time.time(), sender=sender, text=text
        )
        self.messages.append(entry)
        self._save()
        return entry.id

    def add_feedback(self, message_id: str, rating: str, note: Optional[str] = None) -> None:
        """Attach feedback to a Captain message and track simple stats."""

        for msg in self.messages:
            if msg.id == message_id:
                msg.feedback_rating = rating
                msg.feedback_note = note
                if rating in self.feedback_stats:
                    self.feedback_stats[rating] += 1
                self._save()
                return

    def get_all_messages(self) -> List[ChatMessage]:
        return list(self.messages)

    def get_recent_messages(self, limit: int = 50) -> List[ChatMessage]:
        return self.messages[-limit:]

    def get_feedback_summary(self) -> Dict[str, int]:
        return dict(self.feedback_stats)

    def clear(self) -> None:
        self.messages = []
        self.feedback_stats = {"up": 0, "down": 0}
        self._save()

    def _save(self) -> None:
        payload = {
            "messages": [asdict(m) for m in self.messages],
            "feedback": self.feedback_stats,
        }
        try:
            self.path.write_text(json.dumps(payload, indent=2))
        except OSError:
            print("✗ Failed to persist chat history")

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            payload = json.loads(self.path.read_text())
            self.messages = [ChatMessage(**m) for m in payload.get("messages", [])]
            self.feedback_stats = payload.get("feedback", {"up": 0, "down": 0})
        except (OSError, json.JSONDecodeError):
            print("✗ Failed to load chat history, starting fresh")
            self.messages = []
            self.feedback_stats = {"up": 0, "down": 0}

