"""
Hana's brain — sends text to Ollama, returns the reply text.
No emotion tags. No memory. Just conversation.
"""

import ollama
from backend.core import config

client = ollama.Client(host=config.get_host())


def chat(user_text: str) -> str:
    """Send a message to Ollama. Return the reply text."""
    
    messages = [
        {"role": "system", "content": config.get_system_prompt()},
        {"role": "user", "content": user_text},
    ]
    
    try:
        response = client.chat(
            model=config.get_model(),
            messages=messages,
            stream=False,
        )
        return response["message"]["content"].strip()
    except Exception as e:
        return f"I can't reach my brain right now... is Ollama running? ({e})"