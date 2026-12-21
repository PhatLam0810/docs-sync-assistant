"""Daily job: scrape, convert to Markdown, upload only what changed. Runs once and exits."""

import logging
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from app import delta, report, store
from app.config import load_config
from app.markdown import slug_for, to_markdown
from app.scraper import fetch_articles

MIN_ARTICLES = 30
WORKERS = 8
OUTPUT_DIR = Path("articles")

log = logging.getLogger("sync")


def scrape(limit: int) -> list[delta.Page]:
    pages = [delta.Page(str(a["id"]), slug_for(a), to_markdown(a)) for a in fetch_articles(limit)]
    OUTPUT_DIR.mkdir(exist_ok=True)
    for page in pages:
        (OUTPUT_DIR / f"{page.slug}.md").write_text(page.text, encoding="utf-8")
    return pages


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    config = load_config()

    pages = scrape(config.article_limit)
    log.info("Scraped %d articles", len(pages))
    # A broken or partial scrape must never wipe the store.
    if not config.article_limit and len(pages) < MIN_ARTICLES:
        log.error("Only %d articles returned, aborting", len(pages))
        return 1

    client = store.make_client(config.api_key)
    store_id = store.get_or_create_store(client, config.store_name)
    plan = delta.make_plan(pages, store.list_docs(client, store_id))
    if config.article_limit:  # a limited run cannot tell which articles were removed
        for article_id in plan.removed:
            del plan.stale[article_id]
        plan.removed = []

    def sync(page: delta.Page) -> None:
        store.upload(client, store_id, page)
        # Delete old versions only after the new one is indexed.
        for name in plan.stale.get(page.article_id, []):
            store.delete_doc(client, name)

    uploaded, failed = [], 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        jobs = {pool.submit(sync, page): page for page in plan.added + plan.updated}
        for job in as_completed(jobs):
            try:
                job.result()
                uploaded.append(jobs[job])
            except Exception:
                failed += 1
                log.exception("Upload failed: %s", jobs[job].slug)

    changed = {p.article_id for p in plan.added + plan.updated}
    for article_id, names in plan.stale.items():
        if article_id not in changed:
            for name in names:
                store.delete_doc(client, name)

    added_ids = {p.article_id for p in plan.added}
    summary = {
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "added": sum(p.article_id in added_ids for p in uploaded),
        "updated": sum(p.article_id not in added_ids for p in uploaded),
        "skipped": len(plan.skipped),
        "removed": len(plan.removed),
        "failed": failed,
        "files_embedded": len(uploaded),
        "chunks_embedded_estimate": sum(delta.estimate_chunks(p.text) for p in uploaded),
    }
    log.info("Run summary: %s", summary)

    if config.github_token and config.gist_id:
        report.publish(config.github_token, config.gist_id, summary)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
