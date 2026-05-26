"""
Send a message (and/or images) to Slack using the Slack Web API.

Setup:
1. Create a Slack app at https://api.slack.com/apps
2. Add OAuth scopes under "OAuth & Permissions":
     - chat:write    (send messages)
     - files:write   (upload images / files)
     - channels:read (resolve channel name -> ID, needed for uploads)
3. Install the app to your workspace and copy the Bot Token (xoxb-...)
4. Invite the bot to the channel: /invite @your-bot-name

Install dependency:
    pip install slack-sdk
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from slack_common import load_token, resolve_channel_id


def send_message(
    channel: str,
    text: str = "",
    image_paths: Optional[list] = None,
    token: Optional[str] = None,
) -> dict:
    """
    Send a message and/or image(s) to a Slack channel.

    Args:
        channel:     Channel ID or name (e.g. "C1234567890" or "#general")
        text:        Message text. When images are attached, becomes the
                     initial_comment on the upload.
        image_paths: Optional list of local file paths to upload.
        token:       Bot token. Falls back to token.dat next to this script.

    Returns:
        The Slack API response dict.

    Raises:
        SlackApiError: If the API call fails.
        ValueError:    If neither text nor images are provided, or if a path
                       doesn't exist.
    """
    if not text and not image_paths:
        raise ValueError("Provide a message, an image, or both.")

    resolved_token = token or load_token()
    client = WebClient(token=resolved_token)

    if image_paths:
        files = []
        for p in image_paths:
            path = Path(p)
            if not path.exists():
                raise ValueError(f"File not found: {path}")
            files.append({"file": str(path), "title": path.name})

        # files_upload_v2 needs a channel ID, not a name.
        channel_id = resolve_channel_id(client, channel)
        return client.files_upload_v2(
            channel=channel_id,
            initial_comment=text or None,
            file_uploads=files,
        )

    return client.chat_postMessage(channel=channel, text=text)


# ── Example usage ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send a message and/or images to a Slack channel.")
    parser.add_argument(
        "message", nargs="*",
        help="Message text (joined with spaces). Optional when --image is given.",
    )
    parser.add_argument(
        "-c", "--channel", default="#data",
        help="Channel name or ID (default: #data).",
    )
    parser.add_argument(
        "-i", "--image", action="append", default=[], metavar="PATH",
        help="Path to an image/file to upload. Repeat the flag for multiple files.",
    )
    args = parser.parse_args()

    text = " ".join(args.message)

    try:
        response = send_message(channel=args.channel, text=text, image_paths=args.image or None)
        if args.image:
            print(f"Uploaded {len(args.image)} file(s) to {args.channel}")
        else:
            print(f"Message sent! Timestamp: {response['ts']}")
    except SlackApiError as e:
        print(f"Slack API error: {e.response['error']}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)
