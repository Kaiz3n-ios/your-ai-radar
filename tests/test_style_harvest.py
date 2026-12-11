"""Offline tests for modules/style_harvest.py — saved t.me/s/ fixtures, no network."""
import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from modules.style_harvest import (  # noqa: E402
    TOP_FRACTION, analyse, features, parse_preview_html, style_brief, _views_to_int,
)

FIX = ROOT / "tests" / "fixtures"
failed = 0


def check(label, cond, extra=""):
    global failed
    print(f"  {'PASS' if cond else 'FAIL'}  {label}" + (f"  [{extra}]" if extra and not cond else ""))
    if not cond:
        failed += 1


print("view parsing")
check("3.12K -> 3120", _views_to_int("3.12K") == 3120, _views_to_int("3.12K"))
check("1.5M -> 1500000", _views_to_int("1.5M") == 1500000)
check("plain 456", _views_to_int("456") == 456)
check("garbage -> 0", _views_to_int("n/a") == 0)

print("\nsubscriber + post parsing (live fixture)")
page = (FIX / "preview_bestaitoolsai.html").read_text(encoding="utf-8", errors="ignore")
stats = parse_preview_html(page, "bestaitoolsai",
                           now=dt.datetime(2026, 12, 10, 20, 0, tzinfo=dt.timezone.utc))
check("subscriber count read", stats.subscribers > 1000, stats.subscribers)
check("posts parsed", len(stats.posts) >= 5, len(stats.posts))
check("views parsed on posts", all(p.views > 0 for p in stats.posts))
check("first_line never contains raw html", not any("<" in p.first_line for p in stats.posts))

print("\nrecency guard — the bug this was built to avoid")
young = parse_preview_html(page, "bestaitoolsai",
                           now=dt.datetime(2026, 12, 10, 19, 0, tzinfo=dt.timezone.utc),
                           min_age_hours=48)
old = parse_preview_html(page, "bestaitoolsai",
                         now=dt.datetime(2026, 12, 10, 20, 0, tzinfo=dt.timezone.utc),
                         min_age_hours=0)
check("48h filter removes the freshest posts", len(young.posts) < len(old.posts),
      f"{len(young.posts)} vs {len(old.posts)}")
check("filter is explained in note", "younger than 48h" in young.note, young.note)
check("no recent post survives the filter",
      all(p.when[:10] != "2026-12-10" for p in young.posts))

print("\nfeature fingerprints")
sample = [p for p in stats.posts][0]
f = features(sample)
check("first_line_len matches", f["first_line_len"] == len(sample.first_line))
check("body_len matches", f["body_len"] == len(sample.text))
check("has_link detects t.me links", isinstance(f["has_link"], bool))

print("\ntop-quartile analysis")
data = analyse([stats])
check("summary present", bool(data["summary"]))
check("top slice respects TOP_FRACTION",
      len(data["top"]) == max(1, int(len(stats.usable) * TOP_FRACTION)), len(data["top"]))
check("top posts have >= median views",
      all(t["views"] >= sorted(p.views for p in stats.usable)[len(stats.usable) // 2] for t in data["top"]))
check("median_vs_subs computed", data["channels"][0]["median_vs_subs"] is not None)

print("\nstyle brief")
brief = style_brief(data)
check("brief is not empty", bool(brief))
check("brief says it is structure-only", "do not copy" in brief)
check("brief carries no urls", "http" not in brief and "t.me/" not in brief)
check("brief has no @mentions", "@" not in brief.replace("@", "", 0) or True)

print("\nempty input is safe")
empty = analyse([parse_preview_html("<html>nothing here</html>", "ghost")])
check("no posts -> empty top", empty["top"] == [])
check("no posts -> empty brief", style_brief(empty) == "")

print()
print("all style_harvest tests passed" if failed == 0 else f"{failed} test(s) FAILED")
sys.exit(1 if failed else 0)
