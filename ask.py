"""Ask the assistant one question: python ask.py "How do I add a YouTube video?" """

import sys

from app import store
from app.config import load_config

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    question = " ".join(sys.argv[1:]) or "How do I add a YouTube video?"
    config = load_config()
    client = store.make_client(config.api_key)
    store_id = store.get_or_create_store(client, config.store_name)
    print(f"Q: {question}\n")
    print(store.answer(client, config.model, store_id, SYSTEM_PROMPT, question))


if __name__ == "__main__":
    main()
