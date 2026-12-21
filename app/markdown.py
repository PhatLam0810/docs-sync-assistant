"""Zendesk article HTML to clean Markdown."""

import re

from bs4 import BeautifulSoup
from markdownify import markdownify

# A chunk holds about 400 tokens, so repeating the URL this often keeps it citable.
URL_EVERY_WORDS = 200


def slug_for(article: dict) -> str:
    tail = article["html_url"].rstrip("/").rsplit("/", 1)[-1].lower()
    return re.sub(r"[^a-z0-9]+", "-", tail).strip("-")


def to_markdown(article: dict) -> str:
    soup = BeautifulSoup(article["body"], "html.parser")
    for tag in soup(["script", "style", "nav"]):
        tag.decompose()
    for frame in soup("iframe"):  # keep embedded videos as plain links
        source = frame.get("src")
        if source:
            link = soup.new_tag("a", href=source)
            link.string = "Embedded video"
            frame.replace_with(link)
        else:
            frame.decompose()
    for image in soup("img"):  # inline base64 images are pure noise for retrieval
        if image.get("src", "").startswith("data:"):
            image.decompose()

    body = markdownify(str(soup), heading_style="ATX").replace("\xa0", " ")
    body = re.sub(r"\n\s*\n\s*(\n\s*)+", "\n\n", body).strip()

    url_line = f"Article URL: {article['html_url']}"
    blocks, words = [], 0
    for block in body.split("\n\n"):
        inside_code = "\n\n".join(blocks).count("```") % 2 == 1
        if words >= URL_EVERY_WORDS and not inside_code:
            blocks.append(url_line)
            words = 0
        blocks.append(block)
        words += len(block.split())

    return f"# {article['title']}\n\n{url_line}\n\n" + "\n\n".join(blocks) + "\n"
