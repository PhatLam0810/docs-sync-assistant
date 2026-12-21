"""The only module that talks to the Gemini API."""

import io
import time

from google import genai
from google.genai import types

from app.delta import MAX_TOKENS_PER_CHUNK, OVERLAP_TOKENS, Page, StoredDoc


def make_client(api_key: str) -> genai.Client:
    retry = types.HttpRetryOptions(attempts=6, initial_delay=2, max_delay=60)
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(retry_options=retry))


def get_or_create_store(client: genai.Client, display_name: str) -> str:
    for store in client.file_search_stores.list():
        if store.display_name == display_name:
            return store.name
    return client.file_search_stores.create(config={"display_name": display_name}).name


def list_docs(client: genai.Client, store: str) -> list[StoredDoc]:
    docs = []
    for doc in client.file_search_stores.documents.list(parent=store):
        meta = {m.key: m.string_value for m in doc.custom_metadata or []}
        docs.append(
            StoredDoc(
                name=doc.name,
                article_id=meta.get("article_id", ""),
                content_hash=meta.get("content_hash", ""),
                failed="FAILED" in str(doc.state),
            )
        )
    return docs


def upload(client: genai.Client, store: str, page: Page) -> None:
    operation = client.file_search_stores.upload_to_file_search_store(
        file_search_store_name=store,
        file=io.BytesIO(page.text.encode()),
        config={
            "display_name": f"{page.slug}.md",
            "mime_type": "text/markdown",
            "custom_metadata": [
                {"key": "article_id", "string_value": page.article_id},
                {"key": "content_hash", "string_value": page.content_hash},
            ],
            "chunking_config": {
                "white_space_config": {
                    "max_tokens_per_chunk": MAX_TOKENS_PER_CHUNK,
                    "max_overlap_tokens": OVERLAP_TOKENS,
                }
            },
        },
    )
    deadline = time.monotonic() + 300
    while not operation.done:
        if time.monotonic() > deadline:
            raise TimeoutError(f"Indexing timed out for {page.slug}")
        time.sleep(3)
        operation = client.operations.get(operation)
    if operation.error:
        raise RuntimeError(f"Indexing failed for {page.slug}: {operation.error}")


def delete_doc(client: genai.Client, name: str) -> None:
    client.file_search_stores.documents.delete(name=name, config={"force": True})


def answer(client: genai.Client, model: str, store: str, system_prompt: str, question: str) -> str:
    search = types.FileSearch(file_search_store_names=[store])
    response = client.models.generate_content(
        model=model,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt, tools=[types.Tool(file_search=search)]
        ),
    )
    return response.text or ""
