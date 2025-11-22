#!/usr/bin/env python3
"""
Configuration Test Script

This script helps you verify that your bot configuration is correct
before running the main bot. It checks:
- Environment variables are set
- API credentials are valid
- Telegram bot can connect
- Social media API can connect
- Target chat is accessible

Run this before starting the bot to catch configuration issues early.
"""

import os
import sys
import logging

# Try to load dotenv
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    print("⚠️  python-dotenv not installed. Make sure environment variables are set.")

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


class Colors:
    """ANSI color codes for terminal output"""

    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def print_header(text):
    """Print a formatted header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text.center(60)}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}\n")


def print_success(text):
    """Print success message"""
    print(f"{Colors.GREEN}✅ {text}{Colors.RESET}")


def print_error(text):
    """Print error message"""
    print(f"{Colors.RED}❌ {text}{Colors.RESET}")


def print_warning(text):
    """Print warning message"""
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.RESET}")


def print_info(text):
    """Print info message"""
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.RESET}")


def check_env_var(var_name, required=True):
    """Check if an environment variable is set"""
    value = os.getenv(var_name)
    if value:
        # Mask sensitive values
        if "TOKEN" in var_name or "SECRET" in var_name or "KEY" in var_name:
            masked = value[:8] + "..." + value[-4:] if len(value) > 12 else "***"
            print_success(f"{var_name} is set: {masked}")
        else:
            print_success(f"{var_name} is set: {value}")
        return True
    else:
        if required:
            print_error(f"{var_name} is NOT set (required)")
        else:
            print_warning(f"{var_name} is NOT set (optional)")
        return False


def test_telegram_config():
    """Test Telegram bot configuration"""
    print_header("Testing Telegram Configuration")

    token_ok = check_env_var("TELEGRAM_BOT_TOKEN", required=True)
    chat_id_ok = check_env_var("TELEGRAM_CHAT_ID", required=True)

    if not (token_ok and chat_id_ok):
        print_error("Telegram configuration incomplete")
        return False

    # Try to connect to Telegram
    try:
        import telebot

        bot = telebot.TeleBot(os.getenv("TELEGRAM_BOT_TOKEN"))

        # Test bot connection
        print_info("Testing bot connection...")
        me = bot.get_me()
        print_success(f"Bot connected: @{me.username} ({me.first_name})")

        # Test chat access
        print_info("Testing chat access...")
        try:
            chat_id = os.getenv("TELEGRAM_CHAT_ID")
            chat = bot.get_chat(chat_id)
            print_success(
                f"Chat accessible: {chat.title or chat.first_name or 'Private chat'}"
            )

            # Try to send a test message
            print_info("Sending test message...")
            bot.send_message(
                chat_id,
                "🤖 Timeline Forwarder Bot - Configuration Test\n\nThis is a test message. Your bot is configured correctly!",
            )
            print_success("Test message sent successfully!")

        except Exception as e:
            print_error(f"Cannot access chat: {e}")
            print_info("Make sure:")
            print_info("  1. The bot is added to the chat/group")
            print_info("  2. The bot has permission to send messages")
            print_info("  3. The TELEGRAM_CHAT_ID is correct")
            return False

        return True

    except ImportError:
        print_error("pyTelegramBotAPI not installed")
        print_info("Install it with: pip install pyTelegramBotAPI")
        return False
    except Exception as e:
        print_error(f"Telegram connection failed: {e}")
        return False


def test_mastodon_config():
    """Test Mastodon configuration"""
    print_header("Testing Mastodon Configuration")

    instance_ok = check_env_var("MASTODON_INSTANCE", required=False)
    token_ok = check_env_var("MASTODON_ACCESS_TOKEN", required=False)

    if not token_ok:
        print_warning("Mastodon not configured (skip if using Twitter)")
        return None

    try:
        import requests

        instance = os.getenv("MASTODON_INSTANCE", "https://mastodon.social")
        token = os.getenv("MASTODON_ACCESS_TOKEN")

        print_info(f"Testing connection to {instance}...")

        # Test API connection
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{instance}/api/v1/accounts/verify_credentials",
            headers=headers,
            timeout=10,
        )

        if response.status_code == 200:
            data = response.json()
            username = data.get("username", "unknown")
            display_name = data.get("display_name", "")
            print_success(f"Connected as: @{username} ({display_name})")
            print_success(f"Instance: {instance}")

            # Test timeline access
            print_info("Testing timeline access...")
            timeline_response = requests.get(
                f"{instance}/api/v1/timelines/home",
                headers=headers,
                params={"limit": 1},
                timeout=10,
            )
            if timeline_response.status_code == 200:
                print_success("Timeline accessible")
                return True
            else:
                print_warning(
                    f"Timeline returned status {timeline_response.status_code}"
                )
                return False
        else:
            print_error(f"Authentication failed: {response.status_code}")
            print_info("Check your MASTODON_ACCESS_TOKEN")
            return False

    except ImportError:
        print_error("requests library not installed")
        print_info("Install it with: pip install requests")
        return False
    except Exception as e:
        print_error(f"Mastodon connection failed: {e}")
        return False


def test_twitter_config():
    """Test Twitter configuration"""
    print_header("Testing Twitter Configuration")

    api_key_ok = check_env_var("TWITTER_API_KEY", required=False)
    api_secret_ok = check_env_var("TWITTER_API_SECRET", required=False)
    access_token_ok = check_env_var("TWITTER_ACCESS_TOKEN", required=False)
    access_secret_ok = check_env_var("TWITTER_ACCESS_TOKEN_SECRET", required=False)
    check_env_var("TWITTER_BEARER_TOKEN", required=False)

    if not all([api_key_ok, api_secret_ok, access_token_ok, access_secret_ok]):
        print_warning("Twitter not configured (skip if using Mastodon)")
        return None

    try:
        import tweepy

        print_info("Testing Twitter API connection...")

        api_key = os.getenv("TWITTER_API_KEY")
        api_secret = os.getenv("TWITTER_API_SECRET")
        access_token = os.getenv("TWITTER_ACCESS_TOKEN")
        access_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")

        # Try API v1.1 first (more compatible)
        auth = tweepy.OAuth1UserHandler(
            api_key, api_secret, access_token, access_secret
        )
        api = tweepy.API(auth)

        me = api.verify_credentials()
        print_success(f"Connected as: @{me.screen_name} ({me.name})")
        print_success(f"Followers: {me.followers_count}, Following: {me.friends_count}")

        # Test timeline access
        print_info("Testing timeline access...")
        timeline = api.home_timeline(count=1)
        print_success("Timeline accessible")

        return True

    except ImportError:
        print_error("tweepy not installed")
        print_info("Install it with: pip install tweepy")
        return False
    except Exception as e:
        print_error(f"Twitter connection failed: {e}")
        print_info("Make sure your API credentials are correct")
        return False


def test_dependencies():
    """Test if all required dependencies are installed"""
    print_header("Checking Dependencies")

    dependencies = {
        "pyTelegramBotAPI": "telebot",
        "requests": "requests",
        "python-dotenv": "dotenv",
        "tweepy": "tweepy",
    }

    all_ok = True
    for name, module in dependencies.items():
        try:
            __import__(module)
            print_success(f"{name} installed")
        except ImportError:
            if name in ["python-dotenv", "tweepy"]:
                print_warning(f"{name} not installed (optional)")
            else:
                print_error(f"{name} not installed (required)")
                all_ok = False

    return all_ok


def main():
    """Main test function"""
    print(f"\n{Colors.BOLD}Timeline Forwarder Bot - Configuration Test{Colors.RESET}")
    print(f"{Colors.BOLD}{'=' * 60}{Colors.RESET}\n")

    results = {}

    # Test dependencies
    results["dependencies"] = test_dependencies()

    # Test Telegram
    results["telegram"] = test_telegram_config()

    # Test social media platforms
    results["mastodon"] = test_mastodon_config()
    results["twitter"] = test_twitter_config()

    # Summary
    print_header("Test Summary")

    if results["dependencies"]:
        print_success("Dependencies: OK")
    else:
        print_error("Dependencies: FAILED - install missing packages")

    if results["telegram"]:
        print_success("Telegram: OK")
    else:
        print_error("Telegram: FAILED")

    if results["mastodon"] is True:
        print_success("Mastodon: OK")
    elif results["mastodon"] is False:
        print_error("Mastodon: FAILED")
    else:
        print_info("Mastodon: Not configured")

    if results["twitter"] is True:
        print_success("Twitter: OK")
    elif results["twitter"] is False:
        print_error("Twitter: FAILED")
    else:
        print_info("Twitter: Not configured")

    # Final verdict
    print()
    telegram_ok = results["telegram"]
    platform_ok = results["mastodon"] is True or results["twitter"] is True

    if telegram_ok and platform_ok:
        print_success("✨ All tests passed! You're ready to run the bot.")
        print()
        print_info("Start the bot with:")
        if results["mastodon"] is True:
            print(f"  {Colors.BOLD}python run_bot.py --platform mastodon{Colors.RESET}")
        if results["twitter"] is True:
            print(f"  {Colors.BOLD}python run_bot.py --platform twitter{Colors.RESET}")
        print()
        return 0
    else:
        print_error("❌ Some tests failed. Please fix the issues above.")
        print()
        if not telegram_ok:
            print_info("Fix Telegram configuration first (required for all platforms)")
        if not platform_ok:
            print_info("Configure at least one platform (Mastodon or Twitter)")
        print()
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Test interrupted by user{Colors.RESET}")
        sys.exit(1)
