#!/usr/bin/env bash
# =============================================================================
#  verify_repo.sh — is this clone ready to run the 24/7 cloud setup?
#
#  Usage:  cd ~/your-ai-radar && /path/to/verify_repo.sh
#          (or copy this file into the repo and run ./verify_repo.sh)
#
#  Read-only. Answers: did the workflow upload, is the built worker current,
#  is .env safe, and what exactly is left to do.
# =============================================================================
set -uo pipefail
GIT="git"; HAD_ERRORS=0
pass() { printf '  ✅ %s\n' "$1"; }
fail() { printf '  ❌ %s\n' "$1"; HAD_ERRORS=1; }
warn() { printf '  ⚠️  %s\n' "$1"; }
info() { printf '  ℹ️  %s\n' "$1"; }

if [ ! -d .git ]; then
    echo "❌ Run this from inside your git clone (no .git here)."
    exit 1
fi

echo "🔎 Repository check"
echo "──────────────────────────────────────────────"
REMOTE="$($GIT remote get-url origin 2>/dev/null || echo "")"
BRANCH="$($GIT rev-parse --abbrev-ref HEAD 2>/dev/null || echo "?")"
if [ -n "$REMOTE" ]; then pass "remote : $REMOTE"; else warn "no 'origin' remote configured"; fi
pass "branch : $BRANCH"
AHEAD="$($GIT rev-list --count @{u}..HEAD 2>/dev/null || echo "?")"
[ "$AHEAD" = "0" ] && pass "nothing unpushed" || warn "$AHEAD commit(s) not pushed yet"

echo ""
echo "1️⃣  CRITICAL — the workflow file"
echo "──────────────────────────────────────────────"
if [ -f .github/workflows/auto_radar.yml ]; then
    if $GIT ls-files --error-unmatch .github/workflows/auto_radar.yml >/dev/null 2>&1; then
        pass "tracked by git (Actions tab will show it)"
    else
        fail "exists locally but NOT tracked → git add -f .github/workflows/auto_radar.yml"
    fi
    grep -q 'cron:' .github/workflows/auto_radar.yml && pass "has a cron schedule" || fail "no cron line"
    grep -q 'contents: write' .github/workflows/auto_radar.yml && pass "can commit dedupe state" || warn "missing permissions: contents: write"
else
    fail "MISSING .github/workflows/auto_radar.yml → no automation at all"
    echo "       Create it: Actions tab → 'set up a workflow yourself' →"
    echo "       name it .github/workflows/auto_radar.yml → paste → commit"
fi

echo ""
echo "2️⃣  Engine 1 files"
echo "──────────────────────────────────────────────"
[ -f cloud_runner.py ] && pass "cloud_runner.py present" || fail "cloud_runner.py missing"
[ -f modules/content_engine.py ] && pass "modules/content_engine.py present" || fail "content engine missing"
[ -f modules/channel_resolver.py ] && pass "modules/channel_resolver.py present" || warn "old version (@username resolution missing)"
[ -f requirements.txt ] && pass "requirements.txt present" || fail "requirements.txt missing"

echo ""
echo "3️⃣  Engine 2 files"
echo "──────────────────────────────────────────────"
if [ -f cloudflare-worker/worker.js ]; then
    SIZE=$(wc -c < cloudflare-worker/worker.js)
    if [ "$SIZE" -gt 100000 ]; then
        pass "worker.js is the BUILT version ($((SIZE/1024)) KB — vault page inlined)"
    else
        warn "worker.js is only $((SIZE/1024)) KB → looks like the OLD version."
        echo "       Rebuild: python3 build_worker.py  (needs vault/index.html)"
    fi
else
    fail "cloudflare-worker/worker.js missing"
fi
[ -f vault/index.html ] && pass "vault/index.html present" || fail "vault page missing"
[ -f cloudflare-worker/wrangler.toml ] && info "wrangler.toml present (only used for CLI deploys)"
[ -f build_worker.py ] && pass "build_worker.py present (rebuilds the worker)" || warn "build_worker.py missing"

echo ""
echo "4️⃣  Secrets must NOT be in here"
echo "──────────────────────────────────────────────"
if [ -f .env ]; then
    if $GIT check-ignore -q .env; then
        warn ".env exists but is git-ignored (won't be pushed) — fine"
    else
        fail ".env exists and is NOT ignored → git rm --cached .env; add .env to .gitignore"
    fi
else
    pass "no .env in the repo (correct — secrets live in GitHub Settings)"
fi
if $GIT ls-files | grep -qx '.env'; then
    fail ".env is TRACKED by git → git rm --cached .env"
else
    pass ".env is not tracked"
fi
LEAK="$($GIT grep -IlE '[0-9]{8,10}:[A-Za-z0-9_-]{30,}' -- . 2>/dev/null | grep -v '^\.env' || true)"
[ -z "$LEAK" ] && pass "no bot tokens inside tracked files" || fail "token-shaped string in: $LEAK"
[ -f .gitignore ] && pass ".gitignore present" || warn ".gitignore missing (preflight.sh covers you, but add it)"

echo ""
echo "5️⃣  Vault page"
echo "──────────────────────────────────────────────"
if [ -f vault/index.html ]; then
    grep -q '__CHANNEL_URL__' vault/index.html \
        && pass "channel link is tokenised (Worker fills it in)" \
        || warn "vault has a hardcoded channel link (older build)"
    grep -q '__VAULT_HTML__' cloudflare-worker/worker.core.js 2>/dev/null \
        && info "worker.core.js source present (the marker the build needs)"
fi

echo ""
echo "──────────────────────────────────────────────"
if [ "$HAD_ERRORS" -eq 0 ]; then
    echo "🎯 Repo side looks READY."
    echo ""
    echo "The remaining work is NOT in the repo — it's settings:"
    echo "  1. GitHub → Settings → Secrets and variables → Actions"
    echo "     BOT_TOKEN · BOT_USERNAME=yourairadarbot"
    echo "     TARGET_CHANNEL_ID=-1005976225416 · TARGET_CHANNEL_USERNAME=@yourairadar"
    echo "  2. Actions tab → '24/7 Auto AI Repo Radar' → Run workflow"
    echo "  3. Cloudflare Worker → /health → then /setup-webhook?key=YOUR_SECRET"
else
    echo "🛑 Fix the ❌ items above, then re-run this script."
    exit 1
fi
