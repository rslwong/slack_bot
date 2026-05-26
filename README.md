# slack_bot

Two small command-line scripts for posting to and reading from Slack channels
via the Slack Web API (`slack-sdk`).

- `send_slack_message.py` — post a text message and/or upload images to a channel.
- `receive_slack_message.py` — fetch and pretty-print recent messages from a channel.
- `slack_common.py` — shared helpers (token loading, channel name → ID resolver).

## Setup

### 1. Create a Slack app

1. Go to <https://api.slack.com/apps> and create a new app (from scratch).
2. Under **OAuth & Permissions**, add these **Bot Token Scopes**:

   | Scope              | Used by    | Purpose                                     |
   | ------------------ | ---------- | ------------------------------------------- |
   | `chat:write`       | send       | Post messages                               |
   | `files:write`      | send       | Upload images / files                       |
   | `channels:read`    | both       | Resolve `#channel-name` to a channel ID     |
   | `channels:history` | receive    | Read messages from public channels          |
   | `groups:history`   | receive    | Read messages from private channels (opt.)  |
   | `im:history`       | receive    | Read DMs (optional)                         |
   | `mpim:history`     | receive    | Read group DMs (optional)                   |
   | `users:read`       | receive    | Resolve user IDs to display names           |

3. Install the app to your workspace and copy the **Bot User OAuth Token**
   (starts with `xoxb-`).
4. Invite the bot to each channel you want to use:

   ```
   /invite @your-bot-name
   ```

### 2. Save the token

Put the token in `token.dat` next to the scripts (one line, no quotes):

```bash
echo 'xoxb-your-token-here' > token.dat
chmod 600 token.dat
```

`token.dat` is gitignored.

### 3. Install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install slack-sdk
```

## Usage

### Send a message

```bash
# text only (defaults to #data)
python send_slack_message.py "hello world"

# to a specific channel
python send_slack_message.py -c "#general" "deploy finished"

# upload one or more images, with an optional caption
python send_slack_message.py -i chart.png "weekly numbers"
python send_slack_message.py -c "#design" -i a.png -i b.png "two options"
```

### Read a channel

```bash
# last 10 messages from #data
python receive_slack_message.py

# last 50 messages from #general
python receive_slack_message.py -c "#general" -n 50
```

Output is chronological (oldest first), with timestamps and resolved user / bot
names:

```
Fetched 3 message(s) from #data
[2026-05-25 09:14:02] alice: morning standup notes...
[2026-05-25 09:15:11] github-bot: PR #421 merged
[2026-05-25 09:20:48] bob: thanks!
```

## Files

```
slack_bot/
├── send_slack_message.py     # CLI: post message / upload images
├── receive_slack_message.py  # CLI: fetch recent messages
├── slack_common.py           # token loader + channel ID resolver
├── token.dat                 # Slack bot token (gitignored, chmod 600)
├── .channel_cache.json       # auto-generated channel name→ID cache
└── venv/                     # virtualenv (gitignored)
```

## Notes

- The first lookup of a `#channel-name` calls `conversations.list` and caches
  the result to `.channel_cache.json`. Delete that file if a channel is renamed.
- `files_upload_v2` requires the channel as an ID internally; the script
  resolves it for you, but the bot must already be a member of the channel.
- If you see `not_in_channel` or `missing_scope` errors, double-check the
  scopes table above and that the bot has been invited.
