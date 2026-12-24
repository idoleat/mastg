# Mastodon Timeline Forwarder

Polls your Mastodon home timeline and forwards new posts to a Telegram chat, including boosts, media attachments, content warnings, and links to the original posts. Content warnings are shown alongside the post text, not used to hide it.

## Setup

[Install uv](https://docs.astral.sh/uv/getting-started/installation/), then run from the repository root:

```sh
uv sync --locked
```

This installs the locked dependencies in `.venv` using Python 3.9 or later. No manual activation is needed.

1. Create a Telegram bot with [@BotFather](https://t.me/BotFather). Add it to the destination chat, give it permission to post, and note the chat ID.
2. In your Mastodon account, go to **Settings → Development → New application**. Create an access token with `read:statuses` for timeline access and `read:accounts` for the configuration check.
3. Create a `.env` file in the repository root with your values:

   ```env
   TELEGRAM_BOT_TOKEN=your_telegram_bot_token
   TELEGRAM_CHAT_ID=-1001234567890
   MASTODON_INSTANCE=https://mastodon.social
   MASTODON_ACCESS_TOKEN=your_mastodon_access_token
   POLL_INTERVAL=60
   ```

Use the URL of your own Mastodon instance. `POLL_INTERVAL` is optional and defaults to 60 seconds. Keep `.env` out of version control. The bot does not filter posts by Mastodon visibility, so use a destination chat whose members are allowed to see the forwarded posts.

## Run

```sh
uv run test_config.py
uv run run_bot.py
```

The configuration check contacts both services and sends a test message to the destination chat. Stop the bot with `Ctrl+C`.

By default, the bot skips recent posts already on the timeline at startup. To also forward up to 20 posts from the initial poll, run `uv run run_bot.py --no-skip-existing`. The bot checks the latest 20 posts per poll and retries failed sends while the post is still in that window. Seen-post history is not saved across restarts. Run `uv run run_bot.py --help` for all options.

## Troubleshooting

- **No posts appear:** Wait at least one poll interval, check for new posts on your Mastodon home timeline, and review the terminal logs.
- **Telegram cannot access the chat:** Check the chat ID and confirm that the bot has permission to post there.
- **Mastodon access fails:** Verify that the instance URL and access token belong to the same server and that the token has the required scopes.
