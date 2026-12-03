"""
Loads Hana's config.json once and provides accessor functions.
"""

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config.json"

with open(CONFIG_PATH) as f:
    CONFIG = json.load(f)


def get_name() -> str:
    return CONFIG["name"]


def get_model() -> str:
    return CONFIG["llm"]["model"]


def get_host() -> str:
    return CONFIG["llm"]["host"]


def get_system_prompt() -> str:
    return CONFIG["personality"]["system_prompt"]


def get_traits() -> list:
    return CONFIG["personality"]["traits"]


def get_path(name: str) -> str:
    return CONFIG["paths"][name]


def get_voice_config() -> dict:
    return CONFIG["voice"]