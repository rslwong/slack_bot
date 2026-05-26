"""
Read messages from a Slack channel using the Slack Web API.

Setup:
1. Create a Slack app at https://api.slack.com/apps
2. Add these OAuth scopes under "OAuth & Permissions":
     - channels:history   (read public channel messages)
     - groups:history     (read private channel messages, optional)
     - im:history         (read DMs, optional)
     - mpim:history       (read group DMs, optional)
     - channels:read      (resolve channel name -> ID)
     - users:read         (resolve user ID -> username)
3. Install the app to your workspace and copy the Bot Token (xoxb-...)
4. Invite the bot to the channel: /invite @your-bot-name

Install dependency:
    pip install slack-sdk
"""

import argparse
import sys
from datetime import datetime
from typing import Optional

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from slack_common import load_token, resolve_channel_id


def receive_messages(
    channel: str,
    limit: int = 20,
    oldest: Optional[float] = None,
    latest: Optional[float] = None,
    token: Optional[str] = None,
) -> list:
    """
    Fetch recent messages from a Slack channel.

    Args:
        channel: Channel ID or name (e.g. "C1234567890" or "#general")
        limit:   Max number of messages to return (default 20, Slack max 1000)
        oldest:  Unix timestamp; only return messages after this time
        latest:  Unix timestamp; only return messages before this time
        token:   Bot token. Falls back to token.dat next to this script.

    Returns:
        List of message dicts (newest first, as Slack returns them).

    Raises:
        SlackApiError: If the API call fails.
        ValueError:    If no token is provided or channel can't be resolved.
    """
    resolved_token = token or load_token()
    client = WebClient(token=resolved_token)
    channel_id = resolve_channel_id(client, channel)

    kwargs = {"channel": channel_id, "limit": limit}
    if oldest is not None:
        kwargs["oldest"] = str(oldest)
    if latest is not None:
        kwargs["latest"] = str(latest)

    response = client.conversations_history(**kwargs)
    return response.get("messages", [])


def resolve_username(client: WebClient, user_id: str, cache: dict) -> str:
    """Look up a user's display name (or real name, or login) from a user ID."""
    if user_id in cache:
        return cache[user_id]
    try:
        resp = client.users_info(user=user_id)
        profile = resp["user"].get("profile", {})
        name = (
            profile.get("display_name")
            or profile.get("real_name")
            or resp["user"].get("name")
            or user_id
        )
    except SlackApiError:
        name = user_id
    cache[user_id] = name
    return name


def resolve_botname(client: WebClient, bot_id: str, cache: dict) -> str:
    """Look up a bot's display name from a bot ID."""
    if bot_id in cache:
        return cache[bot_id]
    try:
        resp = client.bots_info(bot=bot_id)
        name = resp.get("bot", {}).get("name") or bot_id
    except SlackApiError:
        name = bot_id
    cache[bot_id] = name
    return name


def format_message(
    msg: dict,
    client: Optional[WebClient] = None,
    user_cache: Optional[dict] = None,
    bot_cache: Optional[dict] = None,
) -> str:
    """Format a single Slack message dict as a readable line."""
    ts = msg.get("ts", "0")
    try:
        when = datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        when = ts

    user_id = msg.get("user")
    bot_id = msg.get("bot_id")
    if user_id and client is not None:
        who = resolve_username(client, user_id, user_cache if user_cache is not None else {})
    elif bot_id and client is not None:
        who = resolve_botname(client, bot_id, bot_cache if bot_cache is not None else {})
    else:
        who = user_id or bot_id or "unknown"

    text = msg.get("text", "")
    return f"[{when}] {who}: {text}"


# ── Example usage ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Read recent messages from a Slack channel.")
    parser.add_argument(
        "-c", "--channel", default="#data",
        help="Channel name or ID (default: #data).",
    )
    parser.add_argument(
        "-n", "--limit", type=int, default=10,
        help="Max messages to fetch (default: 10, Slack max: 1000).",
    )
    args = parser.parse_args()

    try:
        client = WebClient(token=load_token())
        messages = receive_messages(channel=args.channel, limit=args.limit, token=client.token)
        print(f"Fetched {len(messages)} message(s) from {args.channel}")
        user_cache: dict = {}
        bot_cache: dict = {}
        for m in reversed(messages):  # chronological order
            print(format_message(m, client=client, user_cache=user_cache, bot_cache=bot_cache))
    except SlackApiError as e:
        err = e.response.get("error")
        needed = e.response.get("needed")
        provided = e.response.get("provided")
        print(f"Slack API error: {err}", file=sys.stderr)
        if needed:
            print(f"  needed scope:    {needed}", file=sys.stderr)
        if provided:
            print(f"  provided scopes: {provided}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)
