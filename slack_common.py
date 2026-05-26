"""Shared helpers for the Slack scripts."""

import json
from pathlib import Path

from slack_sdk import WebClient

TOKEN_FILE = Path(__file__).resolve().parent / "token.dat"
CHANNEL_CACHE_FILE = Path(__file__).resolve().parent / ".channel_cache.json"


def load_token() -> str:
    """Read the Slack bot token from token.dat next to this script."""
    if not TOKEN_FILE.exists():
        raise ValueError(f"Token file not found: {TOKEN_FILE}")
    token = TOKEN_FILE.read_text().strip()
    if not token:
        raise ValueError(f"Token file is empty: {TOKEN_FILE}")
    return token


def _load_channel_cache() -> dict:
    if CHANNEL_CACHE_FILE.exists():
        try:
            return json.loads(CHANNEL_CACHE_FILE.read_text())
        except json.JSONDecodeError:
            return {}
    return {}


def _save_channel_cache(cache: dict) -> None:
    CHANNEL_CACHE_FILE.write_text(json.dumps(cache, indent=2))


def resolve_channel_id(client: WebClient, channel: str) -> str:
    """Resolve a channel name like '#data' or 'data' to a channel ID.

    IDs (starting with C/G/D) are returned as-is. Results are cached to
    .channel_cache.json next to this module.
    """
    if channel.startswith(("C", "G", "D")):
        return channel

    name = channel.lstrip("#")
    cache = _load_channel_cache()
    if name in cache:
        return cache[name]

    cursor = None
    while True:
        resp = client.conversations_list(
            limit=1000,
            cursor=cursor,
            types="public_channel,private_channel",
        )
        for ch in resp["channels"]:
            cache[ch["name"]] = ch["id"]
            if ch["name"] == name:
                _save_channel_cache(cache)
                return ch["id"]
        cursor = resp.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break
    _save_channel_cache(cache)
    raise ValueError(f"Channel '{channel}' not found (is the bot invited?).")
