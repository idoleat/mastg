#!/usr/bin/env python3
"""
Twitter/X Timeline Monitor Extension

This module provides Twitter/X timeline monitoring functionality for the
Timeline Forwarder Bot. It uses tweepy library to interact with Twitter API.

Requirements:
    pip install tweepy

Setup:
    1. Apply for Twitter Developer account at https://developer.twitter.com
    2. Create a new app and get API credentials
    3. Set environment variables:
       - TWITTER_API_KEY
       - TWITTER_API_SECRET
       - TWITTER_ACCESS_TOKEN
       - TWITTER_ACCESS_TOKEN_SECRET
       - TWITTER_BEARER_TOKEN (for API v2)
"""

import logging
from typing import List, Optional, Set
import os

try:
    import tweepy
except ImportError:
    raise ImportError(
        "tweepy is required for Twitter support. Install it with: pip install tweepy"
    )

logger = logging.getLogger(__name__)


class Post:
    """Generic post structure (must match timeline_bot.py)"""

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


class TwitterTimelineMonitor:
    """Monitor Twitter/X home timeline using API v2"""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        access_token: str,
        access_token_secret: str,
        bearer_token: str = None,
    ):
        self.seen_posts: Set[str] = set()

        # Initialize Tweepy client (API v2)
        if bearer_token:
            self.client = tweepy.Client(
                bearer_token=bearer_token,
                consumer_key=api_key,
                consumer_secret=api_secret,
                access_token=access_token,
                access_token_secret=access_token_secret,
                wait_on_rate_limit=True,
            )
        else:
            self.client = tweepy.Client(
                consumer_key=api_key,
                consumer_secret=api_secret,
                access_token=access_token,
                access_token_secret=access_token_secret,
                wait_on_rate_limit=True,
            )

        # Get authenticated user info
        try:
            self.me = self.client.get_me()
            logger.info(f"Authenticated as Twitter user: @{self.me.data.username}")
        except Exception as e:
            logger.error(f"Failed to authenticate with Twitter: {e}")
            raise

    def fetch_timeline(self, limit: int = 20) -> List[Post]:
        """Fetch posts from home timeline"""
        try:
            # Fetch home timeline using API v2
            # Note: This requires elevated access for Twitter API
            tweets = self.client.get_home_timeline(
                max_results=min(limit, 100),  # API limit is 100
                tweet_fields=[
                    "created_at",
                    "author_id",
                    "referenced_tweets",
                    "attachments",
                    "entities",
                ],
                expansions=[
                    "author_id",
                    "attachments.media_keys",
                    "referenced_tweets.id",
                    "referenced_tweets.id.author_id",
                ],
                media_fields=["url", "type", "preview_image_url", "alt_text"],
                user_fields=["username", "name"],
            )

            if not tweets.data:
                return []

            posts = []

            # Build user and media lookup dictionaries
            users = {user.id: user for user in (tweets.includes.get("users", []))}
            media_items = {
                media.media_key: media for media in (tweets.includes.get("media", []))
            }
            referenced_tweets = {
                tweet.id: tweet for tweet in (tweets.includes.get("tweets", []))
            }

            for tweet in tweets.data:
                post = self._parse_tweet(tweet, users, media_items, referenced_tweets)
                if post and post.post_id not in self.seen_posts:
                    posts.append(post)
                    self.seen_posts.add(post.post_id)

            return posts

        except tweepy.errors.Forbidden as e:
            logger.error(
                f"Twitter API access forbidden. You may need elevated access: {e}"
            )
            return []
        except tweepy.errors.TooManyRequests as e:
            logger.warning(f"Twitter rate limit reached: {e}")
            return []
        except Exception as e:
            logger.error(f"Error fetching Twitter timeline: {e}")
            return []

    def _parse_tweet(
        self,
        tweet,
        users: dict,
        media_items: dict,
        referenced_tweets: dict,
    ) -> Optional[Post]:
        """Parse a tweet into a Post object"""
        try:
            post_id = str(tweet.id)
            author = users.get(tweet.author_id)
            author_name = author.name if author else "Unknown"
            author_username = author.username if author else "unknown"

            # Check if this is a retweet
            is_retweet = False
            original_author = None
            content = tweet.text
            created_at = tweet.created_at.isoformat() if tweet.created_at else None

            if hasattr(tweet, "referenced_tweets") and tweet.referenced_tweets:
                for ref in tweet.referenced_tweets:
                    if ref.type == "retweeted":
                        is_retweet = True
                        # Get original tweet
                        original_tweet = referenced_tweets.get(ref.id)
                        if original_tweet:
                            content = original_tweet.text
                            # Get original author
                            if hasattr(original_tweet, "author_id"):
                                orig_author = users.get(original_tweet.author_id)
                                if orig_author:
                                    original_author = orig_author.name
                                    author_username = orig_author.username
                        break

            # Build tweet URL
            url = f"https://twitter.com/{author_username}/status/{post_id}"

            # Extract media
            media_urls = []
            if hasattr(tweet, "attachments") and tweet.attachments:
                media_keys = tweet.attachments.get("media_keys", [])
                for media_key in media_keys:
                    media = media_items.get(media_key)
                    if media:
                        media_url = None
                        media_type = media.type

                        if media_type == "photo":
                            media_url = media.url
                            media_type = "image"
                        elif media_type == "video" or media_type == "animated_gif":
                            # For videos, we get preview image
                            # Actual video download requires additional API calls
                            media_url = getattr(media, "preview_image_url", None)
                            media_type = "video"

                        if media_url:
                            media_urls.append(
                                {
                                    "type": media_type,
                                    "url": media_url,
                                    "description": getattr(media, "alt_text", ""),
                                }
                            )

            # Twitter doesn't have content warnings, but we could check for
            # sensitive content flag
            content_warning = None
            # Note: possibly_sensitive field requires different API access

            return Post(
                post_id=post_id,
                content=content,
                url=url,
                author=author_name,
                media_urls=media_urls,
                is_repost=is_retweet,
                original_author=original_author,
                content_warning=content_warning,
                created_at=created_at,
            )

        except Exception as e:
            logger.error(f"Error parsing tweet: {e}")
            return None


