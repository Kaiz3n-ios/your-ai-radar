#!/usr/bin/env bash
# =============================================================================
#  build_deb.sh — build ai-telegram-growth-suite_<version>_all.deb
#
#  Ships, on top of /opt/ai-telegram-growth-suite:
#    /usr/bin/airadar              one command, works under SysVinit AND runit
#    /etc/init.d/airadar           SysVinit service (antiX/Debian default)
#    /etc/sv/airadar/{run,finish}  runit service + svlogd logging
#    /etc/default/airadar          AIRADAR_HOME / AIRADAR_USER overrides
#
#  No systemd anywhere. Building needs only dpkg-deb.
#  Usage:  ./build_deb.sh [output-dir]
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="$(cat "$ROOT/VERSION" 2>/dev/null || true)"
[ -n "$VERSION" ] || { echo "❌ $ROOT/VERSION is missing or empty"; exit 1; }
case "$VERSION" in [0-9]*) : ;; *) echo "❌ VERSION must start with a digit (got '$VERSION')"; exit 1 ;; esac
OUT="${1:-$(dirname "$ROOT")}"
mkdir -p "$OUT" || { echo "❌ cannot create output dir $OUT"; exit 1; }
PKG="ai-telegram-growth-suite"
BUILDTMP="$(mktemp -d)"
STAGE="$BUILDTMP/$PKG-$VERSION"
trap 'rm -rf "$BUILDTMP"' EXIT

echo "🔨 building $PKG $VERSION"
mkdir -p "$STAGE/DEBIAN" "$STAGE/usr/bin" "$STAGE/etc/init.d" \
         "$STAGE/etc/sv/airadar/log" "$STAGE/etc/default" \
         "$STAGE/usr/share/doc/$PKG" "$STAGE/opt/$PKG"

