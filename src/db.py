"""
Storage layer — SQLite persistence for tickets, sessions, and audit logs.

Uses aiosqlite for async operations. All database interactions go through
the Database class so there's a single place to debug persistence issues.
"""

import aiosqlite
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Default path, overridden by config/settings.yaml at runtime
DEFAULT_DB_PATH = "./data/triage.db"


class Database:
    """Async SQLite wrapper for tickets, sessions, and audit events."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def connect(self):
        """Open connection and create tables if they don't exist."""
        # Ensure the parent directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._create_tables()

    async def close(self):
        """Close the database connection."""
        if self._conn:
            await self._conn.close()
            self._conn = None

    async def _create_tables(self):
        """Initialize database schema."""
        await self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS tickets (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                customer_id TEXT,
                conversation_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                resolution_summary TEXT
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                ticket_id TEXT NOT NULL,
                product_id TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                tools_called_json TEXT NOT NULL DEFAULT '[]',
                status TEXT NOT NULL DEFAULT 'active',
                FOREIGN KEY (ticket_id) REFERENCES tickets(id)
            );

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                event_data_json TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            );
        """)
        await self._conn.commit()

    # ── Ticket Operations ──

    async def save_ticket(
        self,
        ticket_id: str,
        product_id: str,
        conversation: list[dict],
        customer_id: str | None = None,
    ) -> None:
        """Insert or update a ticket."""
        now = datetime.now(timezone.utc).isoformat()
        await self._conn.execute(
            """
            INSERT INTO tickets (id, product_id, customer_id, conversation_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                conversation_json = excluded.conversation_json,
                product_id = excluded.product_id
            """,
            (ticket_id, product_id, customer_id, json.dumps(conversation), now),
        )
        await self._conn.commit()

    async def resolve_ticket(self, ticket_id: str, summary: str) -> None:
        """Mark a ticket as resolved."""
        now = datetime.now(timezone.utc).isoformat()
        await self._conn.execute(
            "UPDATE tickets SET status = 'resolved', resolved_at = ?, resolution_summary = ? WHERE id = ?",
            (now, summary, ticket_id),
        )
        await self._conn.commit()

    async def get_ticket(self, ticket_id: str) -> dict | None:
        """Retrieve a ticket by ID."""
        cursor = await self._conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
        row = await cursor.fetchone()
        if row is None:
            return None
        result = dict(row)
        result["conversation"] = json.loads(result.pop("conversation_json"))
        return result

    # ── Session Operations ──

    async def create_session(self, session_id: str, ticket_id: str, product_id: str) -> None:
        """Start a new triage session for a ticket."""
        now = datetime.now(timezone.utc).isoformat()
        await self._conn.execute(
            "INSERT INTO sessions (id, ticket_id, product_id, started_at) VALUES (?, ?, ?, ?)",
            (session_id, ticket_id, product_id, now),
        )
        await self._conn.commit()

    async def update_session_tools(self, session_id: str, tools_called: list[str]) -> None:
        """Update the list of tools that have been called in this session."""
        await self._conn.execute(
            "UPDATE sessions SET tools_called_json = ? WHERE id = ?",
            (json.dumps(tools_called), session_id),
        )
        await self._conn.commit()

    async def end_session(self, session_id: str, status: str = "completed") -> None:
        """Mark a session as ended."""
        now = datetime.now(timezone.utc).isoformat()
        await self._conn.execute(
            "UPDATE sessions SET ended_at = ?, status = ? WHERE id = ?",
            (now, status, session_id),
        )
        await self._conn.commit()

    async def get_session(self, session_id: str) -> dict | None:
        """Retrieve a session by ID."""
        cursor = await self._conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
        row = await cursor.fetchone()
        if row is None:
            return None
        result = dict(row)
        result["tools_called"] = json.loads(result.pop("tools_called_json"))
        return result

    # ── Audit Logging ──

    async def log_event(self, session_id: str, event_type: str, event_data: dict[str, Any]) -> None:
        """
        Write an audit event. Every reasoning step, tool call, safety flag,
        and final response is logged here for compliance and debugging.

        event_type examples: 'reasoning', 'tool_call', 'tool_result',
                            'safety_flag', 'routing', 'response', 'error'
        """
        now = datetime.now(timezone.utc).isoformat()
        await self._conn.execute(
            "INSERT INTO audit_log (session_id, timestamp, event_type, event_data_json) VALUES (?, ?, ?, ?)",
            (session_id, now, event_type, json.dumps(event_data, default=str)),
        )
        await self._conn.commit()

    async def get_audit_log(self, session_id: str) -> list[dict]:
        """Retrieve all audit events for a session, ordered chronologically."""
        cursor = await self._conn.execute(
            "SELECT * FROM audit_log WHERE session_id = ? ORDER BY id ASC",
            (session_id,),
        )
        rows = await cursor.fetchall()
        results = []
        for row in rows:
            entry = dict(row)
            entry["event_data"] = json.loads(entry.pop("event_data_json"))
            results.append(entry)
        return results
