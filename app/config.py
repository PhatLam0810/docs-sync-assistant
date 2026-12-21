"""The only module that reads environment variables."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    api_key: str
    model: str
    store_name: str
    article_limit: int  # 0 = every article
    github_token: str
    gist_id: str


def load_config() -> Config:
    load_dotenv()
    api_key = os.getenv("API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("Missing API_KEY (or GEMINI_API_KEY). See .env.sample.")
    return Config(
        api_key=api_key,
        model=os.getenv("GEMINI_MODEL") or "gemini-3.6-flash",
        store_name=os.getenv("STORE_NAME") or "support-docs",
        article_limit=int(os.getenv("ARTICLE_LIMIT") or 0),
        github_token=os.getenv("GITHUB_TOKEN", ""),
        gist_id=os.getenv("GIST_ID", ""),
    )
