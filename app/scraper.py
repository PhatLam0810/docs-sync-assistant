"""The only module that talks to the Zendesk Help Center API."""

import requests

ARTICLES_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json?per_page=100"


def fetch_articles(limit: int = 0) -> list[dict]:
    articles: list[dict] = []
    url = ARTICLES_URL
    with requests.Session() as session:
        while url:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            page = response.json()
            articles += [a for a in page["articles"] if not a["draft"] and a["body"]]
            if limit and len(articles) >= limit:
                return articles[:limit]
            url = page["next_page"]
    return articles
