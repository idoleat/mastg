import io
import logging
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, call, patch

import requests
from telebot.apihelper import ApiTelegramException

import run_bot
from timeline_bot import MastodonTimelineMonitor, Post, TimelineForwarderBot


TOKEN = "123456789:test-token"


def make_post(post_id="1", content="A test post", media=()):
    return Post(
        post_id,
        content,
        "https://example.com/post",
        "Author",
        media_urls=[
            {"type": kind, "url": f"https://example.com/{i}"}
            for i, kind in enumerate(media)
        ],
    )


class TimelineBotTests(unittest.TestCase):
    def setUp(self):
        self.monitor = MastodonTimelineMonitor("https://example.com", "mastodon-token")
        with patch("timeline_bot.telebot.TeleBot"):
            self.bot = TimelineForwarderBot(TOKEN, "-100", self.monitor)
        self.telegram = self.bot.bot

    @patch("timeline_bot.requests.get")
    def test_fetch_does_not_mark_posts_seen(self, get):
        status = {
            "id": "1",
            "url": None,
            "created_at": "2025-01-01T00:00:00Z",
            "account": {"display_name": "Author", "username": "author"},
        }
        get.return_value.json.return_value = [status]

        posts = self.monitor.fetch_timeline()

        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0].url, "https://example.com/web/statuses/1")
        self.assertEqual(self.monitor.seen_posts, set())
        self.monitor.seen_posts.add("1")
        with patch.object(self.monitor, "_parse_status") as parse:
            self.assertEqual(self.monitor.fetch_timeline(), [])
            parse.assert_not_called()

    @patch("timeline_bot.time.sleep")
    def test_failed_startup_poll_does_not_forward_existing_posts(self, sleep):
        baseline, new = make_post("1"), make_post("2")
        fetch = Mock(side_effect=[None, [baseline], [new], KeyboardInterrupt])
        with patch.object(self.monitor, "fetch_timeline", fetch):
            self.bot.start_monitoring()

        self.assertEqual(fetch.call_args_list, [call(limit=40)] * 2 + [call(limit=20)] * 2)
        self.telegram.send_message.assert_called_once()
        self.assertEqual(self.monitor.seen_posts, {"1", "2"})

    @patch("timeline_bot.time.sleep")
    def test_failed_delivery_is_retried_but_success_is_not(self, sleep):
        post = make_post()
        self.telegram.send_message.side_effect = [requests.Timeout(), None]
        with patch.object(
            self.monitor, "fetch_timeline", side_effect=[[post]] * 3 + [KeyboardInterrupt]
        ):
            with self.assertLogs("timeline_bot", "ERROR"):
                self.bot.start_monitoring(skip_existing=False)

        self.assertEqual(self.telegram.send_message.call_count, 2)
        self.assertEqual(self.monitor.seen_posts, {post.post_id})

    def test_unsupported_attachments_still_forward_text(self):
        with self.assertLogs("timeline_bot", "WARNING"):
            self.assertTrue(self.bot.forward_post(make_post(media=("unknown",))))
        self.telegram.send_message.assert_called_once()

    def test_mixed_media_only_includes_the_caption_once(self):
        post = make_post(media=("audio", "image", "video", "audio"))
        self.assertTrue(self.bot.forward_post(post))
        self.assertEqual(self.telegram.send_media_group.call_count, 2)
        visual, audio = [
            request.args[1] for request in self.telegram.send_media_group.call_args_list
        ]
        self.assertIn("A test post", visual[0].caption)
        self.assertIsNone(visual[1].caption)
        self.assertEqual(len(audio), 2)
        self.assertTrue(all(item.caption is None for item in audio))
        self.telegram.send_message.assert_not_called()

    def test_long_caption_is_sent_as_text_and_photo_is_preserved(self):
        self.assertTrue(self.bot.forward_post(make_post(content="x" * 1500, media=("image",))))
        self.telegram.send_message.assert_called_once()
        self.telegram.send_photo.assert_called_once()
        self.assertIsNone(self.telegram.send_photo.call_args.kwargs["caption"])

    def test_rejected_audio_falls_back_to_text(self):
        self.telegram.send_audio.side_effect = ApiTelegramException(
            "sendAudio", None, {"error_code": 400, "description": "Bad Request"}
        )
        with self.assertLogs("timeline_bot", "WARNING"):
            self.assertTrue(self.bot.forward_post(make_post(media=("audio",))))
        self.telegram.send_message.assert_called_once()

    def test_transport_error_does_not_log_the_token(self):
        self.telegram.send_message.side_effect = requests.Timeout(f"Timeout for {TOKEN}")
        with self.assertLogs("timeline_bot", "ERROR") as logs:
            self.assertFalse(self.bot.forward_post(make_post()))
        self.assertNotIn(TOKEN, "\n".join(logs.output))


class LauncherTests(unittest.TestCase):
    @patch("run_bot.load_environment")
    @patch("run_bot.run_bot")
    def test_invalid_poll_interval_is_rejected(self, run, load_environment):
        for args, interval in (([], "bad"), ([], "0"), (["--interval", "-1"], "60")):
            with self.subTest(args=args, interval=interval):
                output = io.StringIO()
                with patch("sys.argv", ["run_bot.py", *args]), patch.dict(
                    "os.environ", {"POLL_INTERVAL": interval}
                ):
                    with redirect_stderr(output), self.assertRaises(SystemExit) as error:
                        run_bot.main()
                self.assertEqual(error.exception.code, 2)
                self.assertIn("positive integer", output.getvalue())
        run.assert_not_called()

    @patch("run_bot.load_environment")
    @patch("run_bot.run_bot")
    def test_verbose_leaves_third_party_log_levels_unchanged(self, run, load_environment):
        http_logger = logging.getLogger("urllib3")
        before = http_logger.getEffectiveLevel()
        for name in (None, "run_bot", "timeline_bot"):
            logger = logging.getLogger(name)
            self.addCleanup(logger.setLevel, logger.level)
        with patch("sys.argv", ["run_bot.py", "--verbose", "--interval", "60"]):
            with redirect_stdout(io.StringIO()):
                run_bot.main()
        self.assertEqual(http_logger.getEffectiveLevel(), before)
        self.assertEqual(logging.getLogger("timeline_bot").level, logging.DEBUG)
        run.assert_called_once_with(60, True)


if __name__ == "__main__":
    unittest.main()
