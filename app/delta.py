"""Pure delta logic: what changed since the last run."""

import hashlib
import math
from dataclasses import dataclass, field

MAX_TOKENS_PER_CHUNK = 400
OVERLAP_TOKENS = 40


@dataclass(frozen=True)
class Page:
    article_id: str
    slug: str
    text: str

    @property
    def content_hash(self) -> str:
        return hashlib.sha256(self.text.encode()).hexdigest()


@dataclass(frozen=True)
class StoredDoc:
    name: str
    article_id: str
    content_hash: str
    failed: bool = False


@dataclass
class Plan:
    added: list[Page] = field(default_factory=list)
    updated: list[Page] = field(default_factory=list)
    skipped: list[Page] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)  # article ids gone from the source
    stale: dict[str, list[str]] = field(default_factory=dict)  # article id -> old document names


def make_plan(pages: list[Page], docs: list[StoredDoc]) -> Plan:
    by_article: dict[str, list[StoredDoc]] = {}
    for doc in docs:
        by_article.setdefault(doc.article_id, []).append(doc)

    plan = Plan()
    for page in pages:
        existing = by_article.pop(page.article_id, [])
        current = next(
            (d for d in existing if d.content_hash == page.content_hash and not d.failed), None
        )
        if current:
            plan.skipped.append(page)
        elif existing:
            plan.updated.append(page)
        else:
            plan.added.append(page)
        # Also cleans up duplicates left behind by an interrupted run.
        old = [d.name for d in existing if d is not current]
        if old:
            plan.stale[page.article_id] = old

    for article_id, leftovers in by_article.items():
        plan.removed.append(article_id)
        plan.stale[article_id] = [d.name for d in leftovers]
    return plan


def estimate_chunks(text: str) -> int:
    """Gemini does not report chunk counts, so estimate them from the word count."""
    words = len(text.split())
    step = MAX_TOKENS_PER_CHUNK - OVERLAP_TOKENS
    return max(1, math.ceil((words - OVERLAP_TOKENS) / step))
