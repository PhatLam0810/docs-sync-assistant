from app.delta import Page, StoredDoc, estimate_chunks, make_plan
from app.markdown import slug_for, to_markdown

ARTICLE = {
    "id": 1,
    "title": "Add a video",
    "html_url": "https://support.example.com/hc/en-us/articles/1-Add-a-Video",
    "body": (
        '<nav>menu</nav><h2>Steps</h2><p><a href="/hc/x">relative</a></p>'
        "<pre><code>npm start</code></pre><script>ads()</script>"
        '<iframe src="https://youtube.com/embed/abc"></iframe>'
    ),
}


def page(article_id: str, text: str) -> Page:
    return Page(article_id, f"slug-{article_id}", text)


def stored(article_id: str, text: str, name: str = "doc", failed: bool = False) -> StoredDoc:
    return StoredDoc(name, article_id, page(article_id, text).content_hash, failed)


def test_markdown_keeps_content_and_drops_noise():
    markdown = to_markdown(ARTICLE)
    assert "## Steps" in markdown
    assert "[relative](/hc/x)" in markdown
    assert "```\nnpm start\n```" in markdown
    assert "[Embedded video](https://youtube.com/embed/abc)" in markdown
    assert f"Article URL: {ARTICLE['html_url']}" in markdown
    assert "menu" not in markdown and "ads()" not in markdown


def test_long_article_repeats_url():
    body = "<p>" + "word " * 250 + "</p><p>tail</p>"
    assert to_markdown({**ARTICLE, "body": body}).count("Article URL:") == 2


def test_slug():
    assert slug_for(ARTICLE) == "1-add-a-video"


def test_plan_classifies_every_article():
    pages = [page("new", "a"), page("same", "b"), page("changed", "c2")]
    docs = [stored("same", "b"), stored("changed", "c1", "old"), stored("gone", "d", "dead")]
    plan = make_plan(pages, docs)
    assert [p.article_id for p in plan.added] == ["new"]
    assert [p.article_id for p in plan.skipped] == ["same"]
    assert [p.article_id for p in plan.updated] == ["changed"]
    assert plan.removed == ["gone"]
    assert plan.stale == {"changed": ["old"], "gone": ["dead"]}


def test_plan_reuploads_failed_and_drops_duplicates():
    assert make_plan([page("a", "x")], [stored("a", "x", failed=True)]).updated
    plan = make_plan([page("a", "x")], [stored("a", "x", "keep"), stored("a", "x", "dupe")])
    assert plan.skipped and plan.stale == {"a": ["dupe"]}


def test_chunk_estimate():
    assert estimate_chunks("short") == 1
    assert estimate_chunks("w " * 1000) == 3