class TwitterTimelineMonitorV1:
    """
    Alternative implementation using Twitter API v1.1
    This may work for accounts without elevated access
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        access_token: str,
        access_token_secret: str,
    ):
        self.seen_posts: Set[str] = set()

        # Authenticate with Twitter API v1.1
        auth = tweepy.OAuth1UserHandler(
            api_key, api_secret, access_token, access_token_secret
        )
        self.api = tweepy.API(auth, wait_on_rate_limit=True)

        # Verify credentials
        try:
            self.me = self.api.verify_credentials()
            logger.info(f"Authenticated as Twitter user: @{self.me.screen_name}")
        except Exception as e:
            logger.error(f"Failed to authenticate with Twitter: {e}")
            raise

    def fetch_timeline(self, limit: int = 20) -> List[Post]:
        """Fetch posts from home timeline using API v1.1"""
        try:
            # Fetch home timeline
            tweets = self.api.home_timeline(
                count=min(limit, 200),  # API limit is 200
                tweet_mode="extended",
                include_entities=True,
            )

            posts = []

            for tweet in tweets:
                post = self._parse_tweet_v1(tweet)
                if post and post.post_id not in self.seen_posts:
                    posts.append(post)
                    self.seen_posts.add(post.post_id)

            return posts

        except tweepy.errors.TooManyRequests:
            logger.warning("Twitter rate limit reached")
            return []
        except Exception as e:
            logger.error(f"Error fetching Twitter timeline: {e}")
            return []

    def _parse_tweet_v1(self, tweet) -> Optional[Post]:
        """Parse a tweet from API v1.1 into a Post object"""
        try:
            post_id = str(tweet.id)
            author_name = tweet.user.name
            author_username = tweet.user.screen_name

            # Check if this is a retweet
            is_retweet = hasattr(tweet, "retweeted_status")
            original_author = None

            if is_retweet:
                original_tweet = tweet.retweeted_status
                content = original_tweet.full_text
                original_author = original_tweet.user.name
                author_username = original_tweet.user.screen_name
                created_at = original_tweet.created_at.isoformat()
            else:
                content = tweet.full_text
                created_at = tweet.created_at.isoformat()

            # Build tweet URL
            url = f"https://twitter.com/{author_username}/status/{post_id}"

            # Extract media
            media_urls = []
            source_tweet = tweet.retweeted_status if is_retweet else tweet

            if hasattr(source_tweet, "extended_entities"):
                for media in source_tweet.extended_entities.get("media", []):
                    media_type = media["type"]
                    media_url = None

                    if media_type == "photo":
                        media_url = media["media_url_https"]
                        media_type = "image"
                    elif media_type == "video" or media_type == "animated_gif":
                        # Get the highest quality video variant
                        variants = media.get("video_info", {}).get("variants", [])
                        mp4_variants = [
                            v for v in variants if v.get("content_type") == "video/mp4"
                        ]
                        if mp4_variants:
                            # Sort by bitrate and get highest
                            best_variant = max(
                                mp4_variants, key=lambda v: v.get("bitrate", 0)
                            )
                            media_url = best_variant["url"]
                        media_type = "video"

                    if media_url:
                        media_urls.append(
                            {
                                "type": media_type,
                                "url": media_url,
                                "description": media.get("ext_alt_text", ""),
                            }
                        )

            # Check for sensitive content
            content_warning = None
            if getattr(tweet, "possibly_sensitive", False):
                content_warning = "Sensitive content"

            return Post(
                post_id=post_id,
                content=content,
                url=url,
                author=author_name,
                media_urls=media_urls,
                is_repost=is_retweet,
                original_author=original_author,
                content_warning=content_warning,
                created_at=created_at,
            )

        except Exception as e:
            logger.error(f"Error parsing tweet: {e}")
            return None


def create_twitter_monitor(use_v1: bool = True):
    """
    Factory function to create a Twitter monitor with credentials from environment

    Args:
        use_v1: If True, use API v1.1 (more compatible), else use API v2 (requires elevated access)

    Returns:
        TwitterTimelineMonitor or TwitterTimelineMonitorV1 instance
    """
    api_key = os.getenv("TWITTER_API_KEY")
    api_secret = os.getenv("TWITTER_API_SECRET")
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")

    if not all([api_key, api_secret, access_token, access_token_secret]):
        raise ValueError("Twitter API credentials not found in environment variables")

    if use_v1:
        logger.info("Using Twitter API v1.1")
        return TwitterTimelineMonitorV1(
            api_key, api_secret, access_token, access_token_secret
        )
    else:
        logger.info("Using Twitter API v2")
        return TwitterTimelineMonitor(
            api_key, api_secret, access_token, access_token_secret, bearer_token
        )


if __name__ == "__main__":
    # Test the Twitter monitor
    logging.basicConfig(level=logging.INFO)

    print("Testing Twitter Timeline Monitor...")
    print("Make sure you have set the following environment variables:")
    print("  - TWITTER_API_KEY")
    print("  - TWITTER_API_SECRET")
    print("  - TWITTER_ACCESS_TOKEN")
    print("  - TWITTER_ACCESS_TOKEN_SECRET")
    print()

    try:
        monitor = create_twitter_monitor(use_v1=True)
        print("✅ Authentication successful!")
        print()

        print("Fetching timeline...")
        posts = monitor.fetch_timeline(limit=5)

        print(f"Found {len(posts)} posts:")
        print()

        for i, post in enumerate(posts, 1):
            print(f"{i}. {post.author}")
            if post.is_repost:
                print(f"   Reposted from: {post.original_author}")
            print(f"   {post.content[:100]}...")
            print(f"   {post.url}")
            print(f"   Media: {len(post.media_urls)} attachments")
            print()

    except Exception as e:
        print(f"❌ Error: {e}")
