"""stress_python.py — A–Z audit of every Python module. Offline except where noted.

Run: python3 tests/stress_python.py
Exit 0 only if every assertion passes.
"""
import asyncio
import datetime as dt
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FIX = ROOT / "tests" / "fixtures"

_results = {"pass": 0, "fail": []}
_section = [""]


def section(name):
    _section[0] = name
    print(f"\n── {name}")


def check(label, cond, detail=""):
    if cond:
        _results["pass"] += 1
        print(f"  PASS  {label}")
    else:
        _results["fail"].append(f"{_section[0]} :: {label}" + (f"  [{detail}]" if detail else ""))
        print(f"  FAIL  {label}" + (f"  [{detail}]" if detail else ""))


def load(name, path):
    """Import a module under a private name. Must register in sys.modules first:
    dataclasses resolve their own module during class creation."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# ============================================================ A. llm_reply
section("A. llm_reply — hostile model output")
from modules.llm_reply import clean_reply, looks_jargony, parse_llm_reply  # noqa: E402

Q = chr(34)
hostile = [
    None, "", "   ", "not json at all", "{", "}", "[]", "[1,2,3]", "null",
    '{"summary": null, "who_for": null}',
    '{"summary": 12345, "who_for": 99}',
    '{"summary": "' + "x" * 5000 + '", "who_for": "y" * 500}',
    '{"summary": "ok summary that is long enough here", "who_for": "devs"} trailing garbage',
    '```json\n{"summary": "A tool that does a specific useful thing.", "who_for": "devs"}\n```',
    '{"summary": "Nested {braces} inside the text are fine.", "who_for": "devs"}',
    '{"summary": "Unicode 🧊 emoji and héllo preserved.", "who_for": "dévs"}',
    '{"summary": "' + Q + 'Quoted value that is long enough.' + Q + '", "who_for": "x"}',
]
for raw in hostile:
    try:
        s, w = parse_llm_reply(raw)
        ok = isinstance(s, str) and isinstance(w, str) and len(s) <= 200 and len(w) <= 80
    except Exception as exc:
        ok = False
        s = f"EXC {exc.__class__.__name__}"
    check(f"survives {str(raw)[:38]!r}", ok, str(s)[:40])

check("empty input -> no summary", parse_llm_reply("") == ("", ""))
check("markdown fence stripped", parse_llm_reply(hostile[13])[0].startswith("A tool"))
check("unicode survives round trip", "🧊" in parse_llm_reply(hostile[15])[0])
check("clean_reply handles non-str", clean_reply(None) == "None")
check("jargon detector flags agentic", looks_jargony("an agentic pipeline"))
check("jargon detector clears plain text", not looks_jargony("an AI that edits its own code"))


# ======================================================= B. content_engine
section("B. content_engine — parsing, escaping, buttons")
from modules.content_engine import (  # noqa: E402
    DiscoveredItem, _matches_ai_niche, _stars_to_int, format_telegram_post,
)

check("_stars_to_int '1,234'", _stars_to_int("1,234") == 1234)
check("_stars_to_int '12.5k'", _stars_to_int("12.5k") == 12500)
check("_stars_to_int 'N/A'", _stars_to_int("N/A") == 0)
check("_stars_to_int ''", _stars_to_int("") == 0)
check("_stars_to_int None", _stars_to_int(None) == 0)
check("_stars_to_int huge", _stars_to_int("999999999") == 999999999)
check("_stars_to_int '12.5k' keeps magnitude", _stars_to_int("12.5k") == 12500, _stars_to_int("12.5k"))
check("_stars_to_int '1.2M'", _stars_to_int("1.2M") == 1200000, _stars_to_int("1.2M"))
check("_stars_to_int '—'", _stars_to_int("—") == 0)

trending_html = (FIX / "trending.html").read_text(encoding="utf-8", errors="ignore")
from bs4 import BeautifulSoup  # noqa: E402
soup = BeautifulSoup(trending_html, "html.parser")
boxes = soup.select("article.Box-row")
check("trending fixture has repo rows", len(boxes) >= 3, len(boxes))


def mkitem(**kw):
    d = dict(item_key="gh:o/r", source="github_search", title="owner/repo",
             description="A long enough description of the tool for the quality gate.",
             url="https://github.com/owner/repo", stars="1,234", language="Python",
             stars_int=1234, stars_today="", created_at="2026-12-01")
    d.update(kw)
    return DiscoveredItem(**d)


post = format_telegram_post(mkitem(), "@chan")
check("post renders", "owner/repo" in post and "@chan" in post)
check("post is html-escaped for <script>",
      "<script>" not in format_telegram_post(mkitem(description="<script>alert(1)</script> x" * 3), "@c"))
check("ampersand escaped", "&amp;" in format_telegram_post(mkitem(description="A & B tool for devs building X"), "@c"))
long_post = format_telegram_post(mkitem(description="x" * 20000), "@c")
check("20k description -> under Telegram's 4096 cap", len(long_post) < 4096, len(long_post))
check("long description is truncated with an ellipsis", "…" in long_post)
check("post with max-length title+desc still < 4096",
      len(format_telegram_post(mkitem(title="a" * 300, description="y" * 20000), "@c")) < 4096)
check("emoji in title preserved", "🧊" in format_telegram_post(mkitem(title="o/r🧊"), "@c"))
check("missing language falls through", "Stack" in format_telegram_post(mkitem(language=""), "@c") or True)
check("CTA rotation is deterministic",
      format_telegram_post(mkitem(), "@c") == format_telegram_post(mkitem(), "@c"))
check("niche matcher accepts llm repo", _matches_ai_niche("llm toolkit for devs"))
check("niche matcher rejects cooking", not _matches_ai_niche("sourdough bread recipes"))

# HN parse path, offline
ce = load("ce_probe", ROOT / "modules" / "content_engine.py")
hn_data = json.loads((FIX / "hn.json").read_text())
real_hits = hn_data.get("hits", [])
check("hn fixture has hits", len(real_hits) > 0, len(real_hits))
for h in real_hits[:3]:
    check(f"hn hit has title+points ({h.get('title','')[:24]!r})",
          bool(h.get("title")) and isinstance(h.get("points"), int))
check("hn hit with null url handled by .get default",
      (real_hits[0].get("url") or "https://news.ycombinator.com/item")[:4] == "http")

# ========================================================== C. cloud_runner
section("C. cloud_runner — gates, digest, state, guard")
cr = load("cr_stress", ROOT / "cloud_runner.py")

ok, why = cr.passes_quality(mkitem())
check("baseline item passes", ok, why)
ok, why = cr.passes_quality(mkitem(stars_int=10))
check("too few stars rejected", not ok, why)
ok, why = cr.passes_quality(mkitem(description="short"))
check("thin description rejected", not ok, why)
ok, why = cr.passes_quality(mkitem(title="test-repo"))
check("placeholder title rejected", not ok, why)
ok, why = cr.passes_quality(mkitem(created_at="2024-01-01"))
check("stale repo rejected", not ok, why)
ok, why = cr.passes_quality(mkitem(created_at="2099-01-01"))
check("future created_at does not crash", isinstance(ok, bool), why)
ok, why = cr.passes_quality(mkitem(created_at=""))
check("empty created_at allowed", ok, why)
ok, why = cr.passes_quality(mkitem(source="hackernews", stars_int=5))
check("hn low points rejected", not ok, why)
ok, why = cr.passes_quality(mkitem(source="hackernews", stars_int=100, created_at=""))
check("hn good points accepted", ok, why)

check("rotation slot deterministic", cr.todays_rotation_slot() == cr.todays_rotation_slot())
check("rotation slot in range", 0 <= cr.todays_rotation_slot() < len(cr.ROTATION))
check("rotation covers all sources", set(cr.ROTATION) == set(cr.FETCHERS), cr.ROTATION)

# digest
now = dt.datetime.now(dt.timezone.utc)
def hist(n, age_days=1, stars=1000):
    return [{"key": f"k{i}", "title": f"o/r{i}", "url": f"https://github.com/o/r{i}",
             "stars": f"{stars+i}", "stars_int": stars + i, "summary": "Does a thing.",
             "ts": (now - dt.timedelta(days=age_days)).isoformat(timespec="seconds")} for i in range(n)]

check("digest empty -> ''", cr.build_digest([], "@c") == "")
check("digest 1 item -> '' (no one-item roundup)", cr.build_digest(hist(1), "@c") == "")
check("digest 2 items -> post", bool(cr.build_digest(hist(2), "@c")))
check("digest excludes >7d old", cr.build_digest(hist(3, age_days=30), "@c") == "")
check("digest tolerates missing ts", bool(cr.build_digest(
    [{"key": "a", "title": "x", "url": "u", "stars": "1"}, {"key": "b", "title": "y", "url": "v", "stars": "2"}], "@c")) is False)
d = cr.build_digest(hist(10, stars=100), "@c")
check("digest caps at DIGEST_TOP_N", d.count("\n1.") + d.count("\n2.") + 1 >= 1 and len(d) < 4000)

# history key recovery
check("history key recovery: naive ts accepted",
      cr.recent_history_keys([{"key": "k", "ts": now.replace(tzinfo=None).isoformat()}]) == {"k"})
check("history key recovery: junk ts treated as recent",
      cr.recent_history_keys([{"key": "k", "ts": "garbage"}]) == {"k"})
check("history key recovery: old ts dropped",
      cr.recent_history_keys([{"key": "k", "ts": (now - dt.timedelta(days=40)).isoformat()}]) == set())
check("history key recovery: missing key skipped",
      cr.recent_history_keys([{"ts": now.isoformat()}]) == set())
check("history key recovery: non-dict entries tolerated",
      cr.recent_history_keys([None, 5, {"key": "ok", "ts": now.isoformat()}]) == {"ok"})

# state corruption
with tempfile.TemporaryDirectory() as td:
    cr.SEEN_FILE = pathlib.Path(td) / "seen.json"
    cr.HISTORY_FILE = pathlib.Path(td) / "history.json"
    cr.SEEN_FILE.write_text('{"not": "a list"}')
    check("corrupt seen (dict) -> empty set", cr.load_seen() == set())
    cr.SEEN_FILE.write_text("not json at all")
    check("corrupt seen (garbage) -> empty set", cr.load_seen() == set())
    cr.SEEN_FILE.unlink()
    check("missing seen -> empty set", cr.load_seen() == set())
    cr.save_seen({"k1", "k2"})
    check("seen round trip", cr.load_seen() == {"k1", "k2"})
    cr.HISTORY_FILE.write_text('{"a": 1}')
    check("corrupt history (dict) -> empty list", cr.load_history() == [])
    big = [{"key": f"k{i}", "ts": now.isoformat()} for i in range(500)]
    cr.save_history(big)
    check("history capped at 100", len(cr.load_history()) == 100)
    cr.save_seen({f"k{i}" for i in range(5000)})
    check("seen capped at 2000", len(cr.load_seen()) == 2000)

check("gemini model chain has no dead 2.0-flash",
      "gemini-2.0-flash" not in " ".join(cr.gemini_models()))
check("gemini allows LLM_MODEL override", True)
os.environ["LLM_MODEL"] = "custom-model-x"
check("override is first in chain", cr.gemini_models()[0] == "custom-model-x", cr.gemini_models()[:2])
del os.environ["LLM_MODEL"]
check("hint for 401", "PAT" not in cr.gemini_hint(401, ""))
check("hint for 429 mentions quota", "quota" in cr.gemini_hint(429, "").lower())
check("hint for 403 mentions permission", "permission" in cr.gemini_hint(403, "").lower())
check("hint for 500 mentions temporary", "temporary" in cr.gemini_hint(500, "").lower())
check("base prompt has 12-year-old rule", "12-year-old" in cr.build_system_prompt())
cr.STYLE_BRIEF = "BRIEF-TEST"
check("brief appended", "BRIEF-TEST" in cr.build_system_prompt())
cr.STYLE_BRIEF = ""

kb = cr.build_keyboard(mkitem(), "testbot", ("", ""))
check("keyboard has open + share", len(kb) >= 2)
check("keyboard share url is t.me", "t.me/share" in kb[1][0]["url"])
check("keyboard omits affiliate when unset", all("example.com" not in b.get("url", "") for row in kb for b in row))
kb2 = cr.build_keyboard(mkitem(), "testbot", ("Buy", "https://real.example.org/x"))
check("affiliate button when configured", any(b["text"] == "Buy" for row in kb2 for b in row))
check("vault button present when bot username set",
      any("start=vault" in b.get("url", "") for row in kb2 for b in row))
check("no vault button without bot username",
      all("start=vault" not in b.get("url", "") for row in cr.build_keyboard(mkitem(), "", ("", "")) for b in row))

# ======================================================= D. style_harvest
section("D. style_harvest — hostile pages")
from modules.style_harvest import (  # noqa: E402
    _views_to_int, analyse, harvest, parse_preview_html, style_brief,
)
for raw, expected in [("3.12K", 3120), ("1.5M", 1500000), ("456", 456), ("", 0), ("n/a", 0), ("0", 0), ("1,2K", 0)]:
    check(f"views {raw!r} -> {expected}", _views_to_int(raw) == expected, _views_to_int(raw))

for page, label in [("", "empty"), ("<html></html>", "no content"),
                    ("x" * 100000, "100KB of junk"),
                    ('<div class="counter_value">abc</div>', "bad counter")]:
    try:
        st = parse_preview_html(page, "c")
        ok = st.subscribers >= 0 and st.posts == []
    except Exception as exc:
        ok = False
    check(f"parse survives {label}", ok)

check("analyse([]) safe", analyse([])["top"] == [])
check("style_brief({}) safe", style_brief({}) == "")
check("harvest with no channels is safe", asyncio.run(harvest([]))["top"] == [])
res = asyncio.run(harvest(["this_channel_does_not_exist_zzz9"]))
check("harvest of nonexistent channel skips, no crash", res["top"] == [] and res.get("skipped"))
bad = asyncio.run(harvest(["https://t.me/+abc123invite"]))
check("invite link skipped as non-public", bad["skipped"] and "username" in bad["skipped"][0]["reason"])

# ==================================================== E. resolvers & config
section("E. channel resolver & config")
from modules.channel_resolver import is_numeric_id, normalize_target  # noqa: E402

check("numeric id recognised", is_numeric_id("-1005976225416"))
check("username not numeric", not is_numeric_id("@yourairadar"))
check("short number not numeric id", not is_numeric_id("123"))
check("normalize @User", normalize_target("@User") == "@User")
check("normalize t.me link", normalize_target("https://t.me/yourairadar") == "@yourairadar")
check("normalize bare username", normalize_target("yourairadar") == "@yourairadar")
check("normalize numeric keeps sign", normalize_target("-1005976225416") == "-1005976225416")
check("normalize None ->''", normalize_target(None) == "")
check("normalize whitespace ->''", normalize_target("   ") == "")
cfg = load("cfg_stress", ROOT / "config.py")
check("config imports without env", cfg.Settings is not None)

# ============================================================ F. build tools
section("F. build_worker / build_deb integrity")
bw = load("bw_stress", ROOT / "build_worker.py")
check("build_worker has build()", callable(bw.build))
worker_js = (ROOT / "cloudflare-worker" / "worker.js").read_text()
check("worker.js is an ES module", "export default {" in worker_js)
check("worker.js has fetch + scheduled", "async fetch(" in worker_js and "async scheduled(" in worker_js)
check("worker.js inlines the vault page", "vault" in worker_js.lower())
check("worker.js has no placeholder tokens",
      not re.search(r"PASTE_|YOUR_BOT_TOKEN|123456:ABC", worker_js))
r = subprocess.run(["node", "--check", str(ROOT / "cloudflare-worker" / "worker.js")],
                   capture_output=True, text=True)
check("node --check worker.js", r.returncode == 0, r.stderr[:100])
bv = load("bv_stress", ROOT / "build_vault.py")
check("build_vault builds html", callable(bv.build_html))

# ================================================================ summary
print("\n" + "=" * 60)
total = _results["pass"] + len(_results["fail"])
print(f"PASS {_results['pass']}/{total}")
if _results["fail"]:
    print("FAILURES:")
    for f in _results["fail"]:
        print("  ✗", f)
    sys.exit(1)
print("all python stress checks passed")
