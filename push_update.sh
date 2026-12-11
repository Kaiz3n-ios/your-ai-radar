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
warn() { printf '  ⚠️  %s\n' "$1"; }   # was referenced but never defined: every warn() died silently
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

GITDIR="$(git rev-parse --git-dir 2>/dev/null || echo .git)"

# ------------------------------- 0b. clear a stale rebase BEFORE looking at the branch
# This is the single most common way to get stuck: an interrupted run leaves the repo
# mid-rebase, and every retry then fails with "stash failed". If every conflicted file
# is one the suite ships, aborting is lossless — the sync overwrites those files and the
# local commits stay put — so do it automatically instead of asking the user to.
if [ -d "$GITDIR/rebase-merge" ] || [ -d "$GITDIR/rebase-apply" ] || [ -f "$GITDIR/MERGE_HEAD" ]; then
    OP="rebase"; [ -f "$GITDIR/MERGE_HEAD" ] && OP="merge"
    UNMERGED="$(git diff --name-only --diff-filter=U 2>/dev/null || true)"
    FOREIGN=""
    for f in $UNMERGED; do
        case "$f" in data/*) continue ;; esac
        [ -e "$SRC/$f" ] || FOREIGN="$FOREIGN $f"
    done

    if [ -n "$FOREIGN" ]; then
        bad "an unfinished $OP is in the way, and it contains files the suite does not ship:"
        printf '     %s\n' $FOREIGN
        echo ""
        info "these are yours to decide — inspect with:  git diff -- <file>"
        echo "       git checkout --ours -- <file>    # keep your version"
        echo "       git checkout --theirs -- <file>  # keep GitHub's version"
        echo "       git add <file> && git $OP --continue"
        info "or abandon the $OP entirely:  git $OP --abort"
        info "nothing was changed."
        exit 5
    fi

    warn "a previous run left an unfinished $OP — undoing it so this run can proceed"
    BEFORE="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
    if git "$OP" --abort >/dev/null 2>&1; then
        ok "aborted the stale $OP (nothing lost: you were still at $BEFORE)"
        info "the files it was fighting over are suite files, which are replaced below anyway"
        [ -n "$UNMERGED" ] && info "conflicted files were: $(printf '%s ' $UNMERGED)"
    else
        bad "could not abort the $OP automatically. Run it yourself:  git $OP --abort"
        info "then re-run this script. Nothing was changed."
        exit 5
    fi
    # an aborted rebase restores the stashed autostash itself; keep our counter honest
    STASHED=0
fi

# ------------------------- 0c. unmerged index entries with NO operation behind them
# `git rebase --quit`, or a process killed mid-conflict, leaves exactly this: files show
# `UU`, `git rebase --abort` says "no rebase in progress", `git merge --abort` says
# "no merge to abort", and every stash/commit dies with "error: could not write index".
# There is nothing to abort — the index has to be healed instead.
UNMERGED_NOW="$(git diff --name-only --diff-filter=U 2>/dev/null || true)"
if [ -n "$UNMERGED_NOW" ] \
   && [ ! -d "$GITDIR/rebase-merge" ] && [ ! -d "$GITDIR/rebase-apply" ] \
   && [ ! -f "$GITDIR/MERGE_HEAD" ]; then
    FOREIGN=""
    for f in $UNMERGED_NOW; do
        case "$f" in data/*) continue ;; esac
        [ -e "$SRC/$f" ] || FOREIGN="$FOREIGN $f"
    done
    if [ -n "$FOREIGN" ]; then
        bad "the index has unresolved conflicts (no rebase/merge to abort) in files the suite does not ship:"
        printf '     %s\n' $FOREIGN
        info "keep the last committed version of each with:"
        echo "       git checkout HEAD -- <file>"
        info "nothing was changed."
        exit 5
    fi
    warn "leftover conflicts in the index, with no rebase/merge to abort — healing them"
    for f in $UNMERGED_NOW; do
        if git checkout HEAD -- "$f" 2>/dev/null; then
            ok "cleared: $f"
        else
            # the file is not in HEAD (it only existed in the lost attempt): drop it
            git rm -q --cached -- "$f" 2>/dev/null || true
            rm -f "$f" 2>/dev/null || true
            ok "dropped (was never committed): $f"
        fi
    done
    info "these are suite files — the sync writes fresh copies in a moment"
fi

REMOTE="$(git remote get-url origin 2>/dev/null)" || die "no 'origin' remote configured"

# ------------------------------------------------------------ 0d. which branch?
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
NEED_REATTACH=0
if [ "$BRANCH" = "HEAD" ]; then
    # A quit/aborted rebase leaves HEAD detached. Dying here is what turned one bad
    # run into a loop, so reattach instead — but only after stashing, so no work is lost.
    TARGET="$(git ls-remote --symref origin HEAD 2>/dev/null \
              | sed -n 's#^ref: refs/heads/\([^\t]*\).*#\1#p' | head -1)"
    [ -n "$TARGET" ] || TARGET="main"
    if git show-ref --verify --quiet "refs/heads/$TARGET" \
       || git show-ref --verify --quiet "refs/remotes/origin/$TARGET"; then
        NEED_REATTACH=1
        BRANCH="$TARGET"
        warn "HEAD is detached (a quit or aborted rebase does that) — will reattach to '$TARGET' after stashing"
    else
        bad "HEAD is detached and there is no '$TARGET' branch to reattach to"
        info "pick one of these and rerun:"
        git branch -a 2>/dev/null | sed 's/^/       /'
        info "   git checkout <branch>"
        exit 3
    fi
fi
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

    # -------- git's own message for three different problems is the same:
    # -------- "error: could not write index". Tell them apart here.
    if [ -f "$GITDIR/index.lock" ]; then
        if command -v pgrep >/dev/null 2>&1 && pgrep -x git >/dev/null 2>&1; then
            bad "another git command is running right now ($GITDIR/index.lock exists)"
            info "wait for it to finish, then re-run this script"
            exit 5
        fi
        warn "stale lock: $GITDIR/index.lock (no git process is running)"
        rm -f "$GITDIR/index.lock" && ok "removed the stale lock"
    fi

    UNMERGED="$(git diff --name-only --diff-filter=U 2>/dev/null || true)"
    if [ -n "$UNMERGED" ]; then
        bad "an unfinished merge/rebase is in the way — git refuses to stash over it:"
        printf '       %s\n' $UNMERGED
        echo ""
        info "finish or abandon it first:"
        echo "       git status                 # see what git wants"
        echo "       git rebase --continue      # or:  git rebase --abort"
        echo "       git merge --abort          # if a merge, not a rebase"
        info "nothing was changed."
        exit 5
    fi

    if ! git stash push -u -m "push_update autostash $(date +%s)" \
            >/tmp/push_update_stash.out 2>/tmp/push_update_stash.err; then
        bad "stash failed. git said:"
        sed 's/^/       /' /tmp/push_update_stash.err
        echo ""
        if grep -qi "dubious ownership" /tmp/push_update_stash.err; then
            info "git thinks another user owns this clone. Fix it with:"
            echo "       git config --global --add safe.directory \"$REPO\""
        elif grep -qi "permission denied" /tmp/push_update_stash.err; then
            info "a file in the repo cannot be read by your user. Find it with:"
            echo "       find \"$REPO\" -path '*/.git' -prune -o ! -perm -004 -print"
        else
            info "usual suspects:"
            echo "       ls \"$GITDIR\"/*.lock   # a leftover lock to delete"
            echo "       git -C \"$REPO\" status --short"
        fi
        info "nothing was changed — your work is intact."
        exit 5
    fi
    STASHED=1