# ---------------------------------------------------------------- app payload
# copy everything except runtime/secret/noise
rsync -a --exclude '__pycache__' --exclude '*.pyc' --exclude 'data/' \
         --exclude '.env' --exclude '.venv' --exclude '.git' \
         "$ROOT"/ "$STAGE/opt/$PKG"/ 2>/dev/null || {
    tar -C "$ROOT" -cf - --exclude='__pycache__' --exclude='*.pyc' --exclude='data' \
        --exclude='.env' --exclude='.venv' --exclude='.git' . | tar -C "$STAGE/opt/$PKG" -xf -
}
chmod +x "$STAGE/opt/$PKG"/*.sh 2>/dev/null || true
mkdir -p "$STAGE/opt/$PKG/data"
cp "$ROOT/DO_THIS_NOW.md" "$STAGE/usr/share/doc/$PKG/" 2>/dev/null || true
[ -f "$ROOT/README.md" ] && cp "$ROOT/README.md" "$STAGE/usr/share/doc/$PKG/" || true

# ------------------------------------------------------------------ /etc/default
cat > "$STAGE/etc/default/airadar" <<'EOS'
# airadar service settings — edit then: airadar restart
# Where the suite lives
AIRADAR_HOME=/opt/ai-telegram-growth-suite
# Run the bot as this user. Empty = root (fine for a personal laptop).
# If you set a user, make sure it owns AIRADAR_HOME and its data/ directory.
AIRADAR_USER=
# Extra args passed to main.py
AIRADAR_ARGS=
EOS

# --------------------------------------------------------------------- airadar
cat > "$STAGE/usr/bin/airadar" <<'EOS'
#!/usr/bin/env bash
# airadar — control the AI Radar growth suite. SysVinit, runit, or tmux fallback.
set -uo pipefail
SVC=airadar
[ -r /etc/default/airadar ] && . /etc/default/airadar
APP_DIR="${AIRADAR_HOME:-/opt/ai-telegram-growth-suite}"
LOG="/var/log/$SVC.log"
PY="$APP_DIR/.venv/bin/python"; [ -x "$PY" ] || PY=python3

c_ok()  { printf '\033[32m%s\033[0m\n' "$*"; }
c_bad() { printf '\033[31m%s\033[0m\n' "$*"; }
c_inf() { printf '\033[36m%s\033[0m\n' "$*"; }

init_system() {
    if command -v sv >/dev/null 2>&1; then
        for d in /etc/service /var/service /etc/sv; do
            [ -d "$d/$SVC" ] && { echo runit; return; }
        done
    fi
    [ -x "/etc/init.d/$SVC" ] && { echo sysv; return; }
    echo none
}

sv_dir() {
    for d in /etc/service /var/service; do [ -d "$d/$SVC" ] && { echo "$d/$SVC"; return; }; done
    echo "/etc/sv/$SVC"
}

cmd_start() {
    case "$(init_system)" in
        runit) sv up "$SVC" 2>/dev/null || sv "$(sv_dir)" 2>/dev/null; c_ok "started (runit)";;
        sysv)  /etc/init.d/$SVC start;;
        *)     c_bad "no init integration — run: $APP_DIR/start_bot.sh" ;;
    esac
}

cmd_stop() {
    case "$(init_system)" in
        runit) sv down "$SVC" 2>/dev/null; c_ok "stopped (runit)";;
        sysv)  /etc/init.d/$SVC stop;;
        *)     [ -x "$APP_DIR/stop_bot.sh" ] && "$APP_DIR/stop_bot.sh" || c_bad "nothing to stop";;
    esac
}

cmd_status() {
    local i; i="$(init_system)"
    c_inf "init system: $i   home: $APP_DIR"
    case "$i" in
        runit) sv status "$SVC" 2>/dev/null || echo "not supervised yet";;
        sysv)  /etc/init.d/$SVC status;;
        *)     if command -v tmux >/dev/null 2>&1 && tmux has-session -t "$SVC" 2>/dev/null; then
                   c_ok "running in tmux session '$SVC'"; else c_bad "not running"; fi ;;
    esac
}

cmd_logs() {
    local i; i="$(init_system)"
    if [ "$i" = runit ] && [ -f /var/log/$SVC/current ]; then
        tail -n "$1" /var/log/$SVC/current
    elif [ -f "$LOG" ]; then tail -n "$1" "$LOG"
    else c_bad "no log yet ($LOG)"; fi
}

cmd_doctor() {
    local fail=0 tok
    echo "airadar doctor"
    echo "  suite version : $(cat "$APP_DIR/VERSION" 2>/dev/null || echo '?')"
    echo "  home          : $APP_DIR"
    echo "  python        : $($PY -V 2>&1)"
    [ -x "$APP_DIR/.venv/bin/python" ] && c_ok "  venv: present" || { c_bad "  venv: missing — run setup_antix.sh"; fail=1; }
    echo "  init system   : $(init_system)"
    if [ -f "$APP_DIR/.env" ]; then
        c_ok "  .env: present"
        tok="$(grep -E '^BOT_TOKEN=' "$APP_DIR/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'"'"'"'\'' ')"
        if [ -z "$tok" ]; then c_bad "  BOT_TOKEN: empty"; fail=1
        elif [ "${#tok}" -lt 20 ]; then c_bad "  BOT_TOKEN: too short (${#tok} chars) — truncated paste?"; fail=1
        else c_ok "  BOT_TOKEN: ${tok:0:6}...${tok: -4} (${#tok} chars)"; fi
        grep -qE '^TARGET_CHANNEL_ID=-?[0-9]+' "$APP_DIR/.env" || { c_bad "  TARGET_CHANNEL_ID: missing/not numeric"; fail=1; }
    else
        c_bad "  .env: missing — run set_secrets.sh"; fail=1
    fi
    for m in httpx bs4 dotenv telethon aiosqlite; do
        "$PY" -c "import $m" 2>/dev/null && c_ok "  import $m" || { c_bad "  import $m missing"; fail=1; }
    done
    echo ""
    [ "$fail" -eq 0 ] && c_ok "doctor: all checks passed" || c_bad "doctor: $fail problem(s) above"
    return "$fail"
}

usage() {
    cat <<'USAGE'
airadar — AI Radar growth suite

  airadar start      start the bot (runit / sysvinit / tmux, whichever exists)
  airadar stop       stop it
  airadar restart    stop + start
  airadar status     which init system, and is it running
  airadar logs [n]   last n log lines (default 50)
  airadar doctor     check venv, .env, token shape, python imports
  airadar listener   run Engine 3 (MTProto keyword listener) in the foreground
  airadar version    suite version
USAGE
}

case "${1:-}" in
    start)    cmd_start ;;
    stop)     cmd_stop ;;
    restart)  cmd_stop; sleep 1; cmd_start ;;
    status)   cmd_status ;;
    logs)     shift; cmd_logs "${1:-50}" ;;
    doctor)   cmd_doctor ;;
    version)  cat "$APP_DIR/VERSION" 2>/dev/null || echo unknown ;;
    listener) cd "$APP_DIR" && exec "$PY" keyword_listener.py ;;
    *)        usage ;;
esac
EOS
chmod +x "$STAGE/usr/bin/airadar"

# ------------------------------------------------------------------- SysVinit
cat > "$STAGE/etc/init.d/airadar" <<'EOS'
#!/bin/sh
### BEGIN INIT INFO
# Provides:          airadar
# Required-Start:    $local_fs $network
# Required-Stop:     $local_fs $network
# Default-Start:     2 3 4 5
# Default-Stop:      0 1 6
# Short-Description: AI Radar growth suite bot
### END INIT INFO
. /lib/lsb/init-functions 2>/dev/null || true
[ -r /etc/default/airadar ] && . /etc/default/airadar
APP_DIR="${AIRADAR_HOME:-/opt/ai-telegram-growth-suite}"
NAME=airadar
PIDFILE=/run/$NAME.pid
LOG=/var/log/$NAME.log
PY="$APP_DIR/.venv/bin/python"; [ -x "$PY" ] || PY=python3
ARGS="${AIRADAR_ARGS:-}"

# A non-root AIRADAR_USER cannot write /run/airadar.pid, so the old
# su + "echo $! > pidfile" approach silently reported "failed to start".
# start-stop-daemon (Debian, always present with dpkg) drops privileges and
# writes the pidfile as root. Fallback keeps working if it is missing.
spawn() {
    if command -v start-stop-daemon >/dev/null 2>&1; then
        if [ -n "${AIRADAR_USER:-}" ]; then
            start-stop-daemon --start --quiet --background --make-pidfile \
                --pidfile "$PIDFILE" --chuid "$AIRADAR_USER" --chdir "$APP_DIR" \
                --startas "$PY" -- main.py $ARGS >> "$LOG" 2>&1
        else
            start-stop-daemon --start --quiet --background --make-pidfile \
                --pidfile "$PIDFILE" --chdir "$APP_DIR" \
                --startas "$PY" -- main.py $ARGS >> "$LOG" 2>&1
        fi
    else
        if [ -n "${AIRADAR_USER:-}" ]; then
            su -s /bin/sh -c "cd '$APP_DIR' && nohup '$PY' main.py $ARGS >> '$LOG' 2>&1 & echo \$! > '$PIDFILE'" "$AIRADAR_USER"
        else
            ( cd "$APP_DIR" && nohup "$PY" main.py $ARGS >> "$LOG" 2>&1 & echo $! > "$PIDFILE" )
        fi
    fi
}

is_running() {
    [ -f "$PIDFILE" ] || return 1
    pid="$(cat "$PIDFILE" 2>/dev/null)"
    [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}

case "$1" in
  start)
    if is_running; then echo "$NAME already running (pid $(cat $PIDFILE))"; exit 0; fi
    if [ ! -f "$APP_DIR/.env" ]; then echo "$NAME: $APP_DIR/.env missing — run set_secrets.sh"; exit 6; fi
    echo "Starting $NAME…"
    cd "$APP_DIR" || exit 1
    mkdir -p "$(dirname "$LOG")"; touch "$LOG"
    spawn
    sleep 2
    if is_running; then echo "$NAME started (pid $(cat $PIDFILE))"; else echo "$NAME failed to start — see $LOG"; tail -n 15 "$LOG" 2>/dev/null; exit 7; fi
    ;;
  stop)
    if ! is_running; then echo "$NAME not running"; rm -f "$PIDFILE"; exit 0; fi
    pid="$(cat $PIDFILE)"; echo "Stopping $NAME (pid $pid)…"
    kill "$pid" 2>/dev/null; for i in 1 2 3 4 5 6 7 8 9 10; do is_running || break; sleep 1; done
    is_running && { echo "force killing"; kill -9 "$pid" 2>/dev/null; }
    rm -f "$PIDFILE"; echo "$NAME stopped"
    ;;
  restart) "$0" stop; sleep 1; "$0" start ;;
  status)
    if is_running; then echo "$NAME is running (pid $(cat $PIDFILE))"; exit 0
    else echo "$NAME is not running"; exit 3; fi ;;
  *) echo "usage: $0 {start|stop|restart|status}"; exit 2 ;;
esac
EOS
chmod 755 "$STAGE/etc/init.d/airadar"

# ---------------------------------------------------------------------- runit
cat > "$STAGE/etc/sv/airadar/run" <<'EOS'
#!/bin/sh
# runit service — antiX/runit or any runit-managed system
[ -r /etc/default/airadar ] && . /etc/default/airadar
APP_DIR="${AIRADAR_HOME:-/opt/ai-telegram-growth-suite}"
PY="$APP_DIR/.venv/bin/python"; [ -x "$PY" ] || PY=python3
cd "$APP_DIR" || exit 1
exec 2>&1
if [ -n "${AIRADAR_USER:-}" ] && command -v chpst >/dev/null 2>&1; then
    exec chpst -u "$AIRADAR_USER" "$PY" main.py ${AIRADAR_ARGS:-}
fi
exec "$PY" main.py ${AIRADAR_ARGS:-}
EOS
chmod 755 "$STAGE/etc/sv/airadar/run"

cat > "$STAGE/etc/sv/airadar/finish" <<'EOS'
#!/bin/sh
# called when run exits; small backoff so a crash loop cannot spin at 100% CPU
sleep 5
EOS
chmod 755 "$STAGE/etc/sv/airadar/finish"

cat > "$STAGE/etc/sv/airadar/log/run" <<'EOS'
#!/bin/sh
exec svlogd -tt /var/log/airadar
EOS
chmod 755 "$STAGE/etc/sv/airadar/log/run"

# --------------------------------------------------------------------- control
cat > "$STAGE/DEBIAN/control" <<EOS
Package: $PKG
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.9), python3-venv, python3-pip
Recommends: tmux, runit
Maintainer: Your Ai Radar <noreply@localhost>
Installed-Size: $(du -sk "$STAGE/opt/$PKG" | cut -f1)
Description: AI Radar and Telegram growth suite
 Engine 1 (free AI repo radar), Engine 2 (referral + Vault bot),
 Engine 3 (optional MTProto keyword listener), launch kit and docs.
 Ships an airadar command with SysVinit and runit service definitions.
 No systemd required.
EOS

cat > "$STAGE/DEBIAN/postinst" <<'EOS'
#!/bin/sh
set -e
NAME=airadar
case "$1" in
  configure)
    mkdir -p /var/log
    # ---- SysVinit registration (antiX default) ----------------------------
    if [ -x /etc/init.d/$NAME ] && command -v update-rc.d >/dev/null 2>&1; then
        update-rc.d $NAME defaults >/dev/null 2>&1 || true
        echo "airadar: registered with SysVinit (update-rc.d defaults)"
    fi
    # ---- runit supervision (antiX with runit, Void, Artix) ----------------
    if command -v sv >/dev/null 2>&1; then
        LINKED=0
        for d in /etc/service /var/service /etc/runit/runsvdir/default; do
            if [ -d "$d" ]; then
                ln -sfn /etc/sv/$NAME "$d/$NAME" && LINKED=1
                echo "airadar: linked into $d (runit supervises it)"
                break
            fi
        done
        [ "$LINKED" = 0 ] && echo "airadar: runit detected but no service dir found; link manually:
  ln -s /etc/sv/airadar /etc/service/airadar"
    fi
    echo ""
    echo "Next steps:"
    echo "  1) cd /opt/ai-telegram-growth-suite && ./setup_antix.sh   (creates the venv)"
    echo "  2) ./set_secrets.sh                                        (paste a live BOT_TOKEN)"
    echo "  3) airadar doctor                                          (verifies everything)"
    echo "  4) airadar start                                           (or: systemctl is not used here)"
    ;;
  abort-upgrade|abort-remove|abort-deconfigure) ;;
esac
exit 0
EOS
# dpkg must ask before overwriting an edited /etc/default/airadar on upgrade
cat > "$STAGE/DEBIAN/conffiles" <<'EOS'
/etc/default/airadar
/etc/init.d/airadar
EOS

chmod 755 "$STAGE/DEBIAN/postinst"

cat > "$STAGE/DEBIAN/prerm" <<'EOS'
#!/bin/sh
set -e
NAME=airadar
[ -x /etc/init.d/$NAME ] && /etc/init.d/$NAME stop >/dev/null 2>&1 || true
command -v sv >/dev/null 2>&1 && sv down $NAME >/dev/null 2>&1 || true
exit 0
EOS
chmod 755 "$STAGE/DEBIAN/prerm"

cat > "$STAGE/DEBIAN/postrm" <<'EOS'
#!/bin/sh
set -e
NAME=airadar
if [ "$1" = "purge" ] || [ "$1" = "remove" ]; then
    command -v update-rc.d >/dev/null 2>&1 && update-rc.d -f $NAME remove >/dev/null 2>&1 || true
    for d in /etc/service /var/service /etc/runit/runsvdir/default; do
        [ -L "$d/$NAME" ] && rm -f "$d/$NAME"
    done
    rm -f /run/$NAME.pid
fi
[ "$1" = "purge" ] && rm -rf /var/log/$NAME /var/log/$NAME.log
exit 0
EOS
chmod 755 "$STAGE/DEBIAN/postrm"

# ----------------------------------------------------------------------- build
OUTFILE="$OUT/${PKG}_${VERSION}_all.deb"
dpkg-deb --build --root-owner-group "$STAGE" "$OUTFILE" >/dev/null
echo "✅ $OUTFILE"
echo ""
echo "payload:"
dpkg-deb -c "$OUTFILE" | awk '{print $6}' | grep -vE '/$' | sed 's#^\./##' | grep -E "^(usr/bin|etc|opt/$PKG/(VERSION|main.py|cloud_runner.py))" | head -20
echo ""
echo "ships: $(dpkg-deb -c "$OUTFILE" | grep -vcE '/$') files · $(du -h "$OUTFILE" | cut -f1)"
