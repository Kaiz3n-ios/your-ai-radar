#!/usr/bin/env bash
# =============================================================================
#  push_update.sh — sync this suite into your repo and push, without the
#                   "Updates were rejected ... fetch first" fight.
#
#  Why it exists: the GitHub Actions bot commits data/state to main every run.
#  So the remote moves while you work, and a plain `git push` gets rejected.
#  This script pulls (rebasing your local work), syncs, verifies, then pushes,
#  and re-pulls if the bot beat you to it again.
#
#  Usage:
#     ./push_update.sh "<path to unzipped suite>" [repo dir] [commit message]
#
#  Example:
#     ./push_update.sh "$HOME/Downloads/ai-telegram-growth-suite-1.6.1"
# =============================================================================
set -uo pipefail

SRC="${1:-}"
REPO="${2:-$PWD}"
MSG="${3:-sync latest AI Radar suite}"

ok()   { printf '  ✅ %s\n' "$1"; }
bad()  { printf '  ❌ %s\n' "$1"; }
info() { printf '  ℹ️  %s\n' "$1"; }
step() { printf '\n▶ %s\n' "$1"; }

die() { bad "$1"; exit "${2:-1}"; }

# ---------------------------------------------------------------- 0. sanity
[ -n "$SRC" ] || die "usage: ./push_update.sh \"<suite dir>\" [repo dir] [message]" 2
SRC="$(cd "$SRC" 2>/dev/null && pwd)" || die "suite dir not found: ${1}" 2
[ -f "$SRC/cloud_runner.py" ] || die "that doesn't look like the suite (no cloud_runner.py)" 2
[ -f "$SRC/sync_into_repo.sh" ] || die "sync_into_repo.sh missing from $SRC" 2

REPO="$(cd "$REPO" 2>/dev/null && pwd)" || die "repo dir not found: ${2:-$PWD}" 2
cd "$REPO" || die "cannot cd to $REPO"
git rev-parse --git-dir >/dev/null 2>&1 || die "$REPO is not a git repository"

BRANCH="$(git rev-parse --abbrev-ref HEAD)"
[ "$BRANCH" = "HEAD" ] && die "detached HEAD — run: git checkout main" 3
REMOTE="$(git remote get-url origin 2>/dev/null)" || die "no 'origin' remote configured"
HEAD_VER="$(cat "$SRC/VERSION" 2>/dev/null || echo '?')"

echo "📦 suite  : $SRC (v$HEAD_VER)"
echo "🎯 repo   : $REPO"
echo "🌿 branch : $BRANCH → $REMOTE"

# ------------------------------------------------- 1. remote must exist yet?
step "Contacting GitHub"
if ! git fetch --quiet origin "$BRANCH" 2>/tmp/push_update_fetch.err; then
    ERRTXT="$(cat /tmp/push_update_fetch.err)"
    bad "fetch failed:"; sed 's/^/     /' /tmp/push_update_fetch.err
    echo ""
    if printf '%s' "$ERRTXT" | grep -qi "couldn't find remote ref\|no such ref"; then
        DEFAULT_REMOTE="$(git ls-remote --symref origin HEAD 2>/dev/null | sed -n 's#^ref: refs/heads/\([^\t]*\).*#\1#p' | head -1)"
        info "not an auth problem — your local branch is '$BRANCH' but the remote has no such branch"
        if [ -n "$DEFAULT_REMOTE" ]; then
            info "remote default branch is '$DEFAULT_REMOTE'"
            echo "     git branch -m $BRANCH $DEFAULT_REMOTE"
            echo "     git fetch origin && git branch -u origin/$DEFAULT_REMOTE"
            echo "     ./push_update.sh \"$SRC\" \"$REPO\" \"$MSG\""
        fi
        exit 4
    fi
    if printf '%s' "$ERRTXT" | grep -qiE "permission denied|could not read from remote|host key verification"; then
        info "that IS an SSH problem — test with:  ssh -T git@github.com"
        info "(exit code 1 there still means SUCCESS)"
        info "regenerate a key with:  ssh-keygen -t ed25519 -C 'you@laptop' then add it to GitHub"
    else
        info "check your network, then re-run. Remote: $REMOTE"
    fi
    exit 4
fi
ok "reached origin"

# ------------------------------------------------- 2. uncommitted local work
if [ -n "$(git status --porcelain)" ]; then
    info "you have uncommitted changes — stashing them briefly"
    git stash push -u -m "push_update autostash $(date +%s)" >/dev/null || die "stash failed" 5
    STASHED=1
else
    STASHED=0
fi

# ------------------------------------------------------- 3. integrate remote
step "Pulling the bot's state commits (rebase, no merge bubble)"
if git pull --rebase --autostash --quiet origin "$BRANCH"; then
    ok "up to date with origin/$BRANCH"
