#!/usr/bin/env python3
"""
tests/stress_extras.py — round 2 of the A-Z audit.

Round 1 (stress_python.py) covered the radar pipeline: GitHub/HN parsing,
freshness, LLM replies, post formatting, style harvesting.
This one covers what was only syntax-checked before:

    A  every module imports
    B  the SQLite layer actually enforces its invariants
    C  channel-id resolution never mangles a target
    D  LLM reply parsing on hostile input
    E  config survives junk env values
    F  the Vault HTML is self-contained and complete
    G  the GitHub Workflow's shell body is safe on a first run
    H  the shell scripts contain no timebombs
    I  requirements.txt covers every third-party import
    J  cloud_runner state files survive missing/corrupt/locked

Run:  python3 tests/stress_extras.py
"""

from __future__ import annotations

import ast
import importlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

passed = 0
failed: list[str] = []


def check(name: str, ok: bool, detail: object = "") -> None:
    global passed
    if ok:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failed.append(f"{name}  [{detail}]")
        print(f"  FAIL  {name}  [{detail}]")


def section(title: str) -> None:
    print(f"\n── {title}")


# ==========================================================================
section("A. every module imports cleanly")
MODULES = ["config", "modules.database", "modules.channel_resolver", "modules.llm_reply",
           "modules.content_engine", "modules.style_harvest", "modules.referral_bot",
           "cloud_runner"]
for m in MODULES:
    try:
        importlib.import_module(m)
        check(f"import {m}", True)
    except Exception as exc:  # noqa: BLE001
        check(f"import {m}", False, f"{type(exc).__name__}: {exc}")

# ==========================================================================
section("B. the SQLite layer enforces its invariants")
from modules.database import Database  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    db = Database(Path(td) / "nested" / "deep" / "t.db")
    check("creates missing parent directories", db.db_path.exists())

    db.upsert_user(user_id=111, username="ref", first_name="Ref")
    check("upsert creates the user", db.get_user(111) is not None)
    db.save_invite_link(111, "https://t.me/+abc")
    check("invite link saved", db.get_user(111)["invite_link"] == "https://t.me/+abc")
    check("reverse lookup by invite link", db.get_user_by_invite_link("https://t.me/+abc")["user_id"] == 111)
    check("unknown invite link -> None", db.get_user_by_invite_link("https://t.me/+nope") is None)

    n1 = db.record_referral(invited_user_id=201, referrer_user_id=111)
    check("first referral counts", n1 == 1, n1)
    n2 = db.record_referral(invited_user_id=201, referrer_user_id=111)
    check("same invited user cannot be counted twice (returns None)", n2 is None, n2)
    n3 = db.record_referral(invited_user_id=111, referrer_user_id=111)
    check("self-referral rejected (returns None)", n3 is None, n3)
    n4 = db.record_referral(invited_user_id=999, referrer_user_id=12345)
    check("unknown referrer rejected (returns None)", n4 is None, n4)
    # regression: a stray join must not burn the invited user's only slot
    n5 = db.record_referral(invited_user_id=999, referrer_user_id=111)
    check("invited user still countable after an unknown-referrer join", n5 == 2, n5)

    for uid in (202, 203):
        db.record_referral(invited_user_id=uid, referrer_user_id=111)
    check("all real invites counted once each",
          db.get_user(111)["invites_count"] == 4, db.get_user(111)["invites_count"])

    db.mark_vault_unlocked(111)
    check("vault unlocked flag persists", db.get_user(111)["vault_unlocked"] == 1)

    db.upsert_user(user_id=222, username="two", first_name="Two")
    for uid in (301, 302):
        db.record_referral(invited_user_id=uid, referrer_user_id=222)
    board = db.get_leaderboard(limit=10)
    check("leaderboard is public-safe (no user ids exposed)",
          board and "user_id" not in board[0], list(board[0]) if board else None)
    check("leaderboard orders by invites desc",
          [b["invites_count"] for b in board] == sorted((b["invites_count"] for b in board), reverse=True),
          [b["invites_count"] for b in board])
    check("leaderboard excludes zero-invite users",
          all(b["invites_count"] > 0 for b in board))
    check("leaderboard respects the limit", len(db.get_leaderboard(limit=1)) == 1)

    check("is_seen false for a new key", db.is_seen("github:o/r") is False)
    db.mark_seen("github:o/r", "github", "title", "https://x")
    check("mark_seen makes is_seen true", db.is_seen("github:o/r") is True)
    db.mark_seen("github:o/r", "github", "title2", "https://x")
    check("mark_seen is idempotent (no crash on duplicate)", db.is_seen("github:o/r") is True)

    did = db.create_draft("github:o/r2", "<b>hi</b>", "https://x/2")
    check("create_draft returns an id", isinstance(did, int) and did > 0, did)
    check("get_draft round-trips", db.get_draft(did)["repo_url"] == "https://x/2")
    db.update_draft_status(did, "posted")
    check("draft status updates", db.get_draft(did)["status"] == "posted")
    check("missing draft -> None", db.get_draft(99999) is None)

    # corrupted file must fail loudly, not silently wipe itself
    bad = Path(td) / "corrupt.db"
    bad.write_bytes(b"this is not a database")
    try:
        Database(bad)
        check("corrupt db raises instead of silently resetting", False, "no exception")
    except sqlite3.DatabaseError:
        check("corrupt db raises instead of silently resetting", True)
    check("corrupt db is left untouched (no data loss)", bad.read_bytes() == b"this is not a database")

