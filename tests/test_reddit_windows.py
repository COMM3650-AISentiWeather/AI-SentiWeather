import datetime as dt
import sys
import types
import unittest
import json
import tempfile
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
try:
    import certifi  # noqa: F401
except ImportError:
    sys.modules["certifi"] = types.SimpleNamespace(where=lambda: "")
from forum_api import ArcticClient, ArcticTimeoutError
from forum_common import REDDIT_AI_SUBS, reddit_ai_context
from forum_sample import reddit_posts_window
import collect
import forum_api
import retag_forum
from project import read_rows, write_rows, iso


class FakeClient:
    def __init__(self, posts):
        self.posts = posts

    def get(self, path, params):
        return [p for p in self.posts if params["after"] < p["created_utc"] < params["before"]][:100]


class RedditWindowTest(unittest.TestCase):
    def test_splits_saturated_windows_without_losing_boundary_posts(self):
        posts = [{"id": str(i), "created_utc": i} for i in range(200)]
        stats = {"requests": 0}
        start = dt.datetime.fromtimestamp(0, dt.timezone.utc)
        end = dt.datetime.fromtimestamp(200, dt.timezone.utc)
        result = reddit_posts_window(FakeClient(posts), "test", start, end, stats)
        self.assertEqual({p["id"] for p in result}, {p["id"] for p in posts})
        self.assertGreater(stats["requests"], 1)

    def test_saturated_one_second_fails_explicitly(self):
        posts = [{"id": str(i), "created_utc": 0} for i in range(100)]
        with self.assertRaises(RuntimeError):
            reddit_posts_window(FakeClient(posts), "test", dt.datetime.fromtimestamp(0, dt.timezone.utc), dt.datetime.fromtimestamp(1, dt.timezone.utc), {"requests": 0})

    def test_failed_replacement_preserves_old_reddit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "Collected Data" / "forum_raw.csv"
            old = {"platform": "reddit", "id": "old", "url": "https://example.com", "published_at": "2026-10-02T00:00:00Z", "collected_at": "2026-10-02T00:00:00Z"}
            write_rows(raw, [old], "id source_type platform content_type published_at collected_at url title body text_scope companies".split())
            cutoff = dt.datetime(2026, 10, 5, tzinfo=dt.timezone.utc)
            def run(*args, **kwargs):
                path = root / "scratch" / "reddit.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"platform": "reddit", "window_start": iso(collect.START), "window_end": iso(cutoff), "status": "partial", "rows": []}))
            with patch.object(collect, "STATE", root), patch.object(collect, "BACKFILL", True), patch.object(collect, "WANTED", ("reddit",)), patch.object(collect, "cutoff_time", return_value=cutoff), patch.object(collect.subprocess, "run", side_effect=run):
                status = {}
                self.assertFalse(collect.forums(status))
                self.assertEqual(read_rows(raw)[0]["id"], "old")
                self.assertFalse((raw.parent / "reddit_community_v2.json").exists())

    def test_reddit_ai_context_and_retag_match_current_subreddits(self):
        for sub in ("artificial", "singularity", "LocalLLaMA", "ArtificialInteligence"):
            self.assertEqual(reddit_ai_context(sub), "ai")
            self.assertEqual(reddit_ai_context(url=f"https://www.reddit.com/r/{sub}/comments/1/"), "ai")
        for sub in ("Futurology", "ChatGPT", "ClaudeAI"):
            self.assertEqual(reddit_ai_context(sub), "")
            self.assertEqual(reddit_ai_context(url=f"https://www.reddit.com/r/{sub}/comments/1/"), "")
        self.assertNotIn("ChatGPT", REDDIT_AI_SUBS)
        self.assertNotIn("ClaudeAI", REDDIT_AI_SUBS)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "Collected Data" / "forum_raw.csv"
            rows = [
                {
                    "id": "reddit_ai",
                    "source_type": "forum",
                    "platform": "reddit",
                    "content_type": "post",
                    "published_at": "2026-10-02T00:00:00Z",
                    "collected_at": "2026-10-02T00:00:00Z",
                    "url": "https://www.reddit.com/r/ArtificialInteligence/comments/ai/",
                    "title": "Claude works great",
                    "body": "",
                    "text_scope": "title_only",
                    "companies": "",
                },
                {
                    "id": "reddit_broad",
                    "source_type": "forum",
                    "platform": "reddit",
                    "content_type": "post",
                    "published_at": "2026-10-02T00:00:00Z",
                    "collected_at": "2026-10-02T00:00:00Z",
                    "url": "https://www.reddit.com/r/Futurology/comments/broad/",
                    "title": "Claude works great",
                    "body": "",
                    "text_scope": "title_only",
                    "companies": "",
                },
            ]
            write_rows(raw, rows, list(rows[0]))
            with patch.object(retag_forum, "STATE", root):
                self.assertEqual(retag_forum.main(), 0)
            after = {r["id"]: r["companies"] for r in read_rows(raw)}
            self.assertEqual(after["reddit_ai"], "anthropic")
            self.assertEqual(after["reddit_broad"], "")

    def test_arctic_client_slows_down_and_raises_timeout_on_422(self):
        client = ArcticClient(min_interval=3.5)
        err = RuntimeError('reddit search HTTP 422: {"data":null,"error":"Timeout. Maybe slow down a bit"}')
        with patch.object(forum_api, "get_json", side_effect=err), patch.object(forum_api.time, "sleep") as sleep_mock:
            with self.assertRaises(ArcticTimeoutError):
                client.get("/api/posts/search", {"subreddit": "LocalLLaMA"}, max_attempts=3)
        self.assertGreater(client.min_interval, 3.5)
        self.assertEqual(sleep_mock.call_count, 3)

    def test_splits_timed_out_windows_without_losing_posts(self):
        posts = [{"id": "a", "created_utc": 100}, {"id": "b", "created_utc": 5000}]

        class FlakyClient:
            def __init__(self):
                self.calls = 0

            def get(self, path, params):
                self.calls += 1
                span = params["before"] - (params["after"] + 1)
                if span > 4000:
                    raise ArcticTimeoutError("HTTP 422 Timeout")
                return [p for p in posts if params["after"] < p["created_utc"] < params["before"]]

        flaky = FlakyClient()
        stats = {"requests": 0}
        result = reddit_posts_window(
            flaky,
            "LocalLLaMA",
            dt.datetime.fromtimestamp(0, dt.timezone.utc),
            dt.datetime.fromtimestamp(7200, dt.timezone.utc),
            stats,
        )
        self.assertEqual({p["id"] for p in result}, {"a", "b"})
        self.assertGreater(flaky.calls, 1)

        class AlwaysTimeoutClient:
            def get(self, path, params):
                raise ArcticTimeoutError("HTTP 422 Timeout")

        with self.assertRaises(ArcticTimeoutError):
            reddit_posts_window(
                AlwaysTimeoutClient(),
                "LocalLLaMA",
                dt.datetime.fromtimestamp(0, dt.timezone.utc),
                dt.datetime.fromtimestamp(3600, dt.timezone.utc),
                {"requests": 0},
            )

if __name__ == "__main__":
    unittest.main()