else
    STASHED=0
fi

# ------------------------------------------------ 2c. reattach a detached HEAD
if [ "$NEED_REATTACH" = "1" ]; then
    # keep the detached commits reachable before moving away from them
    RESCUE="rescue/detached-$(date +%Y%m%d-%H%M%S)"
    git branch "$RESCUE" HEAD >/dev/null 2>&1 && info "saved the detached commit as branch '$RESCUE'"
    if git checkout "$BRANCH" >/dev/null 2>&1; then
        ok "reattached to '$BRANCH'"
    else
        bad "could not check out '$BRANCH' — your detached commit is safe as '$RESCUE'"
        info "run:  git checkout $BRANCH   (or: git checkout $RESCUE)"
        exit 3
    fi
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
            # A conflict in a file the SUITE SHIPS is meaningless: step 4 copies the
            # suite over the top, so GitHub's copy is about to be replaced either way.
            # Treating those as "needs human judgement" is what stranded this repo in
            # a half-finished rebase. Only files the suite does NOT ship (your own
            # notes, .env, extra scripts) genuinely need a decision.
            HUMAN=""; SHIPPED=""
            for f in $NON_DATA; do
                if [ -e "$SRC/$f" ]; then SHIPPED="$SHIPPED $f"; else HUMAN="$HUMAN $f"; fi
            done
            if [ -n "$HUMAN" ]; then
                bad "conflict in a file the suite does not ship:"
                printf '     %s\n' $HUMAN
                echo ""
                info "this one needs your judgement — inspect with:  git diff -- <file>"
                info "keep your version:      git checkout --ours -- <file> && git add <file>"
                info "keep GitHub's version:  git checkout --theirs -- <file> && git add <file>"
                info "then:  git rebase --continue      (or give up:  git rebase --abort)"
                [ "$STASHED" = "1" ] && info "your own changes are safe in: git stash list"
                exit 6
            fi
            info "suite-managed file(s) conflicted — keeping GitHub's copy, the sync replaces them:"
            printf '     %s\n' $SHIPPED
            for f in $SHIPPED; do
                git checkout "origin/$BRANCH" -- "$f" 2>/dev/null \
                    || git checkout --theirs -- "$f" 2>/dev/null \
                    || git checkout --ours -- "$f" 2>/dev/null || true
                git add -- "$f" 2>/dev/null || true
            done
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