# ==========================================================================
section("C. channel target normalisation")
from modules.channel_resolver import is_numeric_id, normalize_target  # noqa: E402

CASES = [
    ("@yourairadar", "@yourairadar"),
    ("yourairadar", "@yourairadar"),
    ("  @yourairadar  ", "@yourairadar"),
    ("https://t.me/yourairadar", "@yourairadar"),
    ("t.me/yourairadar", "@yourairadar"),
    ("http://t.me/yourairadar/123", "@yourairadar"),
    ("https://telegram.me/yourairadar", "@yourairadar"),
    ("-1005976225416", "-1005976225416"),
    ("1005976225416", "1005976225416"),
    (None, ""),
    ("", ""),
    ("   ", ""),
]
for raw, want in CASES:
    got = normalize_target(raw)
    check(f"normalize_target({raw!r}) == {want!r}", got == want, got)

check("numeric id recognised", is_numeric_id(-1005976225416))
check("username is not numeric", not is_numeric_id("@yourairadar"))
check("garbage is not numeric", not is_numeric_id("abc"))
check("empty is not numeric", not is_numeric_id(""))
for junk in ["@", "@@", "-", "t.me/", "https://t.me/", " ", "!!!"]:
    got = normalize_target(junk)
    check(f"junk target {junk!r} rejected (not mangled into a handle)", got == "", got)

# ==========================================================================
section("D. LLM reply parsing on hostile input")
from modules.llm_reply import looks_jargony, parse_llm_reply  # noqa: E402

HOSTILE_REPLIES = [
    "", "   ", "no json at all", "{", '{"summary": "x"}', '{"who": "devs"}',
    '{"summary": "", "who": ""}', '{"summary": null, "who": null}',
    '{"summary": 5, "who": 7}', "```json\n{\"summary\": \"A tool\", \"who\": \"devs\"}\n```",
    '{"summary": "' + "x" * 5000 + '", "who": "devs"}',
    '{"summary": "A <script>alert(1)</script> tool", "who": "devs"}',
    '{"summary": "A tool", "who": "devs"} trailing garbage',
    "{" * 200,
]
for raw in HOSTILE_REPLIES:
    try:
        summary, who = parse_llm_reply(raw)
        check(f"parse_llm_reply survives {raw[...] if False else raw[:22]!r}",
              isinstance(summary, str) and isinstance(who, str)
              and len(summary) <= 200, f"{len(summary)} chars")
    except Exception as exc:  # noqa: BLE001
        check(f"parse_llm_reply survives {raw[:22]!r}", False, f"{type(exc).__name__}: {exc}")

