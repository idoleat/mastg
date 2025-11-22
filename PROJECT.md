# Timeline Forwarder Bot - Project Overview

## 📝 Description

A comprehensive Telegram bot that monitors your social media timeline (Mastodon, Twitter/X, etc.) and automatically forwards every post—including reposts, media attachments, and content warnings—to a Telegram group chat.

## 🎯 Features

- **Complete Timeline Monitoring**: Forwards all posts from your timeline
- **Repost/Boost Support**: Includes reposts with original author attribution
- **Media Attachments**: Automatically downloads and forwards images, videos, and audio
- **Content Warning Expansion**: Expands and displays content warnings
- **Original Links**: Each forwarded post includes a link to the original
- **Duplicate Prevention**: Tracks seen posts to avoid duplicates
- **Real-time Updates**: Continuously monitors your timeline
- **Multi-platform Support**: Works with Mastodon and Twitter/X

## 📁 Project Structure

```
timeline_forwarder_bot/
├── timeline_bot.py          # Main bot implementation with Mastodon support
├── twitter_monitor.py       # Twitter/X timeline monitor extension
├── run_bot.py              # Unified launcher script for all platforms
├── test_config.py          # Configuration testing and validation script
├── requirements.txt        # Python dependencies
├── .env.example           # Configuration template
├── README.md              # Comprehensive documentation
├── QUICKSTART.md          # Quick start guide for beginners
└── PROJECT.md             # This file - project overview
```

## 📄 File Descriptions

### Core Files

#### `timeline_bot.py`
The main bot implementation containing:
- `Post` class: Generic data structure for social media posts
- `MastodonTimelineMonitor`: Monitors Mastodon home timeline
- `TimelineForwarderBot`: Main bot that forwards posts to Telegram
- HTML parsing, media handling, and message formatting

**Key Classes:**
- `Post`: Universal post representation
- `MastodonTimelineMonitor`: Fetches and parses Mastodon timeline
- `TimelineForwarderBot`: Telegram bot with forwarding logic

**Key Features:**
- Handles text, images, videos, and audio
- Expands content warnings
- Identifies and labels reposts/boosts
- Rate limiting and error handling

#### `twitter_monitor.py`
Twitter/X integration module containing:
- `TwitterTimelineMonitor`: Uses Twitter API v2 (requires elevated access)
- `TwitterTimelineMonitorV1`: Uses Twitter API v1.1 (more compatible)
- Tweet parsing with media extraction
- Retweet detection and handling

**Key Classes:**
- `TwitterTimelineMonitor`: Modern API v2 implementation
- `TwitterTimelineMonitorV1`: Fallback API v1.1 implementation
- `create_twitter_monitor()`: Factory function for easy initialization

#### `run_bot.py`
Unified launcher script with:
- Multi-platform support (choose Mastodon or Twitter at runtime)
- Command-line argument parsing
- Environment variable loading
- Threading for background timeline monitoring
- Comprehensive help and examples

**Usage:**
```bash
python run_bot.py --platform mastodon
python run_bot.py --platform twitter --twitter-api v1
python run_bot.py --platform mastodon --interval 120 --verbose
```

#### `test_config.py`
Configuration validation tool that checks:
- Environment variables are set correctly
- API credentials are valid
- Bot can connect to Telegram
- Bot can access the target chat
- Social media APIs are accessible
- All dependencies are installed

**Features:**
- Color-coded terminal output
- Detailed error messages
- Helpful troubleshooting tips
- Sends test message to verify chat access

### Documentation Files

#### `README.md`
Comprehensive documentation covering:
- Feature overview
- Installation instructions
- Configuration guide
- Getting API credentials
- Usage examples
- Troubleshooting
- Security best practices
- Advanced configuration
- Platform extension guide

#### `QUICKSTART.md`
Beginner-friendly guide with:
- Step-by-step setup (5 minutes)
- Prerequisites checklist
- Quick configuration
- Testing instructions
- Common issues and solutions
- System service setup (optional)

#### `PROJECT.md` (this file)
Project overview with:
- File structure
- Component descriptions
- Architecture overview
- Development guidelines

### Configuration Files

#### `.env.example`
Template configuration file with:
- Telegram bot settings
- Mastodon API credentials
- Twitter/X API credentials
- Bot behavior settings
- Detailed comments and explanations

#### `requirements.txt`
Python dependencies:
- `pyTelegramBotAPI`: Telegram Bot API wrapper
- `requests`: HTTP library for API calls
- `python-dotenv`: Load environment variables from .env files
- `tweepy`: Twitter API library (optional)
- `beautifulsoup4`, `lxml`: HTML parsing (optional)

## 🏗️ Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────┐
│                     run_bot.py                          │
│              (Command-line Interface)                    │
└─────────────┬───────────────────────────────────────────┘
              │
              ├─────────────┐
              │             │
              ▼             ▼
┌─────────────────┐  ┌──────────────────┐
│ Timeline        │  │ Timeline         │
│ Monitor         │  │ Monitor          │
│ (Mastodon)      │  │ (Twitter)        │
└────────┬────────┘  └────────┬─────────┘
         │                    │
         └──────────┬─────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │ TimelineForwarderBot │
         │  (Main Bot Logic)    │
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │   Telegram Group     │
         │   (Target Chat)      │
         └──────────────────────┘