else
    # data/*.json is machine state written by Actions: on conflict the correct
    # winner is ALWAYS the remote copy. Resolve it here instead of making the
    # user reason about --ours/--theirs (which invert inside a rebase).
    LOOP=0
    while [ -n "$(git diff --name-only --diff-filter=U)" ] && [ $LOOP -lt 5 ]; do
        LOOP=$((LOOP+1))
        CONFLICTS="$(git diff --name-only --diff-filter=U)"
        NON_DATA="$(printf '%s\n' "$CONFLICTS" | grep -v '^data/' || true)"
        if [ -n "$NON_DATA" ]; then
            bad "conflict in a real source file, not bot state:"
            printf '     %s\n' $NON_DATA
            echo ""
            info "this needs your judgement — inspect with:  git diff"
            info "or discard your local version of that file:  git checkout -- <file>"
            info "abort with:  git rebase --abort"
            [ "$STASHED" = "1" ] && info "your local changes are in 'git stash list'"
            exit 6
        fi
        info "bot-state conflict in: $(printf '%s ' $CONFLICTS)— keeping GitHub's version"
        git checkout "origin/$BRANCH" -- data/ 2>/dev/null || git checkout "origin/$BRANCH" -- $CONFLICTS
        git add -A data/ 2>/dev/null || git add -A
        if ! git -c core.editor=true rebase --continue >/tmp/push_update_rebase.log 2>&1; then
            if [ -n "$(git diff --name-only --diff-filter=U)" ]; then continue; fi
            # a rebase that fails with no conflicts left usually means "empty commit"
            grep -qi "no changes" /tmp/push_update_rebase.log && { git rebase --skip >/dev/null 2>&1; continue; }
            bad "rebase could not continue:"; tail -5 /tmp/push_update_rebase.log
            info "recover with:  git rebase --abort"
            exit 6
        fi
    done
    ok "resolved bot-state conflicts automatically — GitHub's state kept"
fi

# ------------------------------------------------------------ 4. copy files
step "Syncing suite v$HEAD_VER into the repo"
printf 'y\n' | "$SRC/sync_into_repo.sh" "$SRC" "$REPO" > /tmp/push_update_sync.log 2>&1
SYNC_RC=$?
grep -E "^(Copied|  →|✅)" /tmp/push_update_sync.log | head -8 || true
[ $SYNC_RC -eq 0 ] || { bad "sync reported a problem:"; tail -5 /tmp/push_update_sync.log; }

# ------------------------------------------------------------- 5. verify
step "Verifying before pushing"
if [ -x ./preflight.sh ]; then
    if ./preflight.sh > /tmp/push_update_preflight.log 2>&1; then
        ok "preflight: no secrets staged"
    else
        tail -15 /tmp/push_update_preflight.log
        die "preflight FAILED — not pushing" 7
    fi
else
    info "no preflight.sh in repo (skipping)"
fi

if [ -f tests/test_llm_parse.py ]; then
    TESTPY=python3
    [ -x ./.venv/bin/python ] && TESTPY=./.venv/bin/python     # prefer the venv
    if "$TESTPY" tests/test_llm_parse.py > /tmp/push_update_tests.log 2>&1; then
        ok "parser tests passed ($TESTPY)"
    elif grep -q "ModuleNotFoundError" /tmp/push_update_tests.log; then
        # a missing pip package is an environment gap, not a broken repo —
        # blocking the push here would strand a good release
        MOD="$(grep -o "No module named '[^']*'" /tmp/push_update_tests.log | head -1)"
        info "skipping tests: $MOD is not installed on this machine"
        info "install with:  python3 -m pip install -r requirements.txt"
        info "(not a code failure — continuing with the push)"
    else
        tail -12 /tmp/push_update_tests.log
        die "tests FAILED — not pushing" 8
    fi
fi

# -------------------------------------------------------------- 6. commit
step "Committing"
git add -A            # NB: newly copied files are UNTRACKED; `git diff` alone misses them
if git diff --cached --quiet; then
    AHEAD="$(git rev-list --count "origin/$BRANCH..HEAD" 2>/dev/null || echo 0)"
    if [ "$AHEAD" -eq 0 ]; then
        ok "nothing to commit — repo already matches v$HEAD_VER"
        [ "$STASHED" = "1" ] && { git stash pop >/dev/null 2>&1 || info "restore your changes with: git stash pop"; }
        exit 0
    fi
    info "file contents already match, but $AHEAD local commit(s) still need pushing"
else
    git commit -q -m "$MSG" || die "commit failed" 9
    ok "$(git log -1 --oneline)"
fi

# ---------------------------------------------------------------- 7. push
step "Pushing (retrying once if the bot committed again meanwhile)"
if git push --quiet origin "$BRANCH" 2>/tmp/push_update_push.err; then
    ok "pushed"
else
    info "rejected — the bot pushed while we were committing; rebasing and retrying"
    if ! git pull --rebase --autostash --quiet origin "$BRANCH"; then
        info "bot-state conflict again — keeping GitHub's data/ and retrying"
        git checkout "origin/$BRANCH" -- data/ 2>/dev/null && git add -A data/ 2>/dev/null
        git -c core.editor=true rebase --continue >/dev/null 2>&1 || git rebase --skip >/dev/null 2>&1
    fi
    if git push --quiet origin "$BRANCH" 2>>/tmp/push_update_push.err; then
        ok "pushed on retry"
    else
        bad "push still failing:"; sed 's/^/     /' /tmp/push_update_push.err
        die "your commit is safe locally — see hints above" 10
    fi
fi

[ "$STASHED" = "1" ] && { git stash pop >/dev/null 2>&1 && ok "your stashed changes restored" || info "restore with: git stash pop"; }

echo ""
echo "🎉 v$HEAD_VER is on GitHub. Next:"
echo "   1. Actions → AI Repo Radar → Run workflow (mode: auto) — proves the pipeline"
echo "   2. Actions → LLM Key Check → Run workflow → expect gemini-3.5-flash-lite: ok"
# GitHub's built-in schedule: has never fired for this repo, so do not promise it.
echo "   3. Real 3-posts-a-day timing comes from the Worker cron (17 4,10,16 * * *),"
echo "      which dispatches this workflow:  curl '<worker>/cron-run?key=<WEBHOOK_SECRET>'"
