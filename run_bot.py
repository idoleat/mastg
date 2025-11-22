#!/usr/bin/env python3
"""
Unified Timeline Forwarder Bot Launcher

This script provides a unified way to run the timeline forwarder bot
with support for multiple social media platforms.

Usage:
    python run_bot.py --platform mastodon
    python run_bot.py --platform twitter
    python run_bot.py --platform mastodon --env-file .env
"""

import os
import sys
import argparse
import logging
import threading
from typing import Optional

# Try to load python-dotenv if available
try:
    from dotenv import load_dotenv

    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False

# Import the main bot components
from timeline_bot import TimelineForwarderBot, MastodonTimelineMonitor

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def load_environment(env_file: Optional[str] = None):
    """Load environment variables from file if specified"""
    if env_file:
        if not DOTENV_AVAILABLE:
            logger.error(
                "python-dotenv is required to load .env files. "
                "Install it with: pip install python-dotenv"
            )
            sys.exit(1)

        if not os.path.exists(env_file):
            logger.error(f"Environment file not found: {env_file}")
            sys.exit(1)

        load_dotenv(env_file)
        logger.info(f"Loaded environment from {env_file}")
    elif DOTENV_AVAILABLE and os.path.exists(".env"):
        load_dotenv()
        logger.info("Loaded environment from .env")


def validate_telegram_config() -> tuple:
    """Validate and return Telegram configuration"""
    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
    target_chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not telegram_token:
        logger.error("TELEGRAM_BOT_TOKEN environment variable is required")
        sys.exit(1)

    if not target_chat_id:
        logger.error("TELEGRAM_CHAT_ID environment variable is required")
        sys.exit(1)

    return telegram_token, target_chat_id


def create_mastodon_monitor():
    """Create and return a Mastodon timeline monitor"""
    instance = os.getenv("MASTODON_INSTANCE", "https://mastodon.social")
    access_token = os.getenv("MASTODON_ACCESS_TOKEN")

    if not access_token:
        logger.error("MASTODON_ACCESS_TOKEN environment variable is required")
        sys.exit(1)

    logger.info(f"Connecting to Mastodon instance: {instance}")
    return MastodonTimelineMonitor(instance, access_token)


def create_twitter_monitor(use_v1: bool = True):
    """Create and return a Twitter timeline monitor"""
    try:
        from twitter_monitor import create_twitter_monitor as twitter_factory
    except ImportError:
        logger.error(
            "Twitter support requires additional dependencies. "
            "Install them with: pip install tweepy"
        )
        sys.exit(1)

    try:
        logger.info("Connecting to Twitter/X...")
        return twitter_factory(use_v1=use_v1)
    except ValueError as e:
        logger.error(f"Twitter configuration error: {e}")
        logger.error(
            "Make sure you have set: TWITTER_API_KEY, TWITTER_API_SECRET, "
            "TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET"
        )
        sys.exit(1)


def run_bot(
    platform: str,
    poll_interval: int = 60,
    twitter_api_version: str = "v1",
    skip_existing: bool = True,
):
    """Main function to run the bot"""

    # Validate Telegram configuration
    telegram_token, target_chat_id = validate_telegram_config()

    # Create the appropriate timeline monitor
    if platform == "mastodon":
        timeline_monitor = create_mastodon_monitor()
    elif platform == "twitter":
        use_v1 = twitter_api_version == "v1"
        timeline_monitor = create_twitter_monitor(use_v1=use_v1)
    else:
        logger.error(f"Unsupported platform: {platform}")
        logger.error("Supported platforms: mastodon, twitter")
        sys.exit(1)

    # Initialize the Telegram bot
    logger.info("Initializing Telegram bot...")
    bot = TimelineForwarderBot(telegram_token, target_chat_id, timeline_monitor)

    # Start monitoring in a background thread
    logger.info(f"Starting timeline monitoring (checking every {poll_interval}s)...")
    monitoring_thread = threading.Thread(
        target=bot.start_monitoring, args=(poll_interval, skip_existing), daemon=True
    )
    monitoring_thread.start()

    # Run the bot's command handler in the main thread
    logger.info("Bot is ready! Send /help to your bot for available commands.")
    logger.info(f"Forwarding {platform} posts to chat ID: {target_chat_id}")
    logger.info("Press Ctrl+C to stop the bot.")

    try:
        bot.run()
    except KeyboardInterrupt:
        logger.info("Shutting down bot...")
        bot.running = False
        sys.exit(0)


def main():
    """Parse arguments and run the bot"""
    parser = argparse.ArgumentParser(
        description="Timeline Forwarder Bot - Forward social media posts to Telegram",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with Mastodon
  python run_bot.py --platform mastodon

  # Run with Twitter using API v1.1
  python run_bot.py --platform twitter

  # Run with Twitter using API v2 (requires elevated access)
  python run_bot.py --platform twitter --twitter-api v2

  # Load configuration from custom .env file
  python run_bot.py --platform mastodon --env-file production.env

  # Custom poll interval (in seconds)
  python run_bot.py --platform mastodon --interval 120

  # Forward all existing posts on first run (no skip)
  python run_bot.py --platform mastodon --no-skip-existing

Environment Variables:
  Required for all platforms:
    TELEGRAM_BOT_TOKEN     - Your Telegram bot token
    TELEGRAM_CHAT_ID       - Target chat/group ID

  For Mastodon:
    MASTODON_INSTANCE      - Instance URL (default: https://mastodon.social)
    MASTODON_ACCESS_TOKEN  - Your Mastodon access token

  For Twitter/X:
    TWITTER_API_KEY              - Twitter API key
    TWITTER_API_SECRET           - Twitter API secret
    TWITTER_ACCESS_TOKEN         - Twitter access token
    TWITTER_ACCESS_TOKEN_SECRET  - Twitter access token secret
    TWITTER_BEARER_TOKEN         - Twitter bearer token (for API v2 only)

  Optional:
    POLL_INTERVAL          - Seconds between timeline checks (default: 60)
        """,
    )

    parser.add_argument(
        "--platform",
        type=str,
        required=True,
        choices=["mastodon", "twitter"],
        help="Social media platform to monitor",
    )

    parser.add_argument(
        "--env-file",
        type=str,
        help="Path to .env file (optional, will auto-load .env if present)",
    )

    parser.add_argument(
        "--interval",
        type=int,
        help="Poll interval in seconds (default: from POLL_INTERVAL env or 60)",
    )

    parser.add_argument(
        "--twitter-api",
        type=str,
        choices=["v1", "v2"],
        default="v1",
        help="Twitter API version to use (default: v1)",
    )

    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    parser.add_argument(
        "--no-skip-existing",
        action="store_true",
        help="Forward all existing posts on first run (may flood your chat)",
    )

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load environment variables
    load_environment(args.env_file)

    # Determine poll interval
    poll_interval = args.interval or int(os.getenv("POLL_INTERVAL", "60"))

    # Determine skip_existing setting
    skip_existing = not args.no_skip_existing

    # Print banner
    print("=" * 60)
    print("  Timeline Forwarder Bot for Telegram")
    print("=" * 60)
    print(f"Platform: {args.platform}")
    print(f"Poll interval: {poll_interval} seconds")
    print(f"Skip existing posts: {skip_existing}")
    if args.platform == "twitter":
        print(f"Twitter API version: {args.twitter_api}")
    print("=" * 60)
    print()

    # Run the bot
    run_bot(args.platform, poll_interval, args.twitter_api, skip_existing)


if __name__ == "__main__":
    main()