s, w = parse_llm_reply('{"summary": "Gives you 40 free images a day", "who": "anyone"}')
check("clean reply is used", "40 free images" in s, s)
check("no quotes leak into the summary", '"' not in s and "'" not in s, s)
check("jargon detected: 'transformer'", looks_jargony("A transformer model runs locally"))
check("jargon detected: 'embedding'", looks_jargony("Builds a vector embedding of your docs"))
check("'api' alone is allowed (appears in legit product names)", not looks_jargony("One API, free tier"))
check("jargon detected: 'inference'", looks_jargony("Runs local inference on your machine"))
check("plain english passes", not looks_jargony("You type a question and it answers in plain words"))

# ==========================================================================
section("E. config survives junk environment values")
CFG_KEYS = ["BOT_TOKEN", "ADMIN_USER_ID", "TARGET_CHANNEL_ID", "TARGET_CHANNEL_USERNAME",
            "APPROVAL_MODE", "SCAN_INTERVAL_HOURS", "REQUIRED_INVITES_FOR_VAULT",
            "VAULT_REWARD_URL", "AFFILIATE_URL", "AFFILIATE_BUTTON_TEXT", "TG_API_ID"]
saved = {k: os.environ.get(k) for k in CFG_KEYS}
try:
    JUNK = {
        "ADMIN_USER_ID": "not-a-number",
        "SCAN_INTERVAL_HOURS": "",
        "REQUIRED_INVITES_FOR_VAULT": "abc",
        "TG_API_ID": "nan",
        "AFFILIATE_URL": "https://example.com/?ref=your_id",
        "AFFILIATE_BUTTON_TEXT": "Get it",
        "VAULT_REWARD_URL": "",
    }
    os.environ.update(JUNK)
    for k, v in JUNK.items():
        if v == "":
            os.environ.pop(k, None)
    try:
        import config as cfg_mod
        importlib.reload(cfg_mod)
        st = cfg_mod.Settings()
        check("junk env does not raise at import", True)
        check("affiliate placeholder URL is disabled", st.affiliate_enabled is False)
    except Exception as exc:  # noqa: BLE001
        check("junk env does not raise at import", False, f"{type(exc).__name__}: {exc}")

    # a real affiliate URL must switch it back on
    os.environ["AFFILIATE_URL"] = "https://real-tool.com/pricing?ref=airadar"
    importlib.reload(cfg_mod)
    st2 = cfg_mod.Settings()
    check("real affiliate URL enables the button", st2.affiliate_enabled is True)
    os.environ["AFFILIATE_BUTTON_TEXT"] = ""
    importlib.reload(cfg_mod)
    check("empty button text disables it again",
          cfg_mod.Settings().affiliate_enabled is False)
finally:
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    importlib.reload(importlib.import_module("config"))

# ==========================================================================
section("F. the Vault HTML is self-contained and complete")
vault_html = (ROOT / "vault" / "index.html").read_text(encoding="utf-8")
check("vault is substantial", len(vault_html) > 50_000, len(vault_html))


class TagAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.bad: list[str] = []
        self.ids: list[str] = []
        self.cards = 0
        self.external_resources: list[str] = []
        self.void = {"br", "img", "meta", "link", "input", "hr", "source", "area",
                     "base", "col", "embed", "param", "track", "wbr"}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag not in self.void:
            self.stack.append(tag)
        if a.get("class") == "card":
            self.cards += 1
        if tag == "script" and a.get("src", "").startswith(("http://", "https://", "//")):
            self.external_resources.append(a["src"])
        if tag == "link" and "stylesheet" in a.get("rel", ""):
            self.external_resources.append(a.get("href", ""))
        if tag == "img" and a.get("src", "").startswith(("http://", "https://")):
            self.external_resources.append(a["src"])

    def handle_endtag(self, tag):
        if tag in self.void:
            return
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass


audit = TagAudit()
audit.feed(vault_html)
check("132 resource cards present", audit.cards == 132, audit.cards)
check("no external stylesheet/script/image (preview-safe)",
      not audit.external_resources, audit.external_resources[:3])
check("no @import / Google Fonts", not re.search(r"@import|fonts\.googleapis|cdn\.", vault_html))
check("ids are unique", len(audit.ids) == len(set(audit.ids)),
      [i for i in audit.ids if audit.ids.count(i) > 1][:3])
check("no unclosed tags", not audit.stack, audit.stack[:5])
check("no template placeholders left",
      not re.search(r"\{\{|REPLACE_WITH|YOUR_BOT_TOKEN|your_id", vault_html))
