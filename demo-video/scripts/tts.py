#!/usr/bin/env python3
"""Narration TTS via edge-tts, with word-boundary timings for caption sync.

Run with the skill venv python (has edge-tts):
  .venv/bin/python scripts/tts.py --out-dir WORK/tts \
      --voice zh-CN-YunjianNeural --rate +8% \
      --line s1 "第一句旁白" --line s2 "第二句旁白"
  # or: --json lines.json   ([{"id": "s1", "text": "..."}, ...])

Outputs per line: <id>.mp3 (原始) + <id>.wav (48k mono pcm) into out-dir, plus
out-dir/tts.json manifest:
  {"voice": "...", "rate": "...", "lines": {id: {"text", "dur", "words": [{"t","d","w"}]}}}
words: t=start sec, d=duration sec, w=text — offsets are relative to that line's audio.

Network hiccups (edge-tts 403/timeouts) are retried 4x with backoff.
"""

import argparse
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import edge_tts

TICKS = 10_000_000  # edge-tts offsets are in 100ns ticks


async def synth_line(text: str, voice: str, rate: str, pitch: str, volume: str,
                     mp3_path: Path) -> list[dict]:
    words: list[dict] = []
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume,
                                boundary="WordBoundary")
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                words.append({
                    "t": chunk["offset"] / TICKS,
                    "d": chunk["duration"] / TICKS,
                    "w": chunk["text"],
                })
    return words


async def synth_line_retry(text: str, voice: str, rate: str, pitch: str, volume: str,
                           mp3_path: Path, attempts: int = 4) -> list[dict]:
    last_err: Exception | None = None
    for i in range(attempts):
        try:
            words = await synth_line(text, voice, rate, pitch, volume, mp3_path)
            if mp3_path.stat().st_size > 0:
                return words
            raise RuntimeError("empty audio")
        except Exception as e:  # noqa: BLE001 — network layer throws many types
            last_err = e
            await asyncio.sleep(1.5 * (i + 1))
    raise RuntimeError(f"TTS failed after {attempts} attempts: {last_err}")


def mp3_to_wav(mp3_path: Path, wav_path: Path) -> float:
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(mp3_path),
         "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(wav_path)],
        check=True)
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(wav_path)],
        check=True, capture_output=True, text=True)
    return float(out.stdout.strip())


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--voice", default="zh-CN-YunjianNeural")
    ap.add_argument("--rate", default="+0%")
    ap.add_argument("--pitch", default="+0Hz")
    ap.add_argument("--volume", default="+0%")
    ap.add_argument("--line", nargs=2, action="append", metavar=("ID", "TEXT"),
                    default=[])
    ap.add_argument("--json", help="path to [{id, text}, ...]")
    args = ap.parse_args()

    lines: list[tuple[str, str]] = list(map(tuple, args.line))
    if args.json:
        for item in json.loads(Path(args.json).read_text()):
            lines.append((item["id"], item["text"]))
    if not lines:
        sys.exit("no lines given")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = {"voice": args.voice, "rate": args.rate, "pitch": args.pitch,
                "volume": args.volume, "lines": {}}
    for lid, text in lines:
        mp3 = out_dir / f"{lid}.mp3"
        wav = out_dir / f"{lid}.wav"
        words = await synth_line_retry(text, args.voice, args.rate, args.pitch,
                                       args.volume, mp3)
        dur = mp3_to_wav(mp3, wav)
        manifest["lines"][lid] = {"text": text, "dur": dur, "words": words}
        print(f"[tts] {lid}: {dur:.2f}s  {len(words)} words  {text[:24]}…",
              file=sys.stderr)

    (out_dir / "tts.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1))
    print(str(out_dir / "tts.json"))


if __name__ == "__main__":
    asyncio.run(main())
