"""Freshness guards: a January repo must not be announced in December."""
import asyncio
import datetime as dt
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import importlib.util
spec = importlib.util.spec_from_file_location("cr", ROOT / "cloud_runner.py")
cr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cr)
from modules.content_engine import DiscoveredItem  # noqa: E402

failed = 0
def check(label, cond, extra=""):
    global failed
    print(f"  {'PASS' if cond else 'FAIL'}  {label}" + (f"  [{extra}]" if extra and not cond else ""))
    if not cond: failed += 1

def mk(days_old, source="github_search", stars=5000):
    created = (dt.date.today() - dt.timedelta(days=days_old)).isoformat() if days_old is not None else ""
    return DiscoveredItem(item_key="gh:x/y", source=source, title="owner/repo",
                          description="A sufficiently long description of the tool for the gate.",
                          url="https://github.com/owner/repo", stars=f"{stars:,}",
                          language="Python", stars_int=stars, created_at=created)

print("freshness gate (MAX_REPO_AGE_DAYS = %d)" % cr.MAX_REPO_AGE_DAYS)
ok, why = cr.passes_quality(mk(3))
check("3-day-old repo is accepted", ok, why)
ok, why = cr.passes_quality(mk(cr.MAX_REPO_AGE_DAYS - 1))
check("just inside the window accepted", ok, why)
ok, why = cr.passes_quality(mk(cr.MAX_REPO_AGE_DAYS + 1))
check("just outside the window rejected", not ok, why)
check("rejection message names the date and age", "created" in why and "d old" in why, why)
ok, why = cr.passes_quality(mk(400))
check("a January repo in December is rejected", not ok, why)
ok, why = cr.passes_quality(mk(400, source="github_trending"))
check("trending is exempt (it is trending TODAY)", ok, why)
ok, why = cr.passes_quality(mk(None))
check("unknown creation date is allowed (trending has none)", ok, why)
ok, why = cr.passes_quality(mk(400, source="hackernews"))
check("HN stories are gated too", not ok, why)

print("\nsource-side filters")
src = (ROOT / "modules" / "content_engine.py").read_text()
check("search query sends created:>", "created:>{" in src or "created:>" in src)
# NB: "&sort=updated" is the query-param form; the word also appears in a comment
check("search sorts by stars, not updated", "&sort=stars" in src and "&sort=updated" not in src)
check("HN query bounds created_at_i", "created_at_i>" in src)

print("\nHN fetch actually includes the window in the request")
captured = {}
class FakeResp:
    status_code = 200
    def json(self): return {"hits": []}
class FakeClient:
    def __init__(self, *a, **k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def get(self, url, *a, **k):
        captured["url"] = url
        return FakeResp()
fake_httpx = types.SimpleNamespace(AsyncClient=FakeClient)
import modules.content_engine as ce
real = ce.httpx
ce.httpx = fake_httpx
asyncio.run(ce.fetch_hackernews_ai_gems(max_age_days=7))
ce.httpx = real
check("request URL carries created_at_i", "created_at_i>" in captured.get("url", ""), captured.get("url", "")[:80])

print("\nstyle harvest: stale formats are excluded too")
from modules.style_harvest import parse_preview_html
page = (ROOT / "tests" / "fixtures" / "preview_bestaitoolsai.html").read_text(encoding="utf-8", errors="ignore")
now = dt.datetime(2026, 12, 10, 20, 0, tzinfo=dt.timezone.utc)
wide = parse_preview_html(page, "x", now=now, min_age_hours=48, max_age_days=45)
narrow = parse_preview_html(page, "x", now=now, min_age_hours=48, max_age_days=5)
check("45d window keeps older posts", len(wide.posts) >= len(narrow.posts), f"{len(wide.posts)} vs {len(narrow.posts)}")
check("5d window excludes the older ones", len(narrow.posts) < len(wide.posts), f"{len(narrow.posts)} vs {len(wide.posts)}")
check("note explains both bounds", "older than" in narrow.note, narrow.note)

print()
print("all freshness tests passed" if failed == 0 else f"{failed} test(s) FAILED")
sys.exit(1 if failed else 0)
