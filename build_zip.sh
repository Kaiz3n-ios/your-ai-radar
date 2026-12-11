#!/usr/bin/env bash
# =============================================================================
#  build_zip.sh — build ai-telegram-growth-suite_<version>.zip
#
#  The archive extracts to a single versioned top-level folder:
#      ai-telegram-growth-suite-<version>/
#
#  Excludes runtime/secret/noise exactly like build_deb.sh:
#      data/ .env .venv .git __pycache__ *.pyc node_modules
#
#  Used by tests/test_build_consistency.py, so keep the file list in sync.
#  Usage:  ./build_zip.sh [output-dir]
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="$(cat "$ROOT/VERSION" 2>/dev/null || true)"
[ -n "$VERSION" ] || { echo "❌ $ROOT/VERSION is missing or empty"; exit 1; }
case "$VERSION" in [0-9]*) : ;; *) echo "❌ VERSION must start with a digit (got '$VERSION')"; exit 1 ;; esac

PKG="ai-telegram-growth-suite"
OUT="${1:-$(dirname "$ROOT")}"
mkdir -p "$OUT" || { echo "❌ cannot create output dir $OUT"; exit 1; }

command -v zip >/dev/null 2>&1 || { echo "❌ zip is not installed (apt install zip)"; exit 1; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
STAGE="$TMP/$PKG-$VERSION"
mkdir -p "$STAGE"

# copy everything except runtime/secret/noise
if command -v rsync >/dev/null 2>&1; then
    rsync -a \
        --exclude '__pycache__' --exclude '*.pyc' --exclude 'data/' \
        --exclude '.env' --exclude '.venv' --exclude '.git' \
        --exclude 'node_modules' --exclude 'dist' --exclude 'build' \
        "$ROOT"/ "$STAGE"/
else
    tar -C "$ROOT" -cf - \
        --exclude='__pycache__' --exclude='*.pyc' --exclude='data' \
        --exclude='.env' --exclude='.venv' --exclude='.git' \
        --exclude='node_modules' --exclude='dist' --exclude='build' . \
        | tar -C "$STAGE" -xf -
fi
# data/ must exist in the archive so first run does not create it root-owned
mkdir -p "$STAGE/data"
: > "$STAGE/data/.gitkeep"

OUTFILE="$OUT/${PKG}_${VERSION}.zip"
rm -f "$OUTFILE"
( cd "$TMP" && zip -qr "$OUTFILE" "$PKG-$VERSION" -x '*/__pycache__/*' '*.pyc' )

echo "✅ $OUTFILE"
echo ""
echo "top-level folder:"
unzip -Z1 "$OUTFILE" | cut -d/ -f1 | sort -u | sed 's/^/  /'
echo ""
echo "ships: $(unzip -Z1 "$OUTFILE" | grep -vcE '/$') files · $(du -h "$OUTFILE" | cut -f1)"