```

### Data Flow

1. **Timeline Monitor** (Mastodon/Twitter) fetches posts from social media API
2. **Post Parser** converts platform-specific data to generic `Post` objects
3. **Duplicate Filter** checks if post was already seen
4. **Media Downloader** fetches media attachments if present
5. **Message Formatter** creates Telegram-formatted message
6. **Telegram Bot** sends message to target group chat
7. **Rate Limiter** ensures compliance with API limits

### Threading Model

```
Main Thread:
  └─> Telegram Command Handler (infinity_polling)
      - Responds to /start, /help, /status commands

Background Thread:
  └─> Timeline Monitor Loop
      - Fetches new posts every POLL_INTERVAL seconds
      - Forwards posts to Telegram
      - Handles rate limiting and errors
```

## 🔧 Key Technologies

- **Python 3.9+**: Core programming language
- **pyTelegramBotAPI**: Telegram Bot API wrapper
- **Mastodon API**: REST API for Mastodon
- **Twitter API**: v1.1 and v2 via tweepy
- **Threading**: Background timeline monitoring
- **Environment Variables**: Secure configuration
- **Requests**: HTTP client for API calls

## 🚀 Development Workflow

### Adding a New Platform

1. Create a new monitor class (e.g., `BlueskyTimelineMonitor`)
2. Implement `fetch_timeline(limit)` method
3. Parse platform posts into `Post` objects
4. Add platform option to `run_bot.py`
5. Update documentation

Example:

```python
class BlueskyTimelineMonitor:
    def __init__(self, handle, password):
        # Initialize Bluesky client
        pass
    
    def fetch_timeline(self, limit=20):
        # Fetch posts and convert to Post objects
        posts = []
        # ... implementation
        return posts
```

### Testing

1. Set up test accounts on your platform
2. Configure `.env` with test credentials
3. Run `python test_config.py` to validate setup
4. Run the bot with `--verbose` flag
5. Monitor logs for errors
6. Verify posts appear in Telegram group

### Customizing Message Format

Edit `TimelineForwarderBot.format_post_message()` in `timeline_bot.py`:

```python
def format_post_message(self, post: Post) -> str:
    # Customize this method to change message format
    lines = []
    # Add your custom formatting
    return "\n".join(lines)
```

## 🔐 Security Considerations

- **Never commit `.env` files** to version control
- Store tokens in environment variables, not in code
- Use read-only API scopes when possible
- Regularly rotate API tokens
- Use private groups for sensitive content
- Enable two-factor authentication on all accounts
- Monitor bot logs for suspicious activity

## 📊 Performance

- **Polling Interval**: 60 seconds (configurable)
- **Memory Usage**: ~50-100 MB
- **API Calls**: 
  - Mastodon: ~1 call per poll interval
  - Twitter: ~1-2 calls per poll interval
  - Telegram: 1-3 calls per forwarded post
- **Rate Limits**:
  - Mastodon: 300 requests per 5 minutes
  - Twitter v1.1: 15 requests per 15 minutes
  - Telegram: 30 messages per second

## 🐛 Common Issues

### Bot doesn't start
- Check environment variables are set
- Verify all dependencies are installed
- Run `test_config.py` to diagnose

### Posts not forwarding
- Check poll interval hasn't elapsed yet
- Verify timeline has new posts
- Look for errors in terminal logs
- Ensure API credentials are valid

### Media not sending
- Check file size limits (50MB photos, 2GB videos)
- Verify media URLs are publicly accessible
- Check network connectivity

## 🤝 Contributing

To contribute:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📜 License

This project uses the pyTelegramBotAPI library. Check the main repository for license information.

## 🔗 Useful Links

- [Telegram Bot API Documentation](https://core.telegram.org/bots/api)
- [pyTelegramBotAPI GitHub](https://github.com/eternnoir/pyTelegramBotAPI)
- [Mastodon API Documentation](https://docs.joinmastodon.org/api/)
- [Twitter API Documentation](https://developer.twitter.com/en/docs)
- [Tweepy Documentation](https://docs.tweepy.org/)

## 📈 Future Enhancements

- [ ] Database persistence for seen posts (SQLite/PostgreSQL)
- [ ] Web dashboard for configuration and monitoring
- [ ] Support for multiple timelines simultaneously
- [ ] Post filtering (keywords, hashtags, users)
- [ ] Scheduled posting and rate limiting
- [ ] Webhook support instead of polling
- [ ] RSS feed support
- [ ] Bluesky integration
- [ ] Discord webhook support
- [ ] Docker containerization
- [ ] Kubernetes deployment manifests

## 📞 Support

For issues and questions:
1. Check the documentation (README.md, QUICKSTART.md)
2. Run `test_config.py` to diagnose configuration issues
3. Review terminal logs for error messages
4. Check the troubleshooting section in README.md

---

**Version**: 1.0.0  
**Last Updated**: 2024  
**Maintainer**: Timeline Forwarder Bot Contributors