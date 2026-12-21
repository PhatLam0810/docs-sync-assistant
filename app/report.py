"""Publishes the run summary to a public gist so the job log has a public link."""

import json

import requests


def publish(token: str, gist_id: str, summary: dict) -> None:
    url = f"https://api.github.com/gists/{gist_id}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    current = requests.get(url, headers=headers, timeout=30)
    current.raise_for_status()
    history = current.json()["files"].get("runs.log", {}).get("content", "")
    files = {
        "last_run.json": {"content": json.dumps(summary, indent=2)},
        "runs.log": {"content": history + json.dumps(summary) + "\n"},
    }
    requests.patch(url, headers=headers, json={"files": files}, timeout=30).raise_for_status()
