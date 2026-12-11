#!/usr/bin/env bash
# =============================================================================
#  git_doctor.sh — read-only diagnosis for "stash failed" / "could not write index"
#
#  Usage:
#     ./git_doctor.sh                 # diagnose the repo in the current directory
#     ./git_doctor.sh ~/your-ai-radar # diagnose a specific clone
#
#  It changes NOTHING: no stash, no commit, no fetch. It only looks.
#  Exit 0 = nothing blocking, 1 = something needs fixing (printed at the end).
# =============================================================================
set -uo pipefail

REPO="${1:-$PWD}"
REPO="$(cd "$REPO" 2>/dev/null && pwd)" || { echo "❌ not a directory: ${1:-$PWD}"; exit 1; }
fail=0
ok()   { printf '  ✅ %s\n' "$1"; }
bad()  { printf '  ❌ %s\n' "$1"; fail=1; }
warn() { printf '  ⚠️  %s\n' "$1"; }
info() { printf '  ℹ️  %s\n' "$1"; }

echo "🩺 git doctor — $REPO"
echo "─────────────────────────────────────────────"

if [ ! -d "$REPO/.git" ]; then
    bad "$REPO is not a git repository"
    echo "─────────────────────────────────────────────"
    exit 1
fi

# ---- 0. can git even see the repo? (dubious ownership) ----------------------
if ! OUT="$(git -C "$REPO" rev-parse --show-toplevel 2>&1)"; then
    bad "git refuses to work in this repo:"
    printf '       %s\n' "$OUT"
    if printf '%s' "$OUT" | grep -qi "dubious ownership"; then
        info "fix: git config --global --add safe.directory \"$REPO\""
    fi
    echo "─────────────────────────────────────────────"
    exit 1
fi
ok "git can read the repository"

# ---- 1. what is actually dirty -------------------------------------------------
DIRTY="$(git -C "$REPO" status --porcelain 2>/dev/null || true)"
if [ -z "$DIRTY" ]; then
    ok "working tree is clean (stash would not even be needed)"
else
    COUNT="$(printf '%s\n' "$DIRTY" | wc -l | tr -d ' ')"
    info "$COUNT uncommitted entr(y/ies):"
    printf '%s\n' "$DIRTY" | head -15 | sed 's/^/       /'
    [ "$COUNT" -gt 15 ] && info "… and $((COUNT - 15)) more"
fi

# ---- 2. lock files -------------------------------------------------------------
LOCKS="$(find "$REPO/.git" -maxdepth 2 -name '*.lock' 2>/dev/null || true)"
if [ -n "$LOCKS" ]; then
    bad "lock file(s) present — git cannot write the index while these exist:"
    printf '%s\n' "$LOCKS" | sed 's/^/       /'
    if command -v pgrep >/dev/null 2>&1 && pgrep -x git >/dev/null 2>&1; then
        info "a git process IS running — wait for it, do not delete anything"
    else
        info "no git process is running, so these are stale. Remove them with:"
        printf '       rm -f %s\n' "$LOCKS"
    fi
else
    ok "no lock files"
fi

# ---- 3. unfinished merge / rebase / cherry-pick --------------------------------
UNMERGED="$(git -C "$REPO" diff --name-only --diff-filter=U 2>/dev/null || true)"
IN_PROGRESS=""
[ -d "$REPO/.git/rebase-merge" ] && IN_PROGRESS="rebase"
[ -d "$REPO/.git/rebase-apply" ] && IN_PROGRESS="rebase/am"
[ -f "$REPO/.git/MERGE_HEAD" ] && IN_PROGRESS="merge"
[ -f "$REPO/.git/CHERRY_PICK_HEAD" ] && IN_PROGRESS="cherry-pick"
if [ -n "$IN_PROGRESS" ]; then
    bad "an operation is unfinished ($IN_PROGRESS) — git will not stash over it"
    [ -n "$UNMERGED" ] && printf '%s\n' "$UNMERGED" | sed 's/^/       /'
    info "finish or abandon it, then re-run:"
    echo "       git status"
    echo "       git $IN_PROGRESS --continue    # or: git $IN_PROGRESS --abort"
elif [ -n "$UNMERGED" ]; then
    # No rebase/merge directory, yet files are unmerged: `git rebase --quit` or a killed
    # process leaves exactly this. Nothing can be aborted — the index has to be healed.
    bad "unresolved conflicts in the index, but NO rebase/merge to abort (left by a quit or killed run):"
    printf '%s\n' "$UNMERGED" | sed 's/^/       /'
    info "there is nothing to abort. Keep the last committed version of each file:"
    printf '       git checkout HEAD -- %s\n' $UNMERGED
    info "(git rebase --abort / git merge --abort will only say 'no rebase in progress' here)"
else
    ok "no unfinished merge/rebase"
fi

# ---- 3b. detached HEAD --------------------------------------------------------
HEAD_REF="$(git -C "$REPO" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"
if [ "$HEAD_REF" = "HEAD" ]; then
    warn "HEAD is detached (a quit or aborted rebase leaves it that way)"
    info "your commits are safe; pick the branch and switch back:"
    echo "       git branch -a"
    echo "       git checkout main"
else
    ok "on branch '$HEAD_REF'"
fi

# ---- 4. files git cannot read --------------------------------------------------
UNREADABLE="$(find "$REPO" -path "$REPO/.git" -prune -o ! -perm -004 -type f -print 2>/dev/null | head -20)"
if [ -n "$UNREADABLE" ]; then
    bad "file(s) your user cannot read — \`git stash -u\` fails on the first one:"
    printf '%s\n' "$UNREADABLE" | sed 's/^/       /'
    info "fix: chmod +r <file>   (or delete it if it is junk)"
else
    ok "every file is readable"
fi

# ---- 5. repo writability / disk space -----------------------------------------
if [ -w "$REPO/.git" ]; then ok ".git is writable"; else bad ".git is NOT writable — chown/chmod it"; fi
AVAIL="$(df -Pk "$REPO" 2>/dev/null | awk 'NR==2 {print $4}')"
if [ -n "${AVAIL:-}" ] && [ "$AVAIL" -lt 20480 ]; then
    bad "only $((AVAIL / 1024)) MB free — git needs space to write the index"
else
    ok "disk space fine"
fi

# ---- 6. leftovers from previous runs -------------------------------------------
STASHES="$(git -C "$REPO" stash list 2>/dev/null | wc -l | tr -d ' ')"
if [ "$STASHES" -gt 0 ]; then
    warn "$STASHES stash entr(y/ies) from earlier runs:"
    git -C "$REPO" stash list | head -5 | sed 's/^/       /'
    info "restore with: git stash pop   (or inspect: git stash show -p)"
else
    ok "no leftover stashes"
fi

echo "─────────────────────────────────────────────"
if [ "$fail" -eq 0 ]; then
    echo "🚀 Nothing blocking. A stash will work — re-run ./push_update.sh"
else
    echo "🛑 Fix the ❌ items above, then re-run ./push_update.sh"
fi
exit "$fail"