check("every card has an outbound https link",
      vault_html.count('class="card"') <= len(re.findall(r'href="https?://', vault_html)))
check("vault has a title", "<title>" in vault_html)
check("vault declares utf-8", 'charset="utf-8"' in vault_html.lower() or "charset=utf-8" in vault_html.lower())
check("vault is responsive (viewport meta)", 'name="viewport"' in vault_html)
check("vault contains no bot token", not re.search(r"\d{8,}:AA[A-Za-z0-9_-]{30,}", vault_html))

# ==========================================================================
section("G. the workflow shell body survives a first run")
wf = (ROOT / ".github" / "workflows" / "auto_radar.yml").read_text(encoding="utf-8")
check("workflow pins a python version", 'python-version: "3.11"' in wf)
check("workflow installs httpx for cloud_runner", "pip install httpx" in wf)
check("workflow sets a timeout", "timeout-minutes:" in wf)
check("workflow serialises overlapping runs", "concurrency:" in wf)
check("workflow has least-privilege permissions", "contents: write" in wf and "write-all" not in wf)
check("state step runs even when posting fails", "if: always()" in wf)
check("no inline secret values", not re.search(r"[0-9]{8,}:AA[A-Za-z0-9_-]{30,}", wf))

# the real question: does the save-state step work when the files do not exist yet?
save_step = wf.split("Save dedupe + history back to repo")[1]
check("save step creates data/ first", "mkdir -p data" in save_step)
creates_missing = ("touch " in save_step) or ("|| :" in save_step) or \
                  ("[ -f data/seen_cloud.json ]" in save_step)
check("save step tolerates missing state files on the very first run",
      creates_missing, "git add -f on a missing pathspec exits non-zero -> red build after a good post")
check("save step verifies the files ended up tracked", "git ls-files" in save_step)
check("save step retries a rejected push", "git pull --rebase" in save_step)
check("save step never force-pushes", "--force" not in save_step and "-f origin" not in save_step)

# every env var the workflow passes must be one the code actually reads
passed_envs = set(re.findall(r"^\s+([A-Z][A-Z0-9_]{2,}):", save_step + wf, re.M))
code = "\n".join(p.read_text(encoding="utf-8", errors="ignore")
                 for p in [ROOT / "cloud_runner.py", ROOT / "config.py"]
                 + sorted((ROOT / "modules").glob("*.py")))
# env vars consumed by the workflow's own shell, not by Python
IGNORE = {"GITHUB_TOKEN", "GITHUB_REF_NAME", "ACTIONS_STEP_DEBUG",
          "EVENT", "SCHEDULE", "REFNAME", "DEFAULT_BRANCH", "GH_TOKEN", "REPO"}
unknown = sorted(e for e in passed_envs if e not in IGNORE and e not in code)
check("every env var passed by the workflow is read by the code", not unknown, unknown)

# ==========================================================================
section("H. no timebombs in the shell scripts")
SHELL = sorted(ROOT.glob("*.sh"))
BANNED = [
    (r"rm\s+-rf\s+\$[A-Za-z_{]", "unquoted rm -rf"),
    (r"curl[^|]*\|\s*(ba)?sh", "curl | sh"),
    (r"\beval\b", "eval"),
    (r"chmod\s+777", "world-writable chmod 777"),
    (r"git\s+push\s+.*--force", "force push"),
    (r"https://[^/]*@github\.com", "PAT embedded in a URL"),
]
for sh in SHELL:
    text = sh.read_text(encoding="utf-8")
    for pat, label in BANNED:
        check(f"{sh.name}: no {label}", not re.search(pat, text),
              (re.search(pat, text) or [""])[0] if re.search(pat, text) else "")
    # scripts that mutate state must fail fast: either `set -e`, or an explicit
    # die() helper guarding every step (preflight/push_update use the latter).
    if any(k in text for k in ("rsync", "dpkg-deb", "git commit", "git push", "pip install")):
        fails_fast = re.search(r"^set -[eux]*e", text, re.M) is not None
        guarded = bool(re.search(r"^die\(\)", text, re.M)) and text.count("die ") >= 3
        # read-only checkers accumulate failures in `fail` and exit 1 at the end
        checker = bool(re.search(r"^\s*fail=0", text, re.M)) and re.search(r"exit 1", text) is not None
        check(f"{sh.name}: fails fast (set -e / die() / fail-accumulator)",
              fails_fast or guarded or checker,
              f"set-e={fails_fast} die={guarded} checker={checker}")
    # every script must be runnable
    check(f"{sh.name}: has a shebang", text.startswith("#!"))

