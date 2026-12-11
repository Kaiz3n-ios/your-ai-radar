#!/usr/bin/env python3
"""
Builds cloudflare-worker/worker.js from:
  - cloudflare-worker/worker.core.js   (bot logic, hand-edited source)
  - vault/index.html                   (the Vault page, served at /vault)

Why: the Worker hosts your Vault page too, so there is no GitHub username,
no second host and no VAULT_REWARD_URL placeholder to fill in.
`/vault` on your worker URL IS the reward link.

Run:  python3 build_worker.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORE = ROOT / "cloudflare-worker" / "worker.core.js"
OUT = ROOT / "cloudflare-worker" / "worker.js"
VAULT = ROOT / "vault" / "index.html"

MARKER = "__VAULT_HTML__"
VERSION_FILE = ROOT / "VERSION"


def stamp_build(core: str) -> str:
    """Force const BUILD = "<VERSION>" so /health can never lie about the deploy."""
    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if not version:
        raise SystemExit(f"❌ {VERSION_FILE} is empty")
    new, n = re.subn(
        r'const BUILD = "[^"]*";',
        f'const BUILD = "{version}";',
        core,
        count=1,
    )
    if n != 1:
        raise SystemExit("❌ could not find `const BUILD = \"...\";` to stamp")
    return new


def build() -> None:
    raw = CORE.read_text(encoding="utf-8")
    core = stamp_build(raw)
    if core != raw:
        # keep the source constant in sync so the two files cannot drift apart
        CORE.write_text(core, encoding="utf-8")
    vault = VAULT.read_text(encoding="utf-8")

    # The page is injected as a JSON string literal -> safe for any characters.
    literal = json.dumps(vault, ensure_ascii=False)

    if MARKER not in core:
        raise SystemExit(
            f"❌ {CORE.name} is missing the {MARKER} marker.\n"
            f"   It must contain:  const VAULT_HTML = {MARKER};"
        )

    out = core.replace(MARKER, literal, 1)
    OUT.write_text(out, encoding="utf-8")

    # sanity: no leftover markers, size, placeholder sanity
    assert MARKER not in out, "marker not replaced"
    kb = len(out.encode("utf-8")) / 1024
    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    print(f"✅ Wrote {OUT.relative_to(ROOT)}  ({kb:.1f} KB)  BUILD={version} (stamped from VERSION)")
    print(f"   vault page: {len(vault) / 1024:.1f} KB inlined  ->  served at /vault")
    print(f"   free-plan limit is 10 MB raw / 3 MB compressed — plenty of headroom")
    if "--check" in __import__("sys").argv:
        print("   (check mode)")


def verify_syntax() -> None:
    """Best-effort node --check if node is available."""
    import shutil
    import subprocess

    if not shutil.which("node"):
        print("⚠️  node not installed — skipping syntax check")
        return
    r = subprocess.run(["node", "--check", str(OUT)], capture_output=True, text=True)
    print("✅ worker.js syntax OK" if r.returncode == 0 else f"❌ syntax error\n{r.stderr}")


if __name__ == "__main__":
    build()
    verify_syntax()
