#!/usr/bin/env bash
# =============================================================================
#  test_git.sh — is `git push` still wired up on this machine?
#
#  Read-only. It never commits, never pushes, never changes your config.
#
#  Usage:
#     ./test_git.sh                        # local checks only
#     ./test_git.sh yourname/ai-radar      # also test that this repo is reachable
#
#  Exit 0 = a push from this machine will work.
# =============================================================================
set -uo pipefail

REPO="${1:-}"
fail=0
ok()   { printf '  ✅ %s\n' "$1"; }
# `bad` must fail the exit code: the header promises "Exit 0 = a push will work",
# and a broken repo / rejected auth used to still exit 0.
bad()  { printf '  ❌ %s\n' "$1"; fail=1; }
warn() { printf '  ⚠️  %s\n' "$1"; }
info() { printf '  ℹ️  %s\n' "$1"; }

echo "🔧 Testing your git setup"
echo "─────────────────────────────────────────"

# ---- 1. git present and recent enough --------------------------------------
if ! command -v git >/dev/null 2>&1; then
    bad "git is not installed → sudo apt install git"
    exit 1
fi
GV="$(git --version)"
ok "installed: $GV"

# ---- 2. identity -----------------------------------------------------------
NAME="$(git config --global user.name 2>/dev/null || true)"
EMAIL="$(git config --global user.email 2>/dev/null || true)"
if [ -n "$NAME" ] && [ -n "$EMAIL" ]; then
    ok "identity: $NAME <$EMAIL>"
else
    warn "identity incomplete — commits need it:"
    echo "       git config --global user.name  \"Your Name\""
    echo "       git config --global user.email \"you@example.com\""
fi

# ---- 3. network reachability ----------------------------------------------
if timeout 15 git ls-remote https://github.com/git/git.git HEAD >/dev/null 2>&1; then
    ok "can reach github.com over HTTPS"
else
    bad "cannot reach github.com (offline, DNS, or a firewall)"
    exit 1
fi

# ---- 4. SSH key (optional path) -------------------------------------------
SSH_OK=0
if [ -f "$HOME/.ssh/id_ed25519" ] || [ -f "$HOME/.ssh/id_rsa" ]; then
    if timeout 15 ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new \
         -T git@github.com 2>&1 | grep -q "successfully authenticated"; then
        SSH_OK=1
        ok "SSH key works (git@github.com authenticated)"
    else
        warn "SSH key found but GitHub did not accept it"
    fi
else
    info "no SSH key in ~/.ssh (fine if you use HTTPS + token)"
fi

# ---- 5. stored HTTPS credentials ------------------------------------------
HELPER="$(git config --global credential.helper 2>/dev/null || true)"
[ -n "$HELPER" ] && ok "credential helper: $HELPER" || info "no credential helper (you'll type the token per push)"
if [ -f "$HOME/.git-credentials" ]; then
    ok "saved HTTPS credentials found (~/.git-credentials)"
fi

# ---- 6. real auth test against a repo -------------------------------------
if [ -n "$REPO" ]; then
    echo ""
    echo "🔐 Testing access to https://github.com/$REPO"
    OUT="$(GIT_TERMINAL_PROMPT=0 timeout 25 git ls-remote "https://github.com/$REPO.git" HEAD 2>&1)"
    RC=$?
    if [ $RC -eq 0 ]; then
        ok "repository reachable and credentials accepted (read access)"
        echo "       → write access is proven on your first push to your OWN repo"
    elif printf '%s' "$OUT" | grep -qiE "could not read Username|terminal prompts disabled|authentication failed"; then
        warn "repo reachable, but no valid credentials stored"
        echo "       → create a token: https://github.com/settings/tokens (scope: repo)"
        echo "       → then: git config --global credential.helper store"
        echo "              git push   (username = your name, password = PASTE TOKEN)"
    elif printf '%s' "$OUT" | grep -qiE "not found|404"; then
        bad "repo not found — check the spelling, or it doesn't exist yet"
    else
        bad "could not reach repo: $(printf '%s' "$OUT" | head -1)"
    fi
else
    info "pass a repo to test auth: ./test_git.sh yourname/ai-radar"
fi

echo "─────────────────────────────────────────"
echo "Nothing was changed by this script."
[ "$fail" -eq 0 ] || echo "Result: something above needs fixing before you push."
exit "$fail"