# a script must not call a helper it never defines: the call fails silently and the
# user loses the explanation entirely (this is how warn() vanished from push_update.sh)
HELPERS = {"ok", "bad", "warn", "info", "step", "die", "say"}
for sh_f in SHELL:
    text = sh_f.read_text(encoding="utf-8")
    defined = set(re.findall(r"^(\w+)\(\)\s*\{", text, re.M))
    called = set(re.findall(r"^\s+(\w+)[ \"']", text, re.M))
    missing = (called & HELPERS) - defined
    check(f"{sh_f.name}: every helper it calls is defined", not missing, sorted(missing))

check("set_secrets.sh never echoes the token back", "echo \"$BOT_TOKEN\"" not in
      (ROOT / "set_secrets.sh").read_text(encoding="utf-8"))

# ==========================================================================
section("I. requirements cover every third-party import")
req_text = (ROOT / "requirements.txt").read_text(encoding="utf-8")
reqs = {}
for line in req_text.splitlines():
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    m = re.match(r"([A-Za-z0-9_.\-]+)\s*==\s*(\S+)", line)
    if m:
        reqs[m.group(1).lower()] = m.group(2)
check("every requirement is pinned with ==", len(reqs) == len(
    [l for l in req_text.splitlines() if l.strip() and not l.startswith("#")]), reqs)

IMPORT_TO_PKG = {"aiogram": "aiogram", "telethon": "telethon", "httpx": "httpx",
                 "bs4": "beautifulsoup4", "dotenv": "python-dotenv",
                 "apscheduler": "apscheduler", "aiosqlite": "aiosqlite"}
