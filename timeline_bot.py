#!/usr/bin/env python3
"""
Timeline Forwarder Bot for Telegram

This bot monitors your Mastodon timeline (including reposts/boosts) and forwards
all posts to a specified Telegram group chat. It includes:
- Original post links
- Media attachments (images, videos, audio)
- Content warning expansion
- Support for reposts/boosts
- Reply detection and context

You can adapt this for other platforms (Twitter/X, Bluesky, etc.) by modifying
the timeline fetching logic.
"""

import os
import sys
import time
import logging
from typing import List, Optional, Set
import requests
from datetime import datetime
import telebot
from telebot import types

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class Post:
    """Generic post structure for any social media platform"""

    def __init__(
        self,
        post_id: str,
        content: str,
        url: str,
        author: str,
        media_urls: List[dict] = None,
        is_repost: bool = False,
        original_author: str = None,
        content_warning: str = None,
        created_at: str = None,
        is_reply: bool = False,
        reply_to_id: str = None,
        reply_to_url: str = None,
    ):
        self.post_id = post_id
        self.content = content
        self.url = url
        self.author = author
        self.media_urls = media_urls or []
        self.is_repost = is_repost
        self.original_author = original_author
        self.content_warning = content_warning
        self.created_at = created_at
        self.is_reply = is_reply
        self.reply_to_id = reply_to_id
        self.reply_to_url = reply_to_url


class MastodonTimelineMonitor:
    """Monitor Mastodon home timeline"""

    def __init__(self, instance_url: str, access_token: str):
        self.instance_url = instance_url.rstrip("/")
        self.access_token = access_token
        self.headers = {"Authorization": f"Bearer {access_token}"}
        self.seen_posts: Set[str] = set()

    def fetch_timeline(self, limit: int = 20) -> List[Post]:
        """Fetch posts from home timeline"""
        try:
            url = f"{self.instance_url}/api/v1/timelines/home"
            params = {"limit": limit}

            response = requests.get(
                url, headers=self.headers, params=params, timeout=30
            )
            response.raise_for_status()

            statuses = response.json()
            posts = []

            for status in statuses:
                post = self._parse_status(status)
                if post and post.post_id not in self.seen_posts:
                    posts.append(post)
                    self.seen_posts.add(post.post_id)

            return posts

        except requests.RequestException as e:
            logger.error(f"Error fetching timeline: {e}")
            return []

    def _parse_status(self, status: dict) -> Optional[Post]:
        """Parse a Mastodon status into a Post object"""
        try:
            from datetime import datetime, timedelta

            post_id = status["id"]
            url = status["url"]

            # Parse and format the timestamp (UTC+8)
            created_at_str = status["created_at"]
            created_at_dt = datetime.fromisoformat(
                created_at_str.replace("Z", "+00:00")
            )
            created_at_utc8 = created_at_dt + timedelta(hours=8)
            created_at = created_at_utc8.strftime("%H:%M %Y-%m-%d")

            # Check if this is a boost/repost
            is_repost = status.get("reblog") is not None

            # Check if this is a reply
            is_reply = status.get("in_reply_to_id") is not None
            reply_to_id = status.get("in_reply_to_id")

            if is_repost:
                # For boosts, get the original post data
                original = status["reblog"]
                content = self._strip_html(original.get("content", ""))
                author = (
                    status["account"]["display_name"] or status["account"]["username"]
                )
                original_author = (
                    original["account"]["display_name"]
                    or original["account"]["username"]
                )
                content_warning = original.get("spoiler_text", "")
                media_urls = self._extract_media(original)
                url = original["url"]
                # Check if the boosted post is a reply
                is_reply = original.get("in_reply_to_id") is not None
                reply_to_id = original.get("in_reply_to_id")
            else:
                # Regular post
                content = self._strip_html(status.get("content", ""))
                author = (
                    status["account"]["display_name"] or status["account"]["username"]
                )
                original_author = None
                content_warning = status.get("spoiler_text", "")
                media_urls = self._extract_media(status)

            # Build reply URL if this is a reply
            reply_to_url = None
            if is_reply and reply_to_id:
                # Fetch the actual URL of the post being replied to
                reply_to_url = self._get_status_url(reply_to_id)

            return Post(
                post_id=post_id,
                content=content,
                url=url,
                author=author,
                media_urls=media_urls,
                is_repost=is_repost,
                original_author=original_author,
                content_warning=content_warning,
                created_at=created_at,
                is_reply=is_reply,
                reply_to_id=reply_to_id,
                reply_to_url=reply_to_url,
            )

        except Exception as e:
            logger.error(f"Error parsing status: {e}")
            return None

    def _get_status_url(self, status_id: str) -> Optional[str]:
        """Fetch the URL of a specific status by ID"""
        try:
            url = f"{self.instance_url}/api/v1/statuses/{status_id}"
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            status = response.json()
            return status.get("url")
        except Exception as e:
            logger.warning(f"Could not fetch URL for status {status_id}: {e}")
            # Fallback to web URL format
            return f"{self.instance_url}/web/statuses/{status_id}"

    def _extract_media(self, status: dict) -> List[dict]:
        """Extract media attachments from a status"""
        media_list = []

        for attachment in status.get("media_attachments", []):
            media_type = attachment.get("type")  # image, video, gifv, audio
            media_url = attachment.get("url")

            if media_url:
                media_list.append(
                    {
                        "type": media_type,
                        "url": media_url,
                        "description": attachment.get("description", ""),
                    }
                )

        return media_list

    def _strip_html(self, html_content: str) -> str:
        """Strip HTML tags from content"""
        import re

        # Replace line break tags with newlines before removing tags
        text = html_content
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</p>", "\n\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<p>", "", text, flags=re.IGNORECASE)

        # Remove remaining HTML tags
        text = re.sub("<.*?>", "", text)

        # Decode HTML entities
        import html

        text = html.unescape(text)
        return text.strip()


