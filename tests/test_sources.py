"""Offline tests for source rotation, fallback behaviour, and HN parsing."""
import asyncio
import io
import pathlib
import sys
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import cloud_runner as cr  # noqa: E402
import modules.content_engine as ce  # noqa: E402


def make_item(key, source):
    return cr.DiscoveredItem(
        item_key=key,
        source=source,
        title=key,
        description="A sufficiently long description for quality checks.",
        url="https://example.com",
        stars="1",
        language="Python",
    )


class SourceRotationTests(unittest.TestCase):
    def test_rotation_slot_in_range(self):
        self.assertGreaterEqual(cr.todays_rotation_slot(), 0)
        self.assertLess(cr.todays_rotation_slot(), len(cr.ROTATION))

    def test_discover_falls_back_when_primary_empty(self):
        async def hn_empty():
            return []

        async def trending_ok():
            return [make_item("gh:acme/radar", "github_trending")]

        async def search_empty():
            return []

        replacements = {"hn": hn_empty, "trending": trending_ok, "search": search_empty}
        out = io.StringIO()
        with patch.dict(cr.FETCHERS, replacements):
            with redirect_stdout(out):
                items, primary = asyncio.run(cr.discover("hn"))

        self.assertEqual(primary, "hn")
        self.assertEqual([item.item_key for item in items], ["gh:acme/radar"])
        self.assertIn("falling back", out.getvalue())

    def test_discover_logs_primary_failure(self):
        async def hn_down():
            raise RuntimeError("Hacker News API HTTP 503")

        async def trending_ok():
            return [make_item("gh:acme/radar", "github_trending")]

        async def search_empty():
            return []

        replacements = {"hn": hn_down, "trending": trending_ok, "search": search_empty}
        out = io.StringIO()
        with patch.dict(cr.FETCHERS, replacements):
            with redirect_stdout(out):
                items, _ = asyncio.run(cr.discover("hn"))

        self.assertEqual(len(items), 1)
        self.assertIn("hn failed", out.getvalue())
        self.assertIn("503", out.getvalue())

    def test_discover_returns_empty_when_all_sources_fail(self):
        async def down():
            raise RuntimeError("unavailable")

        replacements = {"trending": down, "search": down, "hn": down}
        out = io.StringIO()
        with patch.dict(cr.FETCHERS, replacements):
            with redirect_stdout(out):
                items, _ = asyncio.run(cr.discover("trending"))

        self.assertEqual(items, [])
        self.assertIn("trending failed", out.getvalue())


class _FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


class _FakeClient:
    response = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url):
        return self.response


class HackerNewsTests(unittest.TestCase):
    def test_parsing(self):
        _FakeClient.response = _FakeResponse(200, {
            "hits": [{
                "objectID": "123",
                "title": "Show HN: Open-source LLM agent",
                "url": "https://example.com/tool",
                "points": 120,
                "num_comments": 7,
            }]
        })
        with patch.object(ce, "httpx", SimpleNamespace(AsyncClient=_FakeClient)):
            items = asyncio.run(ce.fetch_hackernews_ai_gems())

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source, "hackernews")
        self.assertEqual(items[0].title, "Open-source LLM agent")
        self.assertEqual(items[0].stars_int, 120)
        self.assertEqual(items[0].url, "https://example.com/tool")

    def test_http_error_raises(self):
        _FakeClient.response = _FakeResponse(503)
        with patch.object(ce, "httpx", SimpleNamespace(AsyncClient=_FakeClient)):
            with self.assertRaisesRegex(RuntimeError, "Hacker News API HTTP 503"):
                asyncio.run(ce.fetch_hackernews_ai_gems())


if __name__ == "__main__":
    unittest.main()
