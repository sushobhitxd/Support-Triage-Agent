"""
Conversation management — parsing ticket histories and managing context windows.

Handles the messy reality of multi-turn conversations: different formats,
long histories that exceed token limits, and role normalization.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Role(str, Enum):
    """Standardized roles for conversation turns."""
    CUSTOMER = "customer"
    AGENT = "agent"
    SYSTEM = "system"
    TOOL_RESULT = "tool_result"


@dataclass
class Turn:
    """A single turn in a conversation."""
    role: Role
    content: str
    timestamp: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "role": self.role.value,
            "content": self.content,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Turn:
        return cls(
            role=Role(data["role"]),
            content=data["content"],
            timestamp=data.get("timestamp"),
            metadata=data.get("metadata", {}),
        )


@dataclass
class Conversation:
    """A full conversation with context management."""
    turns: list[Turn] = field(default_factory=list)
    ticket_id: str | None = None
    customer_id: str | None = None
    product_id: str | None = None

    def add_turn(self, role: Role, content: str, **kwargs) -> None:
        """Append a new turn to the conversation."""
        self.turns.append(Turn(role=role, content=content, **kwargs))

    def get_customer_messages(self) -> list[str]:
        """Extract only the customer's messages (useful for routing and RAG queries)."""
        return [t.content for t in self.turns if t.role == Role.CUSTOMER]

    def get_latest_customer_message(self) -> str | None:
        """Get the most recent customer message."""
        for turn in reversed(self.turns):
            if turn.role == Role.CUSTOMER:
                return turn.content
        return None

    def to_dict_list(self) -> list[dict]:
        return [t.to_dict() for t in self.turns]

    def format_for_llm(self, max_turns: int = 20) -> str:
        """
        Format conversation history for injection into an LLM prompt.

        Uses a sliding window: keeps the most recent `max_turns` turns.
        If the conversation is longer, prepends a summary note.

        Args:
            max_turns: Maximum number of recent turns to include.

        Returns:
            Formatted string ready for prompt injection.
        """
        if len(self.turns) <= max_turns:
            window = self.turns
            prefix = ""
        else:
            # Summarize older turns
            dropped = len(self.turns) - max_turns
            prefix = f"[... {dropped} earlier messages omitted for brevity ...]\n\n"
            window = self.turns[-max_turns:]

        lines = []
        for turn in window:
            role_label = turn.role.value.upper()
            lines.append(f"[{role_label}]: {turn.content}")

        return prefix + "\n".join(lines)


# ── Parsing Functions ──

def parse_ticket_json(raw: str | dict | list) -> Conversation:
    """
    Parse a ticket from JSON into a Conversation object.

    Supports multiple input formats:
    1. A list of {"role": "...", "content": "..."} dicts (chat log format)
    2. A dict with "messages" or "conversation" key containing the list above
    3. A dict with "ticket_id", "customer_id", and messages
    4. A raw JSON string of any of the above

    This flexibility is intentional — real-world ticket data comes in many shapes.
    """
    # Step 1: Parse JSON string if needed
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            # Treat as a single customer message (plaintext ticket)
            convo = Conversation()
            convo.add_turn(Role.CUSTOMER, raw.strip())
            return convo

    # Step 2: Handle list of messages directly
    if isinstance(raw, list):
        return _parse_message_list(raw)

    # Step 3: Handle dict with metadata
    if isinstance(raw, dict):
        convo = Conversation()
        convo.ticket_id = raw.get("ticket_id")
        convo.customer_id = raw.get("customer_id")
        convo.product_id = raw.get("product_id")

        # Find the messages list inside the dict
        messages = raw.get("messages") or raw.get("conversation") or raw.get("turns") or []
        if messages:
            parsed = _parse_message_list(messages)
            convo.turns = parsed.turns
        elif "message" in raw:
            # Single-message ticket
            convo.add_turn(Role.CUSTOMER, raw["message"])

        return convo

    # Fallback
    convo = Conversation()
    convo.add_turn(Role.CUSTOMER, str(raw))
    return convo


def _parse_message_list(messages: list[dict]) -> Conversation:
    """Parse a list of message dicts into a Conversation."""
    convo = Conversation()
    for msg in messages:
        # Normalize role names from various formats
        raw_role = msg.get("role", "customer").lower().strip()
        role = _normalize_role(raw_role)
        content = msg.get("content", "") or msg.get("text", "") or msg.get("body", "")
        timestamp = msg.get("timestamp") or msg.get("created_at") or msg.get("time")

        convo.add_turn(role, content, timestamp=timestamp)

    return convo


def _normalize_role(raw_role: str) -> Role:
    """
    Map various role strings to our standard Role enum.

    Real ticket systems use inconsistent role names — this handles that.
    """
    role_map = {
        "customer": Role.CUSTOMER,
        "user": Role.CUSTOMER,
        "client": Role.CUSTOMER,
        "end_user": Role.CUSTOMER,
        "agent": Role.AGENT,
        "support": Role.AGENT,
        "representative": Role.AGENT,
        "rep": Role.AGENT,
        "bot": Role.AGENT,
        "assistant": Role.AGENT,
        "system": Role.SYSTEM,
        "internal": Role.SYSTEM,
        "tool": Role.TOOL_RESULT,
        "tool_result": Role.TOOL_RESULT,
        "function": Role.TOOL_RESULT,
    }
    return role_map.get(raw_role, Role.CUSTOMER)
