# Timeline Forwarder Bot for Telegram

A Telegram bot that monitors your social media timeline (Mastodon, Twitter/X, etc.) and automatically forwards every post—including reposts, media attachments, and content warnings—to a Telegram group chat.

## Features

- ✅ **Complete Timeline Monitoring**: Forwards all posts from your timeline
- 🔁 **Repost/Boost Support**: Includes reposts with original author attribution
- 📎 **Media Attachments**: Automatically downloads and forwards images, videos, and audio
- ⚠️ **Content Warning Expansion**: Expands and displays content warnings
- 🔗 **Original Links**: Each forwarded post includes a link to the original
- 🎯 **Duplicate Prevention**: Tracks seen posts to avoid duplicates
- 🔄 **Real-time Updates**: Continuously monitors your timeline

## Supported Platforms

Currently supports:
- **Mastodon** (built-in)
- **Twitter/X** (requires additional API setup - see Extensions section)
- **Bluesky** (requires additional implementation)

The bot is designed to be easily extensible for other platforms.

## Prerequisites

1. **Python 3.9+**
2. **Telegram Bot Token** - Get one from [@BotFather](https://t.me/BotFather)
3. **Telegram Chat ID** - The group/channel where posts will be forwarded
4. **Social Media API Access**:
   - For Mastodon: Access token from your instance
   - For Twitter/X: API credentials
   - For other platforms: Respective API keys

## Installation

### 1. Clone or Download

```bash
cd pyTelegramBotAPI/timeline_forwarder_bot
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the example configuration file:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```bash
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_CHAT_ID=-1001234567890

# Mastodon Configuration
MASTODON_INSTANCE=https://mastodon.social
MASTODON_ACCESS_TOKEN=your_mastodon_access_token

# Bot Settings
POLL_INTERVAL=60  # Check for new posts every 60 seconds
```

## Getting Required Credentials

### 1. Telegram Bot Token

1. Open Telegram and search for [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow the instructions
3. Copy the bot token provided
4. Add your bot to the target group chat
5. Make sure the bot has permission to send messages

### 2. Telegram Chat ID

**Method 1: Using a bot**
1. Add [@getidsbot](https://t.me/getidsbot) to your group
2. It will show you the chat ID
3. Remove the bot after getting the ID

**Method 2: Using API**
1. Send a message in your group
2. Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
3. Look for the `chat` object and find the `id` field

### 3. Mastodon Access Token

1. Log in to your Mastodon instance
2. Go to **Settings** → **Development** → **New Application**
3. Name: "Timeline Forwarder Bot"
4. Scopes needed: `read:statuses`, `read:accounts`
5. Click **Submit**
6. Copy the **Access Token**

## Usage

### Running the Bot

Load environment variables and run:

```bash
# If using .env file, export variables first:
export $(cat .env | xargs)

# Run the bot
python timeline_bot.py
```

Or use a `.env` loader:

```bash
# Install python-dotenv
pip install python-dotenv

# Create a run script (run_bot.py):
from dotenv import load_dotenv
load_dotenv()
from timeline_bot import main
main()
```

### Bot Commands

Once running, you can interact with the bot in Telegram:

- `/start` or `/help` - Show help message
- `/status` - Check bot status and statistics
- `/test` - Test if the bot is responding

### First Run

**Default behavior** - On the first run, the bot will:
1. Fetch your existing timeline (last 40 posts)
2. Mark them as "seen" (won't forward these)
3. Start monitoring for new posts
4. Forward only new posts that appear after startup

This prevents flooding your group with old posts.

**To forward all existing posts** - Use the `--no-skip-existing` flag:
```bash
python run_bot.py --platform mastodon --no-skip-existing
```
This will forward all posts from your timeline, including existing ones. Useful if you want to backfill your Telegram group with historical posts.

## How It Works

1. **Timeline Monitoring**: The bot polls your social media timeline at regular intervals (default: 60 seconds)
2. **Post Detection**: New posts are detected and parsed
3. **Media Download**: If posts contain media, they're downloaded
4. **Formatting**: Posts are formatted with:
   - Author information
   - Repost/boost indication
   - Content warnings (expanded)
   - Post content
   - Link to original
   - Timestamp
5. **Forwarding**: Posts are sent to your Telegram group with media attachments

### First Run Behavior

By default, on the first run the bot will:
1. Fetch your existing timeline (last 40 posts)
2. Mark them as "seen" without forwarding
3. Start monitoring for new posts only

This prevents flooding your group with old posts. If you want to forward all existing posts on first run, use the `--no-skip-existing` flag (see below).

## Message Format

Forwarded messages look like this:

```
📝 John Doe

⚠️ CW: Politics

This is the content of the post...

🔗 View original post
🕐 2024-01-15T10:30:00Z
```

For reposts/boosts:

```
🔁 Jane Smith boosted John Doe

This is the original post content...

🔗 View original post
🕐 2024-01-15T10:30:00Z
```

## Advanced Configuration

### Adjusting Poll Interval

Change `POLL_INTERVAL` in your `.env` file:
- Lower values (30-60s) = more real-time, more API calls
- Higher values (120-300s) = less frequent updates, fewer API calls

### Skipping Existing Posts

Control whether to forward existing posts on first run:

**Via environment variable** (.env file):
```env
SKIP_EXISTING=true   # Skip existing posts (default, recommended)
SKIP_EXISTING=false  # Forward all posts including existing ones
```

**Via command line**:
```bash
# Skip existing posts (default)
python run_bot.py --platform mastodon

# Forward all posts including existing ones
python run_bot.py --platform mastodon --no-skip-existing
```

**Warning**: Using `--no-skip-existing` or `SKIP_EXISTING=false` may flood your group with many messages on first run!

### Rate Limiting

The bot includes built-in rate limiting:
- 2-second delay between forwarding posts
- 30-second timeout for API requests

### Extending to Other Platforms

To add support for Twitter/X, Bluesky, or other platforms:

1. Create a new monitor class similar to `MastodonTimelineMonitor`
2. Implement the `fetch_timeline()` method
3. Return a list of `Post` objects
4. Initialize your monitor in `main()`

Example structure:

```python
class TwitterTimelineMonitor:
    def __init__(self, api_key, api_secret, access_token, access_secret):
        # Initialize Twitter API client
        pass
    
    def fetch_timeline(self, limit=20):
        # Fetch tweets and convert to Post objects
        posts = []
        # ... your implementation
        return posts
```

## Troubleshooting

### Bot not forwarding posts

1. Check that all environment variables are set correctly
2. Verify your access tokens are valid
3. Ensure the bot has permission to post in the target chat
4. Check logs for error messages

### "Chat not found" error

- Make sure your `TELEGRAM_CHAT_ID` is correct
- For groups, the ID should start with `-100`
- For private channels, use the channel username (e.g., `@channelname`)

### Too many posts flooding the group

If you accidentally used `--no-skip-existing` and your group is being flooded:
1. Press `Ctrl+C` to stop the bot
2. Wait for the flood to finish (posts are queued)
3. Restart without `--no-skip-existing` flag
4. The bot will remember seen posts and only forward new ones

### Media not sending

- Check file size limits (Telegram: 50MB for photos, 2GB for files)
- Verify the media URLs are publicly accessible
- Check your internet connection

### API rate limits

- Increase `POLL_INTERVAL` to reduce API calls
- For Mastodon: Default rate limit is 300 requests per 5 minutes
- For Twitter: Varies by API tier

## Security Notes

⚠️ **Important**: Keep your tokens secure!

- Never commit `.env` files to version control
- Use environment variables in production
- Restrict API token permissions to minimum required
- Regularly rotate access tokens

## Project Structure

```
timeline_forwarder_bot/
├── timeline_bot.py      # Main bot implementation
├── requirements.txt     # Python dependencies
├── .env.example        # Configuration template
└── README.md           # This file
```

## Dependencies

- `pyTelegramBotAPI` - Telegram Bot API wrapper
- `requests` - HTTP library for API calls

## Contributing

To add support for additional platforms:

1. Create a new monitor class implementing the timeline fetching logic
2. Ensure it returns `Post` objects with the required fields
3. Test thoroughly with various post types (text, media, reposts)
4. Update documentation

## License

This project uses the pyTelegramBotAPI library. Check the main repository for license information.

## Support

For issues related to:
- **Telegram Bot API**: Check [pyTelegramBotAPI documentation](https://github.com/eternnoir/pyTelegramBotAPI)
- **Mastodon API**: See [Mastodon API documentation](https://docs.joinmastodon.org/api/)
- **This bot**: Open an issue in the repository

## Changelog

### Version 1.0.0
- Initial release
- Mastodon timeline support
- Media attachment forwarding
- Content warning expansion
- Repost/boost support

## Future Enhancements

- [ ] Twitter/X integration
- [ ] Bluesky integration
- [ ] RSS feed support
- [ ] Custom filtering options
- [ ] Database persistence for seen posts
- [ ] Web dashboard for configuration
- [ ] Multiple timeline monitoring
- [ ] Post scheduling
- [ ] Webhook support instead of polling

## Credits

Built with [pyTelegramBotAPI](https://github.com/eternnoir/pyTelegramBotAPI)