#!/usr/bin/env python3
"""
tests/test_build_consistency.py — the "Z" of the A-Z audit.

Everything here answers one question: *is the thing we ship the thing we
built, and does it agree with itself?* Version drift, stale artifacts,
secrets in packages and broken packaging all get caught here.

Run:  python3 tests/test_build_consistency.py
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = "ai-telegram-growth-suite"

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


def sh(cmd: list[str], cwd: Path | None = None, timeout: int = 300):
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None,
                          capture_output=True, text=True, timeout=timeout)


VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()

# --------------------------------------------------------------------------
section("1. VERSION is a sane release number")
check("VERSION is non-empty", bool(VERSION), VERSION)
check("VERSION starts with a digit (dpkg requirement)", bool(re.match(r"^[0-9]", VERSION)), VERSION)
check("VERSION looks like X.Y.Z", bool(re.match(r"^\d+\.\d+\.\d+$", VERSION)), VERSION)

# --------------------------------------------------------------------------
section("2. the Worker cannot lie about its build")
core = (ROOT / "cloudflare-worker" / "worker.core.js").read_text(encoding="utf-8")
built = (ROOT / "cloudflare-worker" / "worker.js").read_text(encoding="utf-8")


def build_const(src: str) -> str:
    m = re.search(r'const BUILD = "([^"]*)";', src)
    return m.group(1) if m else "<missing>"


check("worker.core.js BUILD == VERSION", build_const(core) == VERSION,
      f"{build_const(core)} vs {VERSION}")
check("worker.js BUILD == VERSION", build_const(built) == VERSION,
      f"{build_const(built)} vs {VERSION}")
check("worker.js has no leftover __VAULT_HTML__ marker", "__VAULT_HTML__" not in built)
check("worker.js inlines the vault page", 'id="vault' in built or "The Ultimate Free AI Vault" in built)
r = sh(["node", "--check", str(ROOT / "cloudflare-worker" / "worker.js")])
check("worker.js passes node --check", r.returncode == 0, r.stderr.strip()[:120])

# --------------------------------------------------------------------------
section("3. worker.js is not a stale artifact")
check("build_worker.py stamps BUILD from VERSION",
      "stamp_build" in (ROOT / "build_worker.py").read_text(encoding="utf-8"))
with tempfile.TemporaryDirectory() as td:
    # rebuild from the committed sources and compare byte-for-byte
    out = Path(td) / "worker.js"
    vault = (ROOT / "vault" / "index.html").read_text(encoding="utf-8")
    rebuilt = core.replace("__VAULT_HTML__", json.dumps(vault, ensure_ascii=False), 1)
    rebuilt = re.sub(r'const BUILD = "[^"]*";', f'const BUILD = "{VERSION}";', rebuilt, count=1)
    out.write_text(rebuilt, encoding="utf-8")
    check("committed worker.js == fresh rebuild (no stale build)",
          rebuilt == built,
          f"{len(rebuilt)} vs {len(built)} bytes")

# --------------------------------------------------------------------------
section("4. every shell script parses")
scripts = sorted(ROOT.glob("*.sh"))
check("found the shell scripts", len(scripts) >= 10, len(scripts))
for s in scripts:
    r = sh(["bash", "-n", str(s)])
    check(f"bash -n {s.name}", r.returncode == 0, r.stderr.strip()[:100])

# --------------------------------------------------------------------------
section("5. every python file compiles")
r = sh([sys.executable, "-m", "compileall", "-q", str(ROOT / "cloud_runner.py"),
        str(ROOT / "modules")], cwd=ROOT)
check("python compileall", r.returncode == 0, (r.stdout + r.stderr).strip()[:200])

# --------------------------------------------------------------------------
section("6. the workflow is dispatchable and digest-capable")
try:
    import yaml  # type: ignore
    wf_path = ROOT / ".github" / "workflows" / "auto_radar.yml"
    check("workflow file exists", wf_path.exists())
    wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
    triggers = wf.get(True, wf.get("on", {}))
    check("has workflow_dispatch", "workflow_dispatch" in triggers, list(triggers))
    modes = (triggers.get("workflow_dispatch") or {}).get("inputs", {}).get("mode", {})
    check("mode input accepts auto|digest",
          set(modes.get("options", [])) == {"auto", "digest"}, modes.get("options"))
    check("has a schedule", "schedule" in triggers)
    steps = wf["jobs"][list(wf["jobs"])[0]]["steps"]
    runs = "\n".join(s.get("run", "") for s in steps)
    check("workflow runs cloud_runner.py", "cloud_runner.py" in runs)
    check("workflow branches on the digest mode", "digest" in runs)
    check("no hard-coded token in the workflow",
          not re.search(r"[0-9]{8,}:AA[A-Za-z0-9_-]{20,}", json.dumps(wf)))

    # every workflow must parse, and none may demand a PAT
    wf_dir = ROOT / ".github" / "workflows"
    wf_files = sorted(wf_dir.glob("*.yml"))
    check("at least three workflows present", len(wf_files) >= 3, [f.name for f in wf_files])
    parsed = {}
    for f in wf_files:
        try:
            parsed[f.name] = yaml.safe_load(f.read_text(encoding="utf-8"))
            check(f"{f.name} parses", True)
        except Exception as exc:  # noqa: BLE001
            check(f"{f.name} parses", False, f"{type(exc).__name__}: {exc}")
    joined = "\n".join(f.read_text(encoding="utf-8") for f in wf_files)
    check("no workflow needs a PAT (built-in token only)",
          "secrets.PAT" not in joined and "secrets.GITHUB_DISPATCH_TOKEN" not in joined)
    used_actions = [str(step.get("uses"))
                    for wf_d in parsed.values()
                    for job in wf_d.get("jobs", {}).values()
                    for step in job.get("steps", []) if step.get("uses")]
    check("every action is pinned to a major version",
          all(re.fullmatch(r"[\w.-]+/[\w.-]+@v\d+", a) for a in used_actions), used_actions)

    diag = (wf_dir / "diagnose.yml").read_text(encoding="utf-8")
    for needle, label in [
        (".default_branch", "prints the default branch"),
        ("actions/workflows", "lists workflow states"),
        ("actions/permissions", "checks Actions are enabled"),
        ("run list", "counts runs by event type"),
        ("contents/.github/workflows?ref=", "verifies the file is on the default branch"),
        ("actions: read", "declares the permission it needs"),
    ]:
        check(f"diagnose.yml {label}", needle in diag)

    probe = (wf_dir / "cron_probe.yml").read_text(encoding="utf-8")
    probe_doc = yaml.safe_load(probe)
    probe_trig = probe_doc.get(True, probe_doc.get("on"))
    check("cron_probe has a schedule trigger", "schedule" in probe_trig)
    check("cron_probe runs often enough to answer within the hour",
          "*/15 * * * *" in probe, "wanted a 15-min probe, not a daily one")
    check("cron_probe can disable itself", "gh workflow disable cron_probe.yml" in probe)
    check("cron_probe is granted actions: write",
          (probe_doc.get("permissions") or {}).get("actions") == "write")
    check("cron_probe is cheap (timeout <= 3 min)",
          probe_doc["jobs"]["probe"]["timeout-minutes"] <= 3)

    diag2 = (wf_dir / "diagnose.yml").read_text(encoding="utf-8")
    check("diagnose explains that a 403 on Actions policy is expected",
          "not accessible by integration" in diag2 and "INCONCLUSIVE" in diag2)

    wf_src = (wf_dir / "auto_radar.yml").read_text(encoding="utf-8")
    check("auto_radar logs which trigger fired", "Trigger heartbeat" in wf_src)
    check("auto_radar reads github.event.schedule", "github.event.schedule" in wf_src)
except ImportError:
    check("PyYAML available", False, "pip install pyyaml")

# --------------------------------------------------------------------------
section("7. no secrets anywhere in the source tree")
SECRET_PATTERNS = [
    (r"\b[0-9]{8,12}:AA[A-Za-z0-9_-]{30,}", "telegram bot token"),
    (r"\bghp_[A-Za-z0-9]{30,}", "github PAT"),
    (r"\bgithub_pat_[A-Za-z0-9_]{30,}", "github fine-grained PAT"),
    (r"\bsk-[A-Za-z0-9]{30,}", "openai key"),
    (r"\bAIza[0-9A-Za-z_-]{35}", "google api key"),
]
scan_roots = [p for p in ROOT.iterdir()
              if p.is_file() and p.suffix in {".py", ".sh", ".md", ".js", ".yml", ".yaml", ".txt", ".json"}
              and p.name != "VERSION"]
scan_roots += [p for p in (ROOT / "modules").glob("*.py")]
scan_roots += [p for p in (ROOT / "cloudflare-worker").glob("*.js")]
scan_roots += [p for p in (ROOT / "tests").glob("*.py")]
scan_roots += [p for p in (ROOT / ".github" / "workflows").glob("*.yml")]
hits = []
for f in scan_roots:
    try:
        text = f.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    for pat, label in SECRET_PATTERNS:
        if re.search(pat, text):
            hits.append(f"{f.name}: {label}")
check(f"scanned {len(scan_roots)} files for 5 secret shapes", not hits, "; ".join(hits[:4]))

# The exact scanner preflight.sh uses. It must be clean across EVERY shipped file,
# including tests/*.mjs — a fake token in a test harness blocks a real push.
PREFLIGHT_PAT = re.compile(r"[0-9]{8,10}:[A-Za-z0-9_-]{30,}")
SKIP_DIRS = {".git", "__pycache__", "data", ".venv", "node_modules"}
SKIP_FILES = {".env"}
tokenish = []
for f in ROOT.rglob("*"):
    if not f.is_file() or f.name in SKIP_FILES or f.name.startswith(".env."):
        continue
    if SKIP_DIRS & set(f.parts):
        continue
    try:
        if len(f.read_bytes()) > 2_000_000:
            continue
        text = f.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    if PREFLIGHT_PAT.search(text):
        tokenish.append(str(f.relative_to(ROOT)))
check("no token-shaped strings anywhere (preflight's own scanner)", not tokenish, tokenish[:3])

r = sh(["bash", str(ROOT / "preflight.sh")], cwd=ROOT, timeout=300)
check("preflight.sh passes on the shipped tree (exit 0)", r.returncode == 0,
      (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else "")
check(".env is gitignored",
      ".env" in (ROOT / ".gitignore").read_text(encoding="utf-8"))
gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
check("runtime data is gitignored", re.search(r"^data/\*$", gi, re.M) is not None)
check("the dedupe state is re-included", "!data/seen_cloud.json" in gi)

# --------------------------------------------------------------------------
section("8. the .deb builds and is internally consistent")
if shutil.which("dpkg-deb"):
    with tempfile.TemporaryDirectory() as td:
        r = sh(["bash", str(ROOT / "build_deb.sh"), td], timeout=600)
        deb = Path(td) / f"{PKG}_{VERSION}_all.deb"
        check("build_deb.sh succeeded", r.returncode == 0, (r.stderr or r.stdout).strip()[-160:])
        check("deb filename carries the version", deb.exists(), deb.name)
        if deb.exists():
            f = sh(["dpkg-deb", "-f", str(deb), "Version"]).stdout.strip()
            check("deb control Version == VERSION", f == VERSION, f)
            arch = sh(["dpkg-deb", "-f", str(deb), "Architecture"]).stdout.strip()
            check("deb Architecture: all", arch == "all", arch)
            deps = sh(["dpkg-deb", "-f", str(deb), "Depends"]).stdout
            check("deb depends on python3", "python3" in deps, deps.strip()[:60])
            ctl = sh(["dpkg-deb", "--ctrl-tarfile", str(deb)])
            ctrl_names = subprocess.run(["tar", "-t"], input=ctl.stdout,
                                        capture_output=True, text=True).stdout
            check("ships a maintainer script set",
                  all(n in ctrl_names for n in ("postinst", "prerm", "postrm")))
            check("ships conffiles (upgrades keep user edits)", "conffiles" in ctrl_names)
            listing = sh(["dpkg-deb", "-c", str(deb)]).stdout
            paths = [ln.split()[-1] for ln in listing.splitlines() if ln.strip()]
            joined = "\n".join(paths)
            real_envs = [p for p in paths if p.endswith("/.env") or "/.env." in p
                         and not p.endswith(".env.example")]
            check("no real .env in the deb (template is fine)",
                  not real_envs, real_envs[:3])
            check("no .git in the deb", "/.git/" not in joined)
            check("no __pycache__ / .pyc in the deb", "pycache" not in joined and ".pyc" not in joined)
            check("no secrets db in the deb", not re.search(r"data/.*\.(db|sqlite|json)$", joined))
            for need in ("/opt/%s/main.py" % PKG, "/opt/%s/cloud_runner.py" % PKG,
                         "/opt/%s/VERSION" % PKG, "/usr/bin/airadar",
                         "/etc/init.d/airadar", "/etc/sv/airadar/run"):
                check(f"deb contains {need}", need in joined)
            check("no systemd unit anywhere", ".service" not in joined)
else:
    check("dpkg-deb available", False, "not installed")

# --------------------------------------------------------------------------
section("9. the .zip builds with a versioned top-level folder")
if shutil.which("zip") and shutil.which("unzip"):
    with tempfile.TemporaryDirectory() as td:
        r = sh(["bash", str(ROOT / "build_zip.sh"), td], timeout=600)
        zf = Path(td) / f"{PKG}_{VERSION}.zip"
        check("build_zip.sh succeeded", r.returncode == 0, (r.stderr or r.stdout).strip()[-160:])
        check("zip filename carries the version", zf.exists(), zf.name)
        if zf.exists():
            names = sh(["unzip", "-Z1", str(zf)]).stdout.splitlines()
            tops = {n.split("/")[0] for n in names if n}
            check("exactly one top-level folder", len(tops) == 1, tops)
            check("top-level folder is versioned",
                  tops == {f"{PKG}-{VERSION}"}, tops)
            check("no .env in the zip", not any(n.endswith("/.env") for n in names))
            check("no .git in the zip", not any("/.git/" in n for n in names))
            check("no __pycache__ in the zip", not any("pycache" in n for n in names))
            check("no .pyc in the zip", not any(n.endswith(".pyc") for n in names))
            base = f"{PKG}-{VERSION}/"
            for need in ("main.py", "cloud_runner.py", "VERSION", "DO_THIS_NOW.md",
                         "build_worker.py", "cloudflare-worker/worker.js",
                         ".github/workflows/auto_radar.yml", "tests/stress_python.py",
                         "tests/stress_worker.mjs"):
                check(f"zip contains {need}", base + need in names)
else:
    check("zip + unzip available", False, "not installed")

# --------------------------------------------------------------------------
section("10. docs agree with the code")
dt = (ROOT / "DO_THIS_NOW.md").read_text(encoding="utf-8")
check("DO_THIS_NOW mentions the current version", VERSION in dt, VERSION)
check("DO_THIS_NOW documents /cron-run", "/cron-run" in dt)
check("DO_THIS_NOW documents the cron trigger", "17 4,10,16 * * *" in dt)
check("no script promises a different cron than the workflow",
      not re.search(r"cron 0 4,10,16", "\n".join(
          f.read_text(encoding="utf-8", errors="ignore") for f in sorted(ROOT.glob("*.sh")))))
check("DO_THIS_NOW documents AIRADAR_CRON_ENABLED", "AIRADAR_CRON_ENABLED" in dt)
readme = (ROOT / "README.md").read_text(encoding="utf-8")
check("README is non-trivial", len(readme) > 2000, len(readme))

# --------------------------------------------------------------------------
section("11. push_update.sh fails safely and explains why")


def _repo(td: Path) -> Path:
    """A throwaway bare remote + clone on branch main."""
    bare = td / "remote.git"
    clone = td / "clone"
    sh(["git", "init", "-q", "--bare", str(bare)])
    sh(["git", "clone", "-q", str(bare), str(clone)])
    for cmd in (["config", "user.email", "t@t.t"], ["config", "user.name", "T"],
                ["checkout", "-q", "-b", "main"]):
        sh(["git", "-C", str(clone)] + cmd)
    (clone / "seed.txt").write_text("seed\n", encoding="utf-8")
    sh(["git", "-C", str(clone), "add", "."])
    sh(["git", "-C", str(clone), "commit", "-qm", "init"])
    sh(["git", "-C", str(clone), "push", "-q", "origin", "main"])
    return clone


def _push(clone: Path, msg: str):
    return sh(["bash", str(ROOT / "push_update.sh"), str(ROOT), str(clone), msg], timeout=300)


# A: a stale index.lock is cleared instead of blocking the push
with tempfile.TemporaryDirectory() as td:
    clone = _repo(Path(td))
    (clone / "seed.txt").write_text("dirty\n", encoding="utf-8")
    (clone / ".git" / "index.lock").write_text("", encoding="utf-8")
    r = _push(clone, "test stale lock")
    check("stale index.lock is removed and the push completes",
          r.returncode == 0 and "removed the stale lock" in r.stdout,
          (r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else "")

# D: the divergence that stranded the real repo — conflicts in files the SUITE ships
#    must auto-resolve, because the sync replaces them anyway.
with tempfile.TemporaryDirectory() as td:
    tdp = Path(td)
    clone = _repo(tdp)
    # someone else (another clone / another machine) moved origin on, touching the same files
    other = tdp / "other"
    sh(["git", "clone", "-q", str(tdp / "remote.git"), str(other)])
    for cmd in (["config", "user.email", "o@o.o"], ["config", "user.name", "O"],
                ["checkout", "-q", "main"]):
        sh(["git", "-C", str(other)] + cmd)
    (other / "VERSION").write_text("9.9.9\n", encoding="utf-8")
    (other / "DO_THIS_NOW.md").write_text("from elsewhere\n", encoding="utf-8")
    sh(["git", "-C", str(other), "add", "."])
    sh(["git", "-C", str(other), "commit", "-qm", "elsewhere"])
    sh(["git", "-C", str(other), "push", "-q", "origin", "main"])
    # and this clone has its own commit on those same files
    (clone / "VERSION").write_text("1.1.1\n", encoding="utf-8")
    (clone / "DO_THIS_NOW.md").write_text("local version\n", encoding="utf-8")
    sh(["git", "-C", str(clone), "add", "."])
    sh(["git", "-C", str(clone), "commit", "-qm", "local work"])
    r = _push(clone, "test suite-file divergence")
    out = r.stdout + r.stderr
    check("divergence in suite files -> push succeeds", r.returncode == 0,
          out.strip().splitlines()[-1][:90] if out.strip() else "")
    check("divergence -> says it kept GitHub's copy",
          "suite-managed file(s) conflicted" in out, out[-200:])
    check("divergence -> no rebase left in progress",
          "rebase in progress" not in sh(["git", "-C", str(clone), "status"]).stdout)
    check("divergence -> pushed VERSION is the suite's, not the conflicted one",
          sh(["git", "-C", str(clone), "show", "HEAD:VERSION"]).stdout.strip() == VERSION,
          sh(["git", "-C", str(clone), "show", "HEAD:VERSION"]).stdout.strip())

# E: a conflict in a file the suite does NOT ship still needs a human
with tempfile.TemporaryDirectory() as td:
    tdp = Path(td)
    clone = _repo(tdp)
    other = tdp / "other"
    sh(["git", "clone", "-q", str(tdp / "remote.git"), str(other)])
    for cmd in (["config", "user.email", "o@o.o"], ["config", "user.name", "O"],
                ["checkout", "-q", "main"]):
        sh(["git", "-C", str(other)] + cmd)
    (other / "my_notes.txt").write_text("theirs\n", encoding="utf-8")
    sh(["git", "-C", str(other), "add", "."])
    sh(["git", "-C", str(other), "commit", "-qm", "theirs"])
    sh(["git", "-C", str(other), "push", "-q", "origin", "main"])
    (clone / "my_notes.txt").write_text("mine\n", encoding="utf-8")
    sh(["git", "-C", str(clone), "add", "."])
    sh(["git", "-C", str(clone), "commit", "-qm", "mine"])
    r = _push(clone, "test foreign conflict")
    out = r.stdout + r.stderr
    check("conflict in a non-suite file -> exit 6", r.returncode == 6, r.returncode)
    check("conflict in a non-suite file -> names it", "my_notes.txt" in out)
    unmerged = sh(["git", "-C", str(clone), "diff", "--name-only", "--diff-filter=U"]).stdout
    check("conflict in a non-suite file -> leaves it unmerged for the human",
          "my_notes.txt" in unmerged, unmerged.strip())
    sh(["git", "-C", str(clone), "rebase", "--abort"])

# git_doctor.sh identifies each blocker and exits non-zero
with tempfile.TemporaryDirectory() as td:
    clone = _repo(Path(td))
    r = sh(["bash", str(ROOT / "git_doctor.sh"), str(clone)], timeout=120)
    check("git_doctor: clean repo -> exit 0", r.returncode == 0, r.returncode)
    (clone / ".git" / "index.lock").write_text("", encoding="utf-8")
    r = sh(["bash", str(ROOT / "git_doctor.sh"), str(clone)], timeout=120)
    check("git_doctor: stale lock -> exit 1 and names it",
          r.returncode == 1 and "index.lock" in r.stdout, r.returncode)
    (clone / ".git" / "index.lock").unlink()
    bad_f = clone / "noread.txt"
    bad_f.write_text("x", encoding="utf-8")
    bad_f.chmod(0o000)
    try:
        r = sh(["bash", str(ROOT / "git_doctor.sh"), str(clone)], timeout=120)
        check("git_doctor: unreadable file -> exit 1 and names it",
              r.returncode == 1 and "noread.txt" in r.stdout, r.returncode)
    finally:
        bad_f.chmod(0o644)
    check("git_doctor never mutates the repo",
          sh(["git", "-C", str(clone), "status", "--short"]).stdout.strip() == "?? noread.txt",
          sh(["git", "-C", str(clone), "status", "--short"]).stdout)

# F: a repo left mid-rebase from an interrupted run (the real-world stuck state).
#    Conflicts in suite-shipped files only -> the script aborts the stale rebase and pushes.
def _stuck_rebase(tdp: Path, conflicted: list[str]) -> Path:
    clone = _repo(tdp)
    other = tdp / "other"
    sh(["git", "clone", "-q", str(tdp / "remote.git"), str(other)])
    for cmd in (["config", "user.email", "o@o.o"], ["config", "user.name", "O"],
                ["checkout", "-q", "main"]):
        sh(["git", "-C", str(other)] + cmd)
    for f in conflicted:
        (other / f).write_text("theirs\n", encoding="utf-8")
    sh(["git", "-C", str(other), "add", "."])
    sh(["git", "-C", str(other), "commit", "-qm", "theirs"])
    sh(["git", "-C", str(other), "push", "-q", "origin", "main"])

    for f in conflicted:
        (clone / f).write_text("mine\n", encoding="utf-8")
    sh(["git", "-C", str(clone), "add", "."])
    sh(["git", "-C", str(clone), "commit", "-qm", "mine"])
    sh(["git", "-C", str(clone), "pull", "--rebase", "origin", "main"])   # fails, leaves rebase
    return clone


with tempfile.TemporaryDirectory() as td:
    clone = _stuck_rebase(Path(td), ["VERSION", "DO_THIS_NOW.md"])
    check("precondition: repo really is stuck mid-rebase",
          (clone / ".git" / "rebase-merge").exists() or (clone / ".git" / "rebase-apply").exists())
    r = _push(clone, "test stale rebase")
    out = r.stdout + r.stderr
    check("stale rebase -> aborted automatically", "aborted the stale rebase" in out, out[-160:])
    check("stale rebase -> push then succeeds", r.returncode == 0,
          out.strip().splitlines()[-1][:80] if out.strip() else "")
    check("stale rebase -> no rebase left behind",
          not (clone / ".git" / "rebase-merge").exists()
          and not (clone / ".git" / "rebase-apply").exists())
    check("stale rebase -> HEAD is back on a real branch",
          sh(["git", "-C", str(clone), "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip() == "main")

# F2: the *ghost* state — unmerged index entries with NO rebase/merge behind them.
# That is what `git rebase --quit` (or a killed run) leaves, and it is exactly what the
# real repo hit: "no rebase in progress", "no merge to abort", yet UU files and a dead stash.
def _ghost_conflict(tdp: Path, conflicted: list[str]) -> Path:
    clone = _stuck_rebase(tdp, conflicted)
    sh(["git", "-C", str(clone), "rebase", "--quit"])       # drop the operation, keep the mess
    return clone


with tempfile.TemporaryDirectory() as td:
    clone = _ghost_conflict(Path(td), ["VERSION", "DO_THIS_NOW.md"])
    unmerged = sh(["git", "-C", str(clone), "diff", "--name-only", "--diff-filter=U"]).stdout
    check("precondition: index is unmerged", "VERSION" in unmerged, unmerged.strip())
    check("precondition: no rebase to abort",
          not sh(["git", "-C", str(clone), "rebase", "--abort"]).returncode == 0)
    r = _push(clone, "test ghost conflict")
    out = r.stdout + r.stderr
    check("ghost conflicts -> healed", "leftover conflicts in the index" in out, out[-160:])
    check("ghost conflicts -> push succeeds", r.returncode == 0,
          out.strip().splitlines()[-1][:80] if out.strip() else "")
    check("ghost conflicts -> index is clean afterwards",
          sh(["git", "-C", str(clone), "diff", "--name-only", "--diff-filter=U"]).stdout.strip() == "")
    check("ghost conflicts -> ended on a real branch",
          sh(["git", "-C", str(clone), "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip() != "HEAD")

with tempfile.TemporaryDirectory() as td:
    clone = _ghost_conflict(Path(td), ["my_notes.txt"])
    r = _push(clone, "test ghost foreign")
    out = r.stdout + r.stderr
    check("ghost conflict in a non-suite file -> exit 5", r.returncode == 5, r.returncode)
    check("ghost conflict in a non-suite file -> names it", "my_notes.txt" in out)
    check("ghost conflict in a non-suite file -> untouched",
          "my_notes.txt" in sh(["git", "-C", str(clone), "diff", "--name-only",
                                "--diff-filter=U"]).stdout)

# doctor must name the ghost state too
with tempfile.TemporaryDirectory() as td:
    clone = _ghost_conflict(Path(td), ["VERSION"])
    r = sh(["bash", str(ROOT / "git_doctor.sh"), str(clone)], timeout=120)
    check("git_doctor: names leftover index conflicts with no operation",
          "NO rebase/merge to abort" in r.stdout, r.stdout[-160:])
    check("git_doctor: offers checkout HEAD as the fix",
          "git checkout HEAD --" in r.stdout)

# G: the same stuck state, but the conflict includes a file the suite does NOT ship
with tempfile.TemporaryDirectory() as td:
    clone = _stuck_rebase(Path(td), ["my_notes.txt"])
    r = _push(clone, "test stale rebase foreign")
    out = r.stdout + r.stderr
    check("stale rebase with foreign file -> exit 5", r.returncode == 5, r.returncode)
    check("stale rebase with foreign file -> names it", "my_notes.txt" in out)
    check("stale rebase with foreign file -> left untouched",
          (clone / ".git" / "rebase-merge").exists() or (clone / ".git" / "rebase-apply").exists())

# B: an unreadable file is named, and nothing is changed
with tempfile.TemporaryDirectory() as td:
    clone = _repo(Path(td))
    bad = clone / "unreadable.txt"
    bad.write_text("x\n", encoding="utf-8")
    bad.chmod(0o000)
    try:
        r = _push(clone, "test unreadable")
        out = r.stdout + r.stderr
        check("unreadable file -> exit 5", r.returncode == 5, r.returncode)
        check("unreadable file -> git's real error is shown",
              "Permission denied" in out, out.strip().splitlines()[-1][:80] if out.strip() else "")
        check("unreadable file -> says nothing was changed", "nothing was changed" in out)
        check("unreadable file -> repo still at the original commit",
              sh(["git", "-C", str(clone), "log", "--oneline", "-1"]).stdout.count("init") == 1)
        check("unreadable file -> repo was not pushed",
              sh(["git", "-C", str(clone), "status", "--short"]).stdout.strip() != "")
    finally:
        bad.chmod(0o644)

# C: an unfinished merge is refused with the right instructions
with tempfile.TemporaryDirectory() as td:
    clone = _repo(Path(td))
    (clone / "f.txt").write_text("base\n", encoding="utf-8")
    sh(["git", "-C", str(clone), "add", "."])
    sh(["git", "-C", str(clone), "commit", "-qm", "add f"])
    sh(["git", "-C", str(clone), "checkout", "-q", "-b", "side"])
    (clone / "f.txt").write_text("side\n", encoding="utf-8")
    sh(["git", "-C", str(clone), "commit", "-qam", "side"])
    sh(["git", "-C", str(clone), "checkout", "-q", "main"])
    (clone / "f.txt").write_text("main\n", encoding="utf-8")
    sh(["git", "-C", str(clone), "commit", "-qam", "main"])
    sh(["git", "-C", str(clone), "merge", "side"])          # conflicts, expected
    r = _push(clone, "test conflict")
    out = r.stdout + r.stderr
    check("unfinished merge -> exit 5", r.returncode == 5, r.returncode)
    check("unfinished merge -> names the conflicted file", "f.txt" in out)
    check("unfinished merge -> offers the fix commands for the operation it found",
          "merge --abort" in out and "--continue" in out
          and "checkout --ours" in out, out[-200:])
    check("unfinished merge -> conflict left intact for the human",
          "UU f.txt" in sh(["git", "-C", str(clone), "status", "--short"]).stdout)

# --------------------------------------------------------------------------
print("\n" + "=" * 60)
if failed:
    print(f"PASS {passed}/{passed + len(failed)}")
    print("FAILURES:")
    for f in failed:
        print("  ✗ " + f)
    sys.exit(1)
print(f"PASS {passed}/{passed} — build is self-consistent")
