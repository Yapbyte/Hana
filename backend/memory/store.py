
"""
Hana's memory — persistent conversations, facts, and important memories.
"""

import re
import sqlite3
from datetime import datetime
from pathlib import Path

from backend.core import config

DB_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / config.get_path("memory_db")
)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def _connect():
    return sqlite3.connect(DB_PATH)


def init_db():
    """Create memory tables without deleting existing data."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS facts (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'important',
                created_at TEXT NOT NULL
            )
        """)


def save_turn(role: str, content: str):
    """Save one conversation message."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO conversations (role, content, timestamp)
            VALUES (?, ?, ?)
            """,
            (role, content, datetime.now().isoformat()),
        )


def save_fact(key: str, value: str):
    """Insert or update a fact."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO facts (key, value, updated_at)
            VALUES (?, ?, ?)
            """,
            (key, value, datetime.now().isoformat()),
        )


def extract_facts(text: str):
    """Extract simple personal facts."""
    name_match = re.search(
        r"\bmy name is ([\w]+)",
        text,
        re.IGNORECASE,
    )

    if name_match:
        save_fact("name", name_match.group(1).capitalize())

    like_match = re.search(
        r"\bi (?:like|love) ([\w\s]+)",
        text,
        re.IGNORECASE,
    )

    if like_match:
        save_fact("likes", like_match.group(1).strip().lower())


def save_memory(content: str, category: str = "important"):
    """Save an important memory without overwriting other memories."""
    content = content.strip()

    if not content:
        return

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO memories (content, category, created_at)
            VALUES (?, ?, ?)
            """,
            (content, category, datetime.now().isoformat()),
        )


def extract_memories(text: str) -> bool:
    """
    Save information when the user explicitly asks Hana to remember it.
    Returns True when a memory was saved.
    """
    patterns = [
        r"\bremember(?: that)?\s+(.+)",
        r"\bdon't forget(?: that)?\s+(.+)",
        r"\bdo not forget(?: that)?\s+(.+)",
        r"\bkeep in mind(?: that)?\s+(.+)",
        r"\bnote that\s+(.+)",
        r"\bremind me(?: that)?\s+(.+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            memory = match.group(1).strip(" .,!?\t")

            # Ignore vague requests that contain no actual information.
            if memory.lower() in {
                "something",
                "something for me",
                "this",
                "that",
                "it",
            }:
                return False

            if memory:
                save_memory(memory)
                return True

    return False


def search_memories(query: str, limit: int = 5) -> str:
    """Find memories relevant to the current message."""
    stop_words = {
        "the", "a", "an", "is", "are", "was", "were",
        "i", "me", "my", "you", "your", "we", "our",
        "when", "what", "where", "who", "how", "does",
        "do", "did", "have", "has", "had", "at", "to",
        "for", "of", "in", "on", "and", "or", "it",
        "that", "this", "please", "tell", "remember",
    }

    words = {
        word.lower()
        for word in re.findall(r"\b\w+\b", query)
        if len(word) > 2 and word.lower() not in stop_words
    }

    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, content, category, created_at
            FROM memories
            ORDER BY id DESC
            LIMIT 500
            """
        ).fetchall()

    if not rows:
        return ""

    scored = []

    for memory_id, content, category, created_at in rows:
        memory_words = {
            word.lower()
            for word in re.findall(r"\b\w+\b", content)
        }

        score = len(words.intersection(memory_words))

        if score > 0:
            scored.append(
                (score, memory_id, content, category, created_at)
            )

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)

    if not scored:
        return ""

    return "\n".join(
        f"- {content}"
        for _, _, content, _, _ in scored[:limit]
    )


def get_recent_facts(limit: int = 10) -> str:
    """Return saved facts."""
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT key, value
            FROM facts
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return "\n".join(
        f"- {key}: {value}" for key, value in rows
    )


def get_recent_conversations(limit: int = 12) -> list:
    """Retrieve recent conversation messages in chronological order."""
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT role, content
            FROM conversations
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [
        {"role": role, "content": content}
        for role, content in reversed(rows)
    ]


# Initialize database tables when this module loads.
init_db()