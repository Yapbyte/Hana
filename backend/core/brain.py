
"""
Hana's brain — talks to Ollama and uses persistent memory.
"""

import re
import ollama

from backend.core import config
from backend.memory import store

client = ollama.Client(host=config.get_host())

EMOTION_PATTERN = re.compile(r"^\s*\[\s*(\w+)\s*\]\s*")

EMOTION_PATTERN_FALLBACK = re.compile(
    r"^\s*(happy|shy|sad|excited|pouty|sleepy|neutral)[\s:,]+",
    re.IGNORECASE,
)

VALID_EMOTIONS = {
    "happy", "shy", "sad", "excited",
    "pouty", "sleepy", "neutral"
}


def parse_emotion(raw_reply: str) -> tuple[str, str]:
    """Extract emotion tag and clean Hana's response."""

    emotion = "neutral"
    clean_text = raw_reply

    match = EMOTION_PATTERN.match(raw_reply)

    if match:
        candidate = match.group(1).lower()
        clean_text = EMOTION_PATTERN.sub("", raw_reply, count=1)

        if candidate in VALID_EMOTIONS:
            emotion = candidate

    else:
        match = EMOTION_PATTERN_FALLBACK.match(raw_reply)

        if match:
            emotion = match.group(1).lower()
            clean_text = EMOTION_PATTERN_FALLBACK.sub(
                "", raw_reply, count=1
            )

    clean_text = re.sub(
        r"\s*\[\s*\w+\s*\]\s*",
        " ",
        clean_text
    ).strip()

    return clean_text, emotion


def chat(user_text: str) -> tuple[str, str]:
    """Generate a response using Hana's personality and memory."""

    # 1. Save explicit memories before generating a response.
    try:
        store.extract_memories(user_text)
    except Exception as e:
        print(f"Memory extraction error: {e}")

    # 2. Load Hana's personality.
    system_content = config.get_system_prompt()

    # 3. Load known facts.
    try:
        facts = store.get_recent_facts()

        if facts:
            system_content += (
                "\n\nKNOWN FACTS ABOUT THE USER:\n" + facts
            )
    except Exception as e:
        print(f"Fact retrieval error: {e}")

    # 4. Retrieve memories relevant to the user's message.
    try:
        memories = store.search_memories(user_text)

        if memories:
            system_content += (
                "\n\nRELEVANT LONG-TERM MEMORIES:\n"
                + memories
                + "\nUse these memories when relevant. "
                  "Do not invent or change their details."
            )
    except Exception as e:
        print(f"Memory retrieval error: {e}")

    # 5. Retrieve recent conversation history.
    try:
        history = store.get_recent_conversations(limit=12)
    except Exception as e:
        print(f"Conversation history error: {e}")
        history = []

    # 6. Construct the conversation.
    messages = [
        {"role": "system", "content": system_content},
        *history,
        {"role": "user", "content": user_text},
    ]

    # 7. Ask Ollama to generate Hana's response.
    try:
        response = client.chat(
            model=config.get_model(),
            messages=messages,
            stream=False,
        )

        raw_reply = response["message"]["content"]

    except Exception as e:
        return (
            f"I can't reach my brain right now... is Ollama running? ({e})",
            "sad"
        )

    # 8. Extract emotion and clean response.
    clean_text, emotion = parse_emotion(raw_reply)

    # 9. Save this conversation.
    try:
        store.save_turn("user", user_text)
        store.save_turn("assistant", clean_text)
        store.extract_facts(user_text)

    except Exception as e:
        print(f"Conversation storage error: {e}")

    return clean_text, emotion