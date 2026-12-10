#!/usr/bin/env bash
# =============================================================================
#  preflight.sh — run this right before `git push`.
#  Catches the two things that actually break these setups:
#    1. a real bot token ending up inside a committed file
#    2. the .github/workflows folder silently not being staged
# =============================================================================
set -uo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

fail=0
ok()   { printf '  ✅ %s\n' "$1"; }
bad()  { printf '  ❌ %s\n' "$1"; fail=1; }
warn() { printf '  ⚠️  %s\n' "$1"; }

echo "🔍 Pre-push safety check"
echo ""

# ---- 1. .env must exist and be ignored -------------------------------------
if [ -f .env ]; then
    if git check-ignore -q .env 2>/dev/null; then
        ok ".env exists and is git-ignored"
    elif [ -d .git ]; then
        bad ".env exists but is NOT ignored — add it to .gitignore before pushing!"
    else
        warn ".env exists (not a git repo yet — .gitignore will cover it)"
    fi
    perms=$(stat -c '%a' .env 2>/dev/null || echo "?")
    [ "$perms" = "600" ] || warn ".env permissions are $perms — consider: chmod 600 .env"
else
    warn "no .env yet (fine if you only push to GitHub and set Actions secrets)"
fi

# ---- 2. scan tracked / about-to-be-tracked files for token shapes ----------
echo ""
echo "Scanning for exposed credentials…"
pattern='[0-9]{8,10}:[A-Za-z0-9_-]{30,}'
if [ -d .git ]; then
    hits=$(git ls-files -z 2>/dev/null | xargs -0 grep -IlE "$pattern" 2>/dev/null | grep -v '^\.env' || true)
else
    hits=$(grep -rIlE "$pattern" . --exclude-dir=.git --exclude-dir=__pycache__ \
             --exclude-dir=.venv --exclude='.env' --exclude='.env.*' 2>/dev/null || true)
fi
if [ -n "$hits" ]; then
    bad "bot-token-shaped strings found in:"
    printf '       %s\n' $hits
    echo "       → remove them, or rotate the token in @BotFather (/revoke)"
else
    ok "no bot tokens in tracked files"
fi

# ---- 3. .env must not be staged --------------------------------------------
if [ -d .git ]; then
    if git diff --cached --name-only 2>/dev/null | grep -qE '(^|/)\.env$'; then
        bad ".env is STAGED for commit — run: git rm --cached .env"
    else
        ok ".env is not staged"
    fi
fi

# ---- 4. workflow file present ---------------------------------------------
echo ""
if [ -f .github/workflows/auto_radar.yml ]; then
    ok ".github/workflows/auto_radar.yml present"
    if [ -d .git ] && ! git ls-files --error-unmatch .github/workflows/auto_radar.yml >/dev/null 2>&1; then
        warn "workflow file is NOT tracked yet — run: git add -f .github/workflows/auto_radar.yml"
    fi
else
    bad "workflow file missing — 24/7 cloud posting won't work"
fi

# ---- 5. python syntax ------------------------------------------------------
echo ""
if python3 -m compileall -q . >/dev/null 2>&1; then
    ok "all Python files compile"
else
    warn "some Python files failed to compile (check output of: python3 -m compileall .)"
fi

# ---- 6. junk that shouldn't be pushed --------------------------------------
if [ -d __pycache__ ] || [ -d .venv ] || [ -e data/growth_suite.db ]; then
    warn "local junk present (__pycache__/.venv/data) — .gitignore covers it; verify with: git status --short"
fi

echo ""
if [ "$fail" -eq 0 ]; then
    echo "🚀 All clear — safe to push."
    echo "   git add -A && git commit -m \"update\" && git push"
else
    echo "🛑 Fix the ❌ items above, then rerun: ./preflight.sh"
    exit 1
fi