class TimelineForwarderBot:
    """Main bot that forwards timeline posts to Telegram"""

    def __init__(self, telegram_token: str, target_chat_id: str, timeline_monitor):
        self.bot = telebot.TeleBot(telegram_token)
        self.target_chat_id = target_chat_id
        self.timeline_monitor = timeline_monitor
        self.running = False

        # Register handlers
        self._register_handlers()

    def _register_handlers(self):
        """Register bot command handlers"""

        @self.bot.message_handler(commands=["start", "help"])
        def send_welcome(message):
            help_text = (
                "🤖 *Timeline Forwarder Bot*\n\n"
                "This bot forwards posts from your timeline to this chat.\n\n"
                "*Commands:*\n"
                "/start or /help - Show this message\n"
                "/status - Check bot status\n"
                "/test - Send a test message\n\n"
                "The bot will automatically forward new posts as they appear in your timeline."
            )
            self.bot.reply_to(message, help_text, parse_mode="HTML")

        @self.bot.message_handler(commands=["status"])
        def send_status(message):
            status = "✅ Running" if self.running else "❌ Stopped"
            seen_count = len(self.timeline_monitor.seen_posts)
            status_text = (
                f"*Bot Status:* {status}\n"
                f"*Posts seen:* {seen_count}\n"
                f"*Target chat:* `{self.target_chat_id}`"
            )
            self.bot.reply_to(message, status_text, parse_mode="HTML")

        @self.bot.message_handler(commands=["test"])
        def send_test(message):
            self.bot.reply_to(message, "✅ Bot is working correctly!")

    def format_post_message(self, post: Post) -> str:
        """Format a post for Telegram message using HTML"""
        import html

        lines = []

        # Reply indicator
        if post.is_reply and post.reply_to_url:
            lines.append(
                f'💬 <b>Reply to <a href="{post.reply_to_url}">this post</a></b>'
            )
            lines.append("")

        # Header with author info
        if post.is_repost:
            author_esc = html.escape(post.author)
            orig_author_esc = html.escape(post.original_author)
            lines.append(f"🔁 <b>{author_esc}</b> boosted <b>{orig_author_esc}</b>")
        else:
            author_esc = html.escape(post.author)
            lines.append(f"📝 <b>{author_esc}</b>")

        lines.append("")

        # Content warning (always expand as per requirements)
        if post.content_warning:
            cw_esc = html.escape(post.content_warning)
            lines.append(f"⚠️ <b>CW:</b> {cw_esc}")
            lines.append("")

        # Post content
        if post.content:
            # Truncate very long posts
            content = (
                post.content[:3000] + "..."
                if len(post.content) > 3000
                else post.content
            )
            # Escape HTML but preserve line breaks
            content_esc = html.escape(content)
            lines.append(content_esc)
            lines.append("")

        # Link to original post
        lines.append(f'🔗 <a href="{post.url}">View original post</a>')

        # Timestamp
        if post.created_at:
            lines.append(f"🕐 {post.created_at}")

        return "\n".join(lines)

    def download_media(self, url: str) -> Optional[bytes]:
        """Download media file from URL"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error(f"Error downloading media from {url}: {e}")
            return None

    def forward_post(self, post: Post):
        """Forward a single post to the Telegram group"""
        try:
            message_text = self.format_post_message(post)

            # If there are media attachments, send them with the message
            if post.media_urls:
                self._send_post_with_media(post, message_text)
            else:
                # Send text-only message
                self.bot.send_message(
                    self.target_chat_id,
                    message_text,
                    parse_mode="HTML",
                    disable_web_page_preview=False,
                )

            logger.info(f"Forwarded post {post.post_id} from {post.author}")

        except Exception as e:
            logger.error(f"Error forwarding post {post.post_id}: {e}")
            # Try sending without markdown if formatting fails
            try:
                self.bot.send_message(
                    self.target_chat_id, f"Error formatting post. Link: {post.url}"
                )
            except:
                pass

    def _send_post_with_media(self, post: Post, message_text: str):
        """Send post with media attachments"""
        media_group = []
        single_media = None

        for idx, media in enumerate(
            post.media_urls[:10]
        ):  # Telegram limit: 10 media per group
            media_type = media["type"]
            media_url = media["url"]
            caption = message_text if idx == 0 else None

            try:
                if media_type == "image":
                    media_obj = types.InputMediaPhoto(
                        media_url, caption=caption, parse_mode="HTML"
                    )
                    media_group.append(media_obj)
                elif media_type in ["video", "gifv"]:
                    media_obj = types.InputMediaVideo(
                        media_url, caption=caption, parse_mode="HTML"
                    )
                    media_group.append(media_obj)
                elif media_type == "audio":
                    # Audio can't be in media group, send separately
                    if not single_media:
                        single_media = ("audio", media_url)
                else:
                    logger.warning(f"Unknown media type: {media_type}")

            except Exception as e:
                logger.error(f"Error preparing media {media_url}: {e}")

        # Send media group if we have multiple images/videos
        if len(media_group) > 1:
            try:
                self.bot.send_media_group(self.target_chat_id, media_group)
            except Exception as e:
                logger.error(f"Error sending media group: {e}")
                # Fallback: send text message with link
                self.bot.send_message(
                    self.target_chat_id, message_text, parse_mode="HTML"
                )
        elif len(media_group) == 1:
            # Send single media item
            try:
                media = media_group[0]
                if isinstance(media, types.InputMediaPhoto):
                    self.bot.send_photo(
                        self.target_chat_id,
                        media.media,
                        caption=message_text,
                        parse_mode="HTML",
                    )
                elif isinstance(media, types.InputMediaVideo):
                    self.bot.send_video(
                        self.target_chat_id,
                        media.media,
                        caption=message_text,
                        parse_mode="HTML",
                    )
            except Exception as e:
                logger.error(f"Error sending single media: {e}")
                self.bot.send_message(
                    self.target_chat_id, message_text, parse_mode="HTML"
                )

        # Send audio separately if present
        if single_media and single_media[0] == "audio":
            try:
                self.bot.send_audio(self.target_chat_id, single_media[1])
                self.bot.send_message(
                    self.target_chat_id, message_text, parse_mode="HTML"
                )
            except Exception as e:
                logger.error(f"Error sending audio: {e}")

    def start_monitoring(self, poll_interval: int = 60, skip_existing: bool = True):
        """Start monitoring timeline and forwarding posts

        Args:
            poll_interval: Seconds between timeline checks
            skip_existing: If True, mark existing posts as seen without forwarding.
                          If False, forward all existing posts on first run.
        """
        self.running = True
        logger.info("Starting timeline monitoring...")

        if skip_existing:
            # Initial fetch to populate seen posts (don't forward these)
            logger.info("Fetching initial timeline to mark existing posts as seen...")
            initial_posts = self.timeline_monitor.fetch_timeline(limit=40)
            logger.info(f"Marked {len(initial_posts)} existing posts as seen")
        else:
            logger.info(
                "Skip existing posts is disabled - will forward all posts including existing ones"
            )

        logger.info(
            f"Now monitoring timeline. Will check every {poll_interval} seconds."
        )

        try:
            while self.running:
                # Fetch new posts
                new_posts = self.timeline_monitor.fetch_timeline(limit=20)

                # Forward new posts (in chronological order - oldest first)
                for post in reversed(new_posts):
                    self.forward_post(post)
                    time.sleep(2)  # Rate limiting

                # Wait before next check
                time.sleep(poll_interval)

        except KeyboardInterrupt:
            logger.info("Stopping timeline monitoring...")
            self.running = False
        except Exception as e:
            logger.error(f"Error in monitoring loop: {e}")
            self.running = False

    def run(self):
        """Run the bot (for command handling only, use start_monitoring for timeline)"""
        logger.info("Bot is ready for commands")
        self.bot.infinity_polling()


def main():
    """Main entry point"""
    # Load configuration from environment variables
    TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TARGET_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
    MASTODON_INSTANCE = os.getenv("MASTODON_INSTANCE", "https://mastodon.social")
    MASTODON_TOKEN = os.getenv("MASTODON_ACCESS_TOKEN")
    POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "60"))
    SKIP_EXISTING = os.getenv("SKIP_EXISTING", "true").lower() in ("true", "1", "yes")

    # Validate configuration
    if not TELEGRAM_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN environment variable is required")
        sys.exit(1)

    if not TARGET_CHAT_ID:
        logger.error("TELEGRAM_CHAT_ID environment variable is required")
        sys.exit(1)

    if not MASTODON_TOKEN:
        logger.error("MASTODON_ACCESS_TOKEN environment variable is required")
        sys.exit(1)

    # Initialize timeline monitor
    logger.info(f"Connecting to Mastodon instance: {MASTODON_INSTANCE}")
    timeline_monitor = MastodonTimelineMonitor(MASTODON_INSTANCE, MASTODON_TOKEN)

    # Initialize bot
    logger.info("Initializing Telegram bot...")
    bot = TimelineForwarderBot(TELEGRAM_TOKEN, TARGET_CHAT_ID, timeline_monitor)

    # Start monitoring in background
    import threading

    monitoring_thread = threading.Thread(
        target=bot.start_monitoring, args=(POLL_INTERVAL, SKIP_EXISTING), daemon=True
    )
    monitoring_thread.start()

    # Run bot command handler
    bot.run()


if __name__ == "__main__":
    main()
