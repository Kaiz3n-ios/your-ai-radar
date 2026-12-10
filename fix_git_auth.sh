#!/usr/bin/env bash
# =============================================================================
#  fix_git_auth.sh — diagnose + repair GitHub auth for a PRIVATE repo clone
#
#  Usage:  ./fix_git_auth.sh Kaiz3n-ios/your-ai-radar
#
#  Read-only until you explicitly say yes. It NEVER asks for, prints or stores
#  your token itself — it only tells you the exact command to run.
# =============================================================================
set -uo pipefail
REPO="${1:-}"
USER_FALLBACK=""

ok()   { printf '  ✅ %s\n' "$1"; }
bad()  { printf '  ❌ %s\n' "$1"; }
warn() { printf '  ⚠️  %s\n' "$1"; }
info() { printf '  ℹ️  %s\n' "$1"; }

echo "🔑 GitHub auth check${REPO:+ for $REPO}"
echo "──────────────────────────────────────────────"

# ---- 1. SSH: is there a key GitHub accepts? --------------------------------
SSH_OK=0
if [ -f "$HOME/.ssh/id_ed25519" ] || [ -f "$HOME/.ssh/id_rsa" ] || [ -f "$HOME/.ssh/id_ecdsa" ]; then
    info "SSH key found in ~/.ssh — testing…"
    OUT="$(timeout 15 ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -T git@github.com 2>&1 || true)"
    if printf '%s' "$OUT" | grep -q "successfully authenticated"; then
        SSH_OK=1
        ok "SSH works: $(printf '%s' "$OUT" | head -1)"
    else
        warn "SSH key present but GitHub rejected it: $(printf '%s' "$OUT" | head -1)"
    fi
else
    info "no SSH key in ~/.ssh"
fi

# ---- 2. HTTPS credentials --------------------------------------------------
echo ""
HELPER="$(git config --global credential.helper 2>/dev/null || true)"
[ -n "$HELPER" ] && info "credential.helper = $HELPER" || info "no credential.helper configured"

HAS_CREDS=0
if [ -f "$HOME/.git-credentials" ]; then
    HAS_CREDS=1
    N="$(wc -l < "$HOME/.git-credentials")"
    HOSTS="$(sed -E 's#^[a-z]+://([^/:@]+).*#\1#' "$HOME/.git-credentials" | sort -u | tr '\n' ' ')"
    info "~/.git-credentials holds $N entr(ies) for: $HOSTS"
    warn "if a stored token was revoked, git fails with 'Invalid username or token'"
fi
[ -n "${GITHUB_TOKEN:-}" ] && info "GITHUB_TOKEN is set in this shell"

# ---- 3. what a clone would do right now ------------------------------------
echo ""
if [ -n "$REPO" ]; then
    info "testing access to https://github.com/$REPO …"
    OUT2="$(GIT_TERMINAL_PROMPT=0 timeout 25 git ls-remote "https://github.com/$REPO.git" HEAD 2>&1 || true)"
    if printf '%s' "$OUT2" | grep -qE '^[0-9a-f]{40}'; then
        ok "HTTPS credentials already work — just clone normally"
    elif printf '%s' "$OUT2" | grep -qiE "invalid username or token|authentication failed|could not read Username|terminal prompts disabled"; then
        bad "HTTPS credentials are missing or stale (this is your error)"
    elif printf '%s' "$OUT2" | grep -qiE "not found|404"; then
        bad "repo not found, or your token can't see it (private repos need the 'repo' scope)"
    else
        bad "unexpected: $(printf '%s' "$OUT2" | head -1)"
    fi
fi

# ---- 4. offer the fix ------------------------------------------------------
echo ""
echo "──────────────────────────────────────────────"
if [ "$SSH_OK" -eq 1 ] && [ -n "$REPO" ]; then
    echo "🎯 Fastest path — SSH already works, clone over SSH:"
    echo ""
    echo "   cd ~"
    echo "   git clone git@github.com:$REPO.git your-ai-radar"
    echo "   cd your-ai-radar && git remote -v"
    exit 0
fi

echo "Path A — clear the stale credential, then paste a fresh token (2 min)"
echo ""
echo "   1. Clear what is broken now:"
echo "        git config --global --unset credential.helper"
echo "        rm -f ~/.git-credentials"
echo ""
echo "   2. Make a token:  https://github.com/settings/tokens"
echo "        → Tokens (classic) → Generate new token (classic)"
echo "        → Scope: ✅ repo        → copy the ghp_… string"
echo ""
echo "   3. Clone and paste it when asked:"
echo "        git config --global credential.helper store"
echo "        cd ~"
echo "        git clone https://github.com/${REPO:-USER/REPO}.git your-ai-radar"
echo "        # Username: ${REPO%%/*}      Password: <paste the ghp_… token>"
echo ""
echo "Path B — no terminal auth at all: edit 3 files in the browser"
echo ""
echo "   github.com/${REPO:-USER/REPO} → open each file → pencil → paste → commit:"
echo "     .github/workflows/auto_radar.yml   (create via 'Add file')"
echo "     cloud_runner.py"
echo "     modules/content_engine.py"
echo ""
echo "   That is the whole Phase-2 upgrade; the rest of the repo is unchanged."