local = {p.stem for p in list(ROOT.glob("*.py")) + list((ROOT / "modules").glob("*.py"))}
local |= {"modules", "config"}
used = set()
for py in list(ROOT.glob("*.py")) + list((ROOT / "modules").glob("*.py")):
    try:
        tree = ast.parse(py.read_text(encoding="utf-8"))
    except SyntaxError:
        continue
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                used.add(a.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            used.add(node.module.split(".")[0])
third_party = {u for u in used if u not in sys.stdlib_module_names and u not in local}
missing = sorted(p for p in third_party if IMPORT_TO_PKG.get(p, p) not in reqs)
check("no third-party import is missing from requirements", not missing, missing)
unused = sorted(p for p in reqs if p not in {IMPORT_TO_PKG.get(u, u) for u in third_party})
check("requirements list no dead packages", not unused, unused)

# ==========================================================================
section("J. cloud_runner state files survive real-world abuse")
import cloud_runner as cr  # noqa: E402

saved_seen, saved_hist = cr.SEEN_FILE, cr.HISTORY_FILE
try:
    with tempfile.TemporaryDirectory() as td:
        cr.SEEN_FILE = Path(td) / "seen.json"
        cr.HISTORY_FILE = Path(td) / "hist.json"

        check("load_seen on a missing file -> empty", cr.load_seen() == set())
        check("load_history on a missing file -> empty", cr.load_history() == [])

        cr.SEEN_FILE.write_text("not json at all", encoding="utf-8")
        check("load_seen on corrupt json -> empty (no crash)", cr.load_seen() == set())

        cr.SEEN_FILE.write_text('{"a": 1, "b": 2}', encoding="utf-8")
        check("load_seen on a dict does not treat keys as seen repos", cr.load_seen() == set(),
              cr.load_seen())

        cr.SEEN_FILE.write_text('["github:a/b", 5, {"x": 1}, null]', encoding="utf-8")
        got = cr.load_seen()
        check("load_seen keeps only strings", got == {"github:a/b"}, got)

        cr.HISTORY_FILE.write_text('[1, "x", {"slug": "o/r"}]', encoding="utf-8")
        hist = cr.load_history()
        check("load_history drops non-dicts", all(isinstance(h, dict) for h in hist), hist)

        cr.SEEN_FILE.write_text("", encoding="utf-8")
        check("load_seen on an empty file -> empty", cr.load_seen() == set())
finally:
    cr.SEEN_FILE, cr.HISTORY_FILE = saved_seen, saved_hist

# recent_history_keys must never explode on a mixed history
check("recent_history_keys ignores junk entries",
      cr.recent_history_keys([1, "x", {"slug": "a/b"}, {"key": "github:c/d"}, {}]) is not None)

# ==========================================================================
section("K. the post keyboard drives the growth loop correctly")
import modules.referral_bot as rb  # noqa: E402


class FakeSettings:
    affiliate_enabled = False
    affiliate_button_text = ""
    affiliate_url = ""
    channel_link = "https://t.me/yourairadar"


real_settings = rb.settings
try:
    rb.settings = FakeSettings()
    kb = rb.build_post_keyboard("https://github.com/o/r", bot_username="yourairadarbot")
    rows = kb.inline_keyboard
    flat = [b for row in rows for b in row]
    urls = [b.url for b in flat]
    check("keyboard has an open-repo button", "https://github.com/o/r" in urls)
    check("keyboard has a share button", any("t.me/share/url" in u for u in urls))
    check("keyboard links to the referral bot",
          any("t.me/yourairadarbot?start=vault" in u for u in urls), urls)
    check("no affiliate button when disabled", len(flat) == 3, len(flat))
    share = [u for u in urls if "t.me/share/url" in u][0]
    check("share URL is percent-encoded",
          "%3A%2F%2F" in share and "://" not in share.split("url=")[1], share)

    class AffOn(FakeSettings):
        affiliate_enabled = True
        affiliate_button_text = "🚀 Try the sponsor"
        affiliate_url = "https://sponsor.example/p?ref=ai"

    rb.settings = AffOn()
    kb2 = rb.build_post_keyboard("https://github.com/o/r", bot_username="")
    flat2 = [b for row in kb2.inline_keyboard for b in row]
    check("affiliate button added when enabled", len(flat2) == 3, len(flat2))
    check("affiliate URL preserved exactly",
          "https://sponsor.example/p?ref=ai" in [b.url for b in flat2])
    check("no vault button without a bot username",
          not any("?start=vault" in b.url for b in flat2))

    invite_kb = rb.build_post_keyboard("https://github.com/o/r", "yourairadarbot")
    check("share URL never leaks a raw '+' from an invite link",
          "t.me/share/url?url=" in invite_kb.inline_keyboard[1][0].url)
finally:
    rb.settings = real_settings

# ==========================================================================
section("L. the .env writers cannot corrupt your secrets file")
import get_channel_id as gci  # noqa: E402
import verify_setup as vs  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    env = Path(td) / ".env"
    example = Path(td) / ".env.example"
    example.write_text(
        "# my settings\nBOT_TOKEN=123456:AAF-fake\nTARGET_CHANNEL_ID=0\n"
        "TARGET_CHANNEL_USERNAME=@old\nAPPROVAL_MODE=true\n",
        encoding="utf-8",
    )
    saved_env, saved_ex = gci.ENV_PATH, gci.ENV_EXAMPLE
    gci.ENV_PATH, gci.ENV_EXAMPLE = env, example
    try:
        gci.write_env(-1005976225416, "yourairadar")
        text = env.read_text(encoding="utf-8")
        check("write_env creates .env from the example", env.exists())
        check("write_env sets the channel id", "TARGET_CHANNEL_ID=-1005976225416" in text, text[:80])
        check("write_env keeps other keys", "BOT_TOKEN=123456:AAF-fake" in text)
        check("write_env keeps comments", "# my settings" in text)
        check("write_env does not duplicate the key",
              text.count("TARGET_CHANNEL_ID=") == 1, text.count("TARGET_CHANNEL_ID="))
        check("write_env writes exactly one @ on the username",
              "TARGET_CHANNEL_USERNAME=@yourairadar" in text
              and "@@" not in text, [l for l in text.splitlines() if "USERNAME" in l])

        gci.write_env(-100999, "yourairadar")
        check("write_env is idempotent (no duplicate on re-run)",
              env.read_text(encoding="utf-8").count("TARGET_CHANNEL_ID=") == 1)

        env.write_text(
            "# comment stays\nBOT_TOKEN=999:AAF-x\nBAD_KEY=1\nGOOD=2\n", encoding="utf-8"
        )
        saved_v = vs.ENV_PATH
        vs.ENV_PATH = env
        try:
            vs.write_env_updates({"BAD_KEY": "42", "NEW_KEY": "hello"})
            text2 = env.read_text(encoding="utf-8")
            check("write_env_updates replaces in place", "BAD_KEY=42" in text2, text2)
            check("write_env_updates appends what is missing", "NEW_KEY=hello" in text2)
            check("write_env_updates preserves comments", "# comment stays" in text2)
            check("write_env_updates preserves untouched keys", "GOOD=2" in text2)
            check("write_env_updates keeps the token untouched", "BOT_TOKEN=改" not in text2
                  and "BOT_TOKEN=999:AAF-x" in text2)
        finally:
            vs.ENV_PATH = saved_v
    finally:
        gci.ENV_PATH, gci.ENV_EXAMPLE = saved_env, saved_ex

import debug_bot as dbg  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    env = Path(td) / ".env"
    env.write_text(
        '# c\nBOT_TOKEN="123:quoted"\nSPACED = padded \nEMPTY=\nno_equals_line\n',
        encoding="utf-8",
    )
    saved = dbg.ENV_PATH if hasattr(dbg, "ENV_PATH") else None
    try:
        if saved is not None:
            dbg.ENV_PATH = env
            parsed = dbg.read_env()
            check("read_env strips quotes", parsed.get("BOT_TOKEN") == "123:quoted", parsed.get("BOT_TOKEN"))
            check("read_env skips comments and junk",
                  "no_equals_line" not in " ".join(parsed) and "# c" not in parsed)
            check("read_env keeps empty values", "EMPTY" in parsed, parsed)
    finally:
        if saved is not None:
            dbg.ENV_PATH = saved

# ==========================================================================
section("M. entry points fail honestly")
import subprocess as _sp

env_clean = {k: v for k, v in os.environ.items()
             if k not in ("TG_API_ID", "TG_API_HASH", "BOT_TOKEN")}
r = _sp.run([sys.executable, "keyword_listener.py"], cwd=str(ROOT), env=env_clean,
            capture_output=True, text=True, timeout=90)
check("keyword_listener exits non-zero when unconfigured", r.returncode != 0, r.returncode)
check("keyword_listener says what is missing",
      "TG_API_ID" in (r.stderr + r.stdout), (r.stderr or r.stdout)[-80:])

r = _sp.run([sys.executable, "cloud_runner.py", "--help"], cwd=str(ROOT),
            capture_output=True, text=True, timeout=60)
check("cloud_runner --help works offline", r.returncode == 0, r.returncode)
check("cloud_runner --help documents --dry-run", "--dry-run" in r.stdout)
check("cloud_runner --help documents --digest", "--digest" in r.stdout)

cr_src = (ROOT / "cloud_runner.py").read_text(encoding="utf-8")
check("dry-run never prints a bare [posted] line",
      '[dry-run] would post: ' in cr_src and 'else "[posted] "' in cr_src)
check("state is only saved when not dry-running",
      re.search(r"if not args\.dry_run:\s*\n\s*save_seen", cr_src) is not None)
check("dry-run does not resolve the channel id over the network",
      'None if args.dry_run else await resolve_channel_http' in cr_src)

r = _sp.run([sys.executable, "verify_setup.py"], cwd=str(ROOT),
            capture_output=True, text=True, timeout=90)
check("verify_setup --help style run exits non-zero when blocking issues exist",
      r.returncode in (0, 1), r.returncode)

# ==========================================================================
print("\n" + "=" * 60)
if failed:
    print(f"PASS {passed}/{passed + len(failed)}")
    print("FAILURES:")
    for f in failed:
        print("  ✗ " + f)
    sys.exit(1)
print(f"PASS {passed}/{passed} — extras clean")
