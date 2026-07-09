#!/usr/bin/env python3
"""Render scene HTML files and caption overlays to PNG via system Chrome (headless).

  python3 scripts/render.py pages --out-dir WORK/frames s1.html s2.html
  python3 scripts/render.py captions --json caps.json --out-dir WORK/captions
      # caps.json: [{"id": "s1_p0", "text": "字幕文本", "accent": "可选高亮词"}]
  python3 scripts/render.py caption --text "单条字幕" --out /tmp/cap.png

Scenes render opaque at DPR 2 (1920x1080 CSS px → 3840x2160 px) for zoompan headroom.
Captions render TRANSPARENT full-frame (same geometry) and are overlaid by compose.py.
No third-party deps — safe for system python3.
"""

import argparse
import html as html_mod
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def find_chrome() -> str:
    import os
    if os.environ.get("CHROME_BIN"):
        return os.environ["CHROME_BIN"]
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
    sys.exit("no Chrome/Chromium found — set CHROME_BIN")


def shoot(chrome: str, html_path: Path, out_png: Path, w: int, h: int, dpr: int,
          transparent: bool, timeout: float = 60.0) -> None:
    """Screenshot a page. Chrome's new headless mode (>=149) sometimes never
    exits after writing --screenshot, so poll for a stable output file and
    terminate the whole process group ourselves."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_png.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(prefix="promo-chrome-") as prof:
        cmd = [
            chrome, "--headless", "--disable-gpu", "--hide-scrollbars",
            "--no-first-run", "--disable-extensions", "--mute-audio",
            "--force-color-profile=srgb", "--disable-lcd-text",
            f"--user-data-dir={prof}",
            f"--window-size={w},{h}",
            f"--force-device-scale-factor={dpr}",
            "--virtual-time-budget=2000",
            f"--screenshot={out_png}",
        ]
        if transparent:
            cmd.append("--default-background-color=00000000")
        cmd.append(html_path.resolve().as_uri())
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, start_new_session=True)
        deadline = time.time() + timeout
        last_size = -1
        try:
            while time.time() < deadline:
                if proc.poll() is not None:
                    break
                if out_png.exists():
                    size = out_png.stat().st_size
                    if size > 0 and size == last_size:
                        break  # file stable across two polls — done
                    last_size = size
                time.sleep(0.25)
        finally:
            if proc.poll() is None:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                    proc.wait(timeout=5)
                except (ProcessLookupError, subprocess.TimeoutExpired):
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except ProcessLookupError:
                        pass
    if not out_png.exists() or out_png.stat().st_size == 0:
        err = proc.stderr.read().decode(errors="replace") if proc.stderr else ""
        sys.exit(f"chrome screenshot failed for {html_path}:\n{err[-2000:]}")


CAPTION_TMPL = """<!doctype html><html><head><meta charset="utf-8"><style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
html,body {{ width:{w}px; height:{h}px; overflow:hidden; background:transparent; }}
body {{ font-family:"PingFang SC","Hiragino Sans GB",-apple-system,"Helvetica Neue",sans-serif;
       -webkit-font-smoothing:antialiased; position:relative; }}
.wrap {{ position:absolute; left:0; right:0; bottom:{bottom}px;
        display:flex; justify-content:center; }}
.pill {{ position:relative; max-width:1560px; padding:20px 46px 22px 58px;
        background:rgba(5,9,18,0.68); border:1px solid rgba(148,163,184,0.24);
        border-radius:18px; box-shadow:0 18px 50px rgba(0,0,0,0.5);
        overflow:hidden; }}
.pill::before {{ content:""; position:absolute; left:0; top:0; bottom:0; width:7px;
        background:linear-gradient(180deg,#22d3ee,#818cf8 60%,#c084fc); }}
.txt {{ font-size:{fs}px; font-weight:600; line-height:1.45; color:#eef4fc;
        text-align:center; text-shadow:0 2px 10px rgba(0,0,0,0.55);
        letter-spacing:0.01em; }}
.txt .hl {{ background:linear-gradient(92deg,#22d3ee,#818cf8 60%,#c084fc);
        -webkit-background-clip:text; background-clip:text; color:transparent;
        font-weight:700; }}
</style></head><body><div class="wrap"><div class="pill">
<div class="txt">{text}</div></div></div></body></html>"""


def caption_html(text: str, accent: str | None, w: int, h: int,
                 font_size: int, bottom: int) -> str:
    esc = html_mod.escape(text)
    if accent:
        acc = html_mod.escape(accent)
        esc = esc.replace(acc, f'<span class="hl">{acc}</span>')
    return CAPTION_TMPL.format(w=w, h=h, fs=font_size, bottom=bottom, text=esc)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("pages")
    p.add_argument("files", nargs="+")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--size", default="1920x1080")
    p.add_argument("--dpr", type=int, default=2)

    c = sub.add_parser("caption")
    c.add_argument("--text", required=True)
    c.add_argument("--accent")
    c.add_argument("--out", required=True)
    c.add_argument("--size", default="1920x1080")
    c.add_argument("--dpr", type=int, default=2)
    c.add_argument("--font-size", type=int, default=42)
    c.add_argument("--bottom", type=int, default=72)

    cs = sub.add_parser("captions")
    cs.add_argument("--json", required=True)
    cs.add_argument("--out-dir", required=True)
    cs.add_argument("--size", default="1920x1080")
    cs.add_argument("--dpr", type=int, default=2)
    cs.add_argument("--font-size", type=int, default=42)
    cs.add_argument("--bottom", type=int, default=72)

    args = ap.parse_args()
    chrome = find_chrome()
    w, h = map(int, args.size.split("x"))

    if args.cmd == "pages":
        out_dir = Path(args.out_dir)
        for f in args.files:
            src = Path(f)
            out = out_dir / (src.stem + ".png")
            shoot(chrome, src, out, w, h, args.dpr, transparent=False)
            print(f"[render] {out}")
        return

    items: list[dict]
    if args.cmd == "caption":
        items = [{"id": Path(args.out).stem, "text": args.text,
                  "accent": args.accent, "_out": Path(args.out)}]
        out_dir = Path(args.out).parent
    else:
        items = json.loads(Path(args.json).read_text())
        out_dir = Path(args.out_dir)

    with tempfile.TemporaryDirectory(prefix="promo-cap-") as td:
        for it in items:
            html_p = Path(td) / f"{it['id']}.html"
            html_p.write_text(caption_html(it["text"], it.get("accent"), w, h,
                                           args.font_size, args.bottom),
                              encoding="utf-8")
            out = it.get("_out") or out_dir / f"{it['id']}.png"
            shoot(chrome, html_p, out, w, h, args.dpr, transparent=True)
            print(f"[render] {out}")


if __name__ == "__main__":
    main()
