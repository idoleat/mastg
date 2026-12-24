#!/usr/bin/env python3
"""
Mastodon Timeline Forwarder Bot Launcher

Usage:
    uv run run_bot.py
    uv run run_bot.py --env-file .env
"""

import argparse
import logging
import os
import sys
from typing import Optional

# Try to load python-dotenv if available
try:
    from dotenv import load_dotenv

    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False

# Import the main bot components
from timeline_bot import MastodonTimelineMonitor, TimelineForwarderBot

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
                "Run 'uv sync' from the repository root."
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


def run_bot(poll_interval: int = 60, skip_existing: bool = True):
    """Main function to run the bot"""

    # Validate Telegram configuration
    telegram_token, target_chat_id = validate_telegram_config()

    timeline_monitor = create_mastodon_monitor()

    # Initialize the Telegram bot
    logger.info("Initializing Telegram bot...")
    bot = TimelineForwarderBot(telegram_token, target_chat_id, timeline_monitor)

    # Start monitoring (runs in main thread)
    logger.info(f"Starting timeline monitoring (checking every {poll_interval}s)...")
    logger.info(f"Forwarding Mastodon posts to chat ID: {target_chat_id}")
    logger.info("Press Ctrl+C to stop the bot.")

    try:
        bot.start_monitoring(poll_interval, skip_existing)
    except KeyboardInterrupt:
        logger.info("Shutting down bot...")
        bot.running = False
        sys.exit(0)


def main():
    """Parse arguments and run the bot"""
    parser = argparse.ArgumentParser(
        description="Timeline Forwarder Bot - Forward Mastodon posts to Telegram",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run the bot
  uv run run_bot.py

  # Load configuration from custom .env file
  uv run run_bot.py --env-file production.env

  # Custom poll interval (in seconds)
  uv run run_bot.py --interval 120

  # Also forward the posts returned by the first poll
  uv run run_bot.py --no-skip-existing

Environment Variables:
  Required:
    TELEGRAM_BOT_TOKEN     - Your Telegram bot token
    TELEGRAM_CHAT_ID       - Target chat/group ID
    MASTODON_ACCESS_TOKEN  - Your Mastodon access token

  Optional:
    MASTODON_INSTANCE      - Instance URL (default: https://mastodon.social)
    POLL_INTERVAL          - Seconds between timeline checks (default: 60)
        """,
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


    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    parser.add_argument(
        "--no-skip-existing",
        action="store_true",
        help="Also forward posts already present in the first poll",
    )

    args = parser.parse_args()

    if args.verbose:
        # HTTP debug logs can contain the Telegram token in request URLs.
        for name in (__name__, "timeline_bot"):
            logging.getLogger(name).setLevel(logging.DEBUG)

    # Load environment variables
    load_environment(args.env_file)

    poll_interval = args.interval
    if poll_interval is None:
        try:
            poll_interval = int(os.getenv("POLL_INTERVAL", "60"))
        except ValueError:
            parser.error("POLL_INTERVAL must be a positive integer")
    if poll_interval <= 0:
        parser.error("--interval and POLL_INTERVAL must be positive integers")

    # Determine skip_existing setting
    skip_existing = not args.no_skip_existing

    # Print banner
    print("=" * 60)
    print("  Timeline Forwarder Bot for Telegram")
    print("=" * 60)

    print(f"Poll interval: {poll_interval} seconds")
    print(f"Skip existing posts: {skip_existing}")

    print("=" * 60)
    print()

    # Run the bot
    run_bot(poll_interval, skip_existing)


if __name__ == "__main__":
    main()
