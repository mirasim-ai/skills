#!/usr/bin/env bash
# demo-video skill setup — self-contained; run once per machine.
#   bash scripts/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== system deps =="
need() { command -v "$1" >/dev/null || { echo "MISSING: $1  ($2)"; MISS=1; }; }
MISS=0
need ffmpeg "brew install ffmpeg"
need vhs    "brew install vhs   (terminal recording)"
need jq     "brew install jq    (optional, for API-demo scenes)"
# python 3.10+ for scripts (3.9 breaks on modern type syntax)
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null; then
    if "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)'; then PY="$c"; break; fi
  fi
done
[ -n "$PY" ] || { echo "MISSING: Python 3.10+  (brew install python@3.13)"; MISS=1; }
[ "$MISS" = 0 ] || { echo "install the missing deps above, then re-run"; exit 1; }
echo "OK: ffmpeg / vhs / $PY"

echo "== venv + python deps =="
[ -x .venv/bin/python ] || "$PY" -m venv .venv
./.venv/bin/pip -q install --upgrade pip
./.venv/bin/pip -q install "edge-tts==7.2.8" "numpy>=1.26,<3"
./.venv/bin/python -c "import edge_tts, numpy" && echo "OK: venv deps"

echo "== smoke =="
./.venv/bin/python scripts/tts.py --help >/dev/null && echo "OK: tts.py"
./.venv/bin/python scripts/render.py --help >/dev/null && echo "OK: render.py"
[ -f assets/music/Voxel_Revolution.mp3 ] && echo "OK: music (CC-BY — credit on external publish, see assets/music/LICENSE.md)"

echo
echo "ready. next: read SKILL.md, copy templates/compose.py into your work dir."
