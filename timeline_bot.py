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
"""

import html
import logging
import time
from datetime import datetime, timedelta
from typing import List, Optional, Set

import requests
import telebot
from telebot import types
from telebot.apihelper import ApiTelegramException

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class Post:
    """A post from the Mastodon timeline"""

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
        self.headers = {"Authorization": f"Bearer {access_token}"}
        self.seen_posts: Set[str] = set()

    def fetch_timeline(self, limit: int = 20) -> Optional[List[Post]]:
        """Fetch unseen home timeline posts, or return None if the poll fails."""
        try:
            url = f"{self.instance_url}/api/v1/timelines/home"
            params = {"limit": limit}

            response = requests.get(
                url, headers=self.headers, params=params, timeout=30
            )
            response.raise_for_status()

            statuses = response.json()
            if not isinstance(statuses, list):
                logger.error("Expected a list of statuses from the home timeline")
                return None

            posts = []
            for status in statuses:
                if not isinstance(status, dict) or status.get("id") in self.seen_posts:
                    continue
                post = self._parse_status(status)
                if post is not None:
                    posts.append(post)
            return posts

        except requests.RequestException as e:
            logger.error(f"Error fetching timeline: {e}")
            return None

    def _parse_status(self, status: dict) -> Optional[Post]:
        """Parse a Mastodon status into a Post object"""
        try:
            post_id = status["id"]
            url = status.get("url") or f"{self.instance_url}/web/statuses/{post_id}"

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
                url = (
                    original.get("url")
                    or f"{self.instance_url}/web/statuses/{original['id']}"
                )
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
        text = html.unescape(text)
        return text.strip()


class TimelineForwarderBot:
    """Main bot that forwards timeline posts to Telegram"""

    def __init__(self, telegram_token: str, target_chat_id: str, timeline_monitor):
        self.bot = telebot.TeleBot(telegram_token)
        self.telegram_token = telegram_token
        self.target_chat_id = target_chat_id
        self.timeline_monitor = timeline_monitor
        self.running = False

    def format_post_message(self, post: Post) -> str:
        """Format a post for Telegram message using HTML"""
        lines = []

        # Reply indicator
        if post.is_reply and post.reply_to_url:
            lines.append(
                f'💬 <b>Reply to <a href="{html.escape(post.reply_to_url)}">this post</a></b>'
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
        lines.append(f'<a href="{html.escape(post.url)}">View original post</a>')

        # Timestamp
        if post.created_at:
            lines.append(f"{post.created_at}")

        return "\n".join(lines)

    def forward_post(self, post: Post) -> bool:
        """Return whether the post text reached Telegram, with or without media."""
        try:
            message_text = self.format_post_message(post)
            if not self._send_media(post, message_text):
                self._send_text(message_text)
        except Exception as e:
            logger.error(
                "Error forwarding post %s: %s", post.post_id, self._safe_error(e)
            )
            return False

        logger.info("Forwarded post %s from %s", post.post_id, post.author)
        return True

    def _send_text(self, message_text: str):
        self.bot.send_message(self.target_chat_id, message_text, parse_mode="HTML")

    def _safe_error(self, error: Exception) -> str:
        return str(error).replace(self.telegram_token, "[redacted]")

    def _send_media(self, post: Post, message_text: str) -> bool:
        """Send the attachments and report whether the text was also sent."""
        if not post.media_urls:
            return False

        media_types = {
            "image": (types.InputMediaPhoto, self.bot.send_photo),
            "video": (types.InputMediaVideo, self.bot.send_video),
            "gifv": (types.InputMediaVideo, self.bot.send_video),
            "audio": (types.InputMediaAudio, self.bot.send_audio),
        }
        visual, audio = [], []
        for media in post.media_urls:
            if media["type"] in media_types:
                group = audio if media["type"] == "audio" else visual
                group.append(media)
            else:
                logger.warning("Unknown media type: %s", media["type"])

        # Count markup too for a conservative estimate of Telegram's caption limit.
        caption_fits = len(message_text.encode("utf-16-le")) <= 2 * 1024
        text_sent = bool(visual or audio) and not caption_fits
        if text_sent:
            self._send_text(message_text)
        for group in (visual, audio):
            if not group:
                continue
            caption = message_text if caption_fits and not text_sent else None
            try:
                if len(group) == 1:
                    media = group[0]
                    _, send = media_types[media["type"]]
                    send(
                        self.target_chat_id, media["url"], caption=caption, parse_mode="HTML"
                    )
                else:
                    album = [
                        media_types[media["type"]][0](
                            media["url"],
                            caption=caption if i == 0 else None,
                            parse_mode="HTML",
                        )
                        for i, media in enumerate(group[:10])
                    ]
                    self.bot.send_media_group(self.target_chat_id, album)
                text_sent = text_sent or caption is not None
            except Exception as e:
                # A rejected attachment can fall back to text. A transport error
                # may mean Telegram accepted the caption, so don't send it again now.
                if not text_sent and not (
                    isinstance(e, ApiTelegramException) and e.error_code == 400
                ):
                    raise
                logger.warning(
                    "Media for post %s was not confirmed: %s", post.post_id, self._safe_error(e)
                )

        return text_sent

    def start_monitoring(self, poll_interval: int = 60, skip_existing: bool = True):
        """Start monitoring timeline and forwarding posts

        Args:
            poll_interval: Seconds between timeline checks
            skip_existing: If True, mark existing posts as seen without forwarding.
                          If False, also forward posts from the initial poll.
        """
        self.running = True
        needs_baseline = skip_existing
        monitor = self.timeline_monitor

        try:
            while self.running:
                posts = monitor.fetch_timeline(limit=40 if needs_baseline else 20)
                if posts is not None:
                    if needs_baseline:
                        monitor.seen_posts.update(post.post_id for post in posts)
                        logger.info("Skipped %s existing posts", len(posts))
                        needs_baseline = False
                        continue

                    for post in reversed(posts):
                        if post.post_id not in monitor.seen_posts:
                            if self.forward_post(post):
                                monitor.seen_posts.add(post.post_id)
                            time.sleep(2)  # Rate limiting

                time.sleep(poll_interval)
        except KeyboardInterrupt:
            logger.info("Stopping timeline monitoring...")
        finally:
            self.running = False


# This module is meant to be imported and used by run_bot.py
# Run the bot using: uv run run_bot.py
