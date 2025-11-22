# Quick Start Guide

Get your Timeline Forwarder Bot up and running in 5 minutes!

## 📋 Prerequisites

- Python 3.9 or higher
- A Telegram account
- A Mastodon or Twitter/X account

## 🚀 Quick Setup

### Step 1: Install Dependencies

```bash
cd pyTelegramBotAPI/timeline_forwarder_bot
pip install -r requirements.txt
```

### Step 2: Create Your Telegram Bot

1. Open Telegram and search for [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow the prompts
3. Copy the bot token (looks like `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
4. Add your bot to the target group chat
5. Give it permission to send messages

### Step 3: Get Your Chat ID

**Option A: Use a bot**
1. Add [@getidsbot](https://t.me/getidsbot) to your group
2. Copy the chat ID (it will look like `-1001234567890`)
3. Remove @getidsbot from the group

**Option B: Manual method**
1. Send a message in your group
2. Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
3. Find `"chat":{"id":-1001234567890}` and copy the ID

### Step 4: Set Up Your Social Media Access

#### For Mastodon:

1. Log in to your Mastodon instance
2. Go to **Settings** → **Development** → **New Application**
3. Set these permissions:
   - `read:statuses` ✅
   - `read:accounts` ✅
4. Click **Submit**
5. Copy your **Access Token**

#### For Twitter/X:

1. Go to [Twitter Developer Portal](https://developer.twitter.com)
2. Create a new project and app
3. Generate API keys and access tokens
4. Copy all credentials (API Key, API Secret, Access Token, Access Token Secret)

### Step 5: Configure the Bot

Create a `.env` file:

```bash
cp .env.example .env
nano .env  # or use your favorite editor
```

**For Mastodon:**
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=-1001234567890
MASTODON_INSTANCE=https://mastodon.social
MASTODON_ACCESS_TOKEN=your_mastodon_token_here
POLL_INTERVAL=60
```

**For Twitter/X:**
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=-1001234567890
TWITTER_API_KEY=your_api_key
TWITTER_API_SECRET=your_api_secret
TWITTER_ACCESS_TOKEN=your_access_token
TWITTER_ACCESS_TOKEN_SECRET=your_access_token_secret
POLL_INTERVAL=60
```

### Step 6: Run the Bot

**For Mastodon:**
```bash
python run_bot.py --platform mastodon
```

**For Twitter/X:**
```bash
python run_bot.py --platform twitter
```

That's it! 🎉 Your bot is now running and will forward new posts to your Telegram group.

## 📱 Test It

1. Open Telegram and go to your group
2. Send `/status` to check bot status
3. Send `/help` to see available commands
4. Post something on your social media timeline
5. Wait up to 60 seconds (or your configured interval)
6. See it appear in your Telegram group! ✨

**Note**: By default, the bot skips existing posts on first run. If you want to forward all existing posts (backfill), use:
```bash
python run_bot.py --platform mastodon --no-skip-existing
```

## 🛑 Stopping the Bot

Press `Ctrl+C` in the terminal where the bot is running.

## 💡 Tips

- **First Run**: The bot marks existing posts as "seen" to avoid flooding your group
  - To forward ALL posts including old ones: add `--no-skip-existing` flag
  - Or set `SKIP_EXISTING=false` in `.env` file
- **Rate Limiting**: Built-in 2-second delay between forwarded posts
- **Polling**: Default check interval is 60 seconds (adjustable via `POLL_INTERVAL`)
- **Logs**: Check the terminal output for errors and status messages

## 🔧 Common Issues

### "Chat not found" error
- Double-check your `TELEGRAM_CHAT_ID`
- Make sure the bot is a member of the group
- Group IDs should start with `-100`

### "Unauthorized" error
- Verify your bot token is correct
- Check your social media access token is valid
- Ensure you haven't revoked permissions

### No posts appearing
- Wait at least one poll interval (default 60s)
- Check if you have new posts in your timeline
- Look at the terminal logs for errors
- Verify your timeline isn't empty

### Media not showing
- Check your internet connection
- Verify media URLs are publicly accessible
- Some media formats may not be supported
- Large files (>50MB photos, >2GB videos) may fail

## 📖 Next Steps

- Read the full [README.md](README.md) for advanced configuration
- Set up the bot as a system service for 24/7 operation
- Customize message formatting in `timeline_bot.py`
- Add support for additional social media platforms

## 🆘 Getting Help

If you're stuck:
1. Check the logs in your terminal for error messages
2. Review the [README.md](README.md) for detailed documentation
3. Make sure all environment variables are set correctly
4. Verify your API credentials are valid and have the right permissions

## 🎯 Example Commands

```bash
# Run with custom poll interval
python run_bot.py --platform mastodon --interval 120

# Use custom .env file
python run_bot.py --platform twitter --env-file production.env

# Enable verbose logging
python run_bot.py --platform mastodon --verbose

# Twitter with API v2 (requires elevated access)
python run_bot.py --platform twitter --twitter-api v2

# Forward all posts including existing ones (no skip)
python run_bot.py --platform mastodon --no-skip-existing
```

## 🚦 System Service (Optional)

To run the bot 24/7, create a systemd service:

```bash
sudo nano /etc/systemd/system/timeline-bot.service
```

```ini
[Unit]
Description=Timeline Forwarder Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/pyTelegramBotAPI/timeline_forwarder_bot
EnvironmentFile=/path/to/pyTelegramBotAPI/timeline_forwarder_bot/.env
ExecStart=/usr/bin/python3 run_bot.py --platform mastodon
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable timeline-bot
sudo systemctl start timeline-bot
sudo systemctl status timeline-bot
```

View logs:
```bash
sudo journalctl -u timeline-bot -f
```

---

Happy forwarding! 🚀