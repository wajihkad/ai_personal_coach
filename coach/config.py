from __future__ import annotations

# All the settings: config.toml for the normal ones, .env for the secrets.
# Other modules import `settings` and never read these files themselves.
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

_ROOT = Path(__file__).parent.parent


@dataclass
class Settings:
    data_dir: Path
    chat_model: str
    openai_api_key: str  # empty if it is not set


def _load() -> Settings:
    load_dotenv()
    with open(_ROOT / "config.toml", "rb") as file:
        coach = tomllib.load(file)["coach"]
    return Settings(
        data_dir=_ROOT / coach["data_dir"],
        chat_model=coach["chat_model"],
        openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
    )


settings = _load()
