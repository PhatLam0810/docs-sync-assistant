# docs-sync-assistant

A daily job that scrapes a Zendesk help center, converts articles to Markdown and syncs only the changes into a Gemini File Search store. A support bot answers from that store with citations.

Gemini is used because the OpenAI Assistants API named in the brief's approach has been retired.

## Try it yourself

You need Python 3.11+ and your own [Gemini API key](https://aistudio.google.com/apikey). The store is created in your account.

```bash
git clone https://github.com/PhatLam0810/docs-sync-assistant.git
cd docs-sync-assistant
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.sample .env                # Windows: copy .env.sample .env, then set API_KEY
python main.py                     # first run loads all articles (about 7 min), later runs only changes
python ask.py "How do I add a YouTube video?"   # ask anything about OptiSigns
```

Quick trial: set `ARTICLE_LIMIT=40` in `.env` to load fewer articles (answers cover only those).

Docker (runs once, exits 0):

```bash
docker build -t docs-sync .
docker run -e API_KEY=... docs-sync main.py
```

Tests: `pip install -r requirements-dev.txt && python -m pytest`

## How it works

The cleaned output of the last full scrape is in [`articles/`](articles/): one `<slug>.md` per article (399 files).

| File | Job |
|---|---|
| `app/config.py` | only reader of environment variables |
| `app/scraper.py` | only caller of the Zendesk API |
| `app/markdown.py` | HTML to Markdown; drops scripts and nav, keeps headings, links, code |
| `app/delta.py` | hashes each file, classifies added / updated / skipped / removed |
| `app/store.py` | only caller of the Gemini API |
| `app/report.py` | publishes the run summary to a gist |

- **Delta without a database:** each document in the store carries `article_id` and `content_hash` as metadata. A changed article is uploaded first and its old copy deleted after indexing.
- **Chunking:** 400 tokens with 40 overlap (whitespace chunker). The `Article URL:` line is repeated about every 200 words so every chunk stays citable.
- **Chunk count** is an estimate from word counts; the API does not report it.
- **Safety:** the job aborts if the scrape returns under 30 articles, so a broken scrape cannot empty the store.

## Daily job and logs

Render Cron Job (Docker runtime, branch `main`), schedule `0 1 * * *` UTC = 08:00 Vietnam time. Environment: `API_KEY`, `GITHUB_TOKEN` (gist scope only), `GIST_ID`. Each run appends its summary to a public gist.

**Logs:** https://gist.github.com/PhatLam0810/9d9e45d885a0e9565981f3c2eadfbd45

| Run (2026-12-21) | added | updated | skipped | failed | chunks (est.) |
|---|---|---|---|---|---|
| Smoke test, 3 articles | 3 | 0 | 0 | 0 | 18 |
| Full load, 399 articles | 396 | 0 | 3 | 0 | 1124 |
| Local rerun | 0 | 0 | 399 | 0 | 0 |
| Render cron job, manual trigger | 0 | 0 | 399 | 0 | 0 |

## Sample answer

AI Studio's Playground has no File Search tool, so the store is queried through `ask.py` with the required system prompt.

![Answer with citation](docs/answer.png)
