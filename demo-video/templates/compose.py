#!/usr/bin/env python3
"""demo-video compose template: per-scene segments -> concat -> music duck -> stems.

Copy into your work dir and edit SCENES (the table below is the real mirasim
demo — full project at <repo>/demo/video-src/). Run with the promo-video venv
python (any 3.10+; only stdlib + ffmpeg needed):
  python compose.py            # build all segments + final
  python compose.py s4         # rebuild just scene s4's segment (then rerun full to re-concat)

Scene types:
  design  html-rendered PNG (frames/)      static full-frame + captions + narration
  vhs     terminal recording + speed table per-segment time-warp (idle 8-20x)
  user    hand-recorded .mov               slow (60fps stays smooth) + tail-freeze to fit
  shots   list of screenshots              equal split of the narration window
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent
SEG = ROOT / "segments"; SEG.mkdir(exist_ok=True)
AUD = ROOT / "audio"

def _find_skill_assets() -> Path:
    """demo-video is self-contained: its own assets/ sit next to templates/.
    Fall back to a sibling promo-video skill if this template was copied
    out without the bundle."""
    own = Path(__file__).resolve().parent.parent
    if (own / "assets/music").exists():
        return own
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True)
    top = Path(r.stdout.strip() or ".")
    for rel in (".claude/skills/demo-video", ".claude/skills/promo-video",
                ".pikiloom/skills/promo-video"):
        p = top / rel
        if (p / "assets/music").exists():
            return p
    sys.exit("no skill assets found (need assets/music — run demo-video setup.sh)")

SKILL = _find_skill_assets()
MUSIC = SKILL / "assets/music/Voxel_Revolution.mp3"
FPS = 30
W, H = 1920, 1080

tts = json.load(open(AUD / "tts.json"))["lines"]
pages = json.load(open(ROOT / "pages.json"))

# scene table: type design|shots|vhs
SCENES = [
    {"id": "s1",  "type": "design", "src": "frames/s1.png",  "motion": "in",  "lead": 0.6, "hold": 0.5},
    {"id": "s2",  "type": "design", "src": "frames/s2.png",  "motion": "out", "lead": 0.4, "hold": 0.5},
    {"id": "s3",  "type": "design", "src": "frames/s3.png",  "motion": "in",  "lead": 0.4, "hold": 0.6},
    {"id": "s4",  "type": "vhs", "src": "footage/s4_claude.mp4", "lead": 0.5,
     "speed": [(0, 2, 1.0), (2, 7.5, 4.0), (7.5, 11, 1.0), (11, 45, 20.0),
               (45, 47, 1.0), (47, 58, 8.0), (58, None, 1.0)]},
    {"id": "s5",  "type": "vhs", "src": "footage/s5_codex.mp4", "lead": 0.5,
     "speed": [(0, 2, 1.0), (2, 11, 5.0), (11, 14.5, 1.0), (14.5, 42, 12.0),
               (42, 48, 2.0), (48, None, 1.0)]},
    {"id": "s7",  "type": "user", "src": "footage/s7_sessions.mov",
     "lead": 0.4, "hold": 0.7, "slow": 0.6},
    {"id": "s8",  "type": "user", "src": "footage/s8_accounts.mov",
     "lead": 0.4, "hold": 0.6, "slow": 0.92},
    {"id": "s9",  "type": "user", "src": "footage/s9_relay.mov",
     "lead": 0.4, "hold": 0.7, "slow": 0.5},
    {"id": "s10", "type": "vhs", "src": "footage/s10_es.mp4", "lead": 0.5,
     "speed": [(0, None, 1.3)]},
    {"id": "s11", "type": "design", "src": "frames/s11.png", "motion": "in", "lead": 0.7, "hold": 1.8},
]

def sh(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"FAILED: {' '.join(map(str, args))}\n{r.stderr[-2000:]}")

def probe_dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip())

def caption_overlays(sid, lead, narr_dur, in_label):
    """Return (filter_str, extra_inputs, out_label). Pages split narr window by frac."""
    pl = pages.get(sid, [])
    fils, inputs = [], []
    t0 = lead
    cur = in_label
    for i, pg in enumerate(pl):
        dur = pg["frac"] * narr_dur
        idx = len(inputs)  # caller offsets input indices
        inputs.append(ROOT / "captions" / f"{pg['pid']}.png")
        a, b = t0 + 0.05, t0 + dur - 0.05
        nxt = f"cap{sid}{i}"
        fils.append(f"[cin{idx}]scale={W}:{H}[cs{sid}{i}]")
        fils.append(
            f"[{cur}][cs{sid}{i}]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[{nxt}]")
        cur = nxt
        t0 += dur
    return ";".join(fils), inputs, cur

def build_design(sc):
    sid = sc["id"]; narr = tts[sid]["dur"]
    total = sc["lead"] + narr + sc["hold"]
    zp = f"scale={W}:{H},fps={FPS}"
    capf, capins, outl = caption_overlays(sid, sc["lead"], narr, "zp")
    args = ["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", ROOT / sc["src"]]
    for c in capins: args += ["-loop", "1", "-framerate", str(FPS), "-i", c]
    args += ["-i", AUD / f"{sid}.wav"]
    fl = f"[0:v]{zp}[zp]"
    if capf:
        # caption inputs are 1..N
        capf_fixed = capf
        for i in range(len(capins)):
            capf_fixed = capf_fixed.replace(f"[cin{i}]", f"[{i+1}:v]")
        fl += ";" + capf_fixed
    ain = len(capins) + 1
    fl += (f";[{ain}:a]adelay={int(sc['lead']*1000)}|{int(sc['lead']*1000)},"
           f"apad=whole_dur={total:.3f},aformat=channel_layouts=stereo[aout]")
    args += ["-filter_complex", fl, "-map", f"[{outl}]", "-map", "[aout]",
             "-t", f"{total:.3f}", "-r", str(FPS), "-pix_fmt", "yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-c:a", "aac", "-ar", "48000", SEG / f"{sid}.mp4"]
    sh(args)

def build_shots(sc):
    sid = sc["id"]; narr = tts[sid]["dur"]
    total = sc["lead"] + narr + sc["hold"]
    n = len(sc["shots"])
    per = total / n
    frames = int(round(per * FPS))
    parts, args = [], ["ffmpeg", "-y"]
    for s in sc["shots"]:
        args += ["-loop", "1", "-framerate", str(FPS), "-i", ROOT / s]
    fl_parts = []
    for i in range(n):
        z = f"1+0.08*on/{frames - 1}" if i % 2 == 0 else f"1.08-0.08*on/{frames - 1}"
        fl_parts.append(
            f"[{i}:v]scale=3840:-2,crop=3840:2160,"
            f"zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2'"
            f":d={frames}:s={W}x{H}:fps={FPS}[v{i}]")
        parts.append(f"[v{i}]")
    fl = ";".join(fl_parts) + f";{''.join(parts)}concat=n={n}:v=1:a=0[cat]"
    capf, capins, outl = caption_overlays(sid, sc["lead"], narr, "cat")
    base = n
    if capf:
        for i in range(len(capins)):
            args += ["-loop", "1", "-framerate", str(FPS), "-i", capins[i]]
            capf = capf.replace(f"[cin{i}]", f"[{base+i}:v]")
        fl += ";" + capf
    ain = base + len(capins)
    args += ["-i", AUD / f"{sid}.wav"]
    fl += (f";[{ain}:a]adelay={int(sc['lead']*1000)}|{int(sc['lead']*1000)},"
           f"apad=whole_dur={total:.3f},aformat=channel_layouts=stereo[aout]")
    args += ["-filter_complex", fl, "-map", f"[{outl}]", "-map", "[aout]",
             "-t", f"{total:.3f}", "-r", str(FPS), "-pix_fmt", "yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-c:a", "aac", "-ar", "48000", SEG / f"{sid}.mp4"]
    sh(args)

def build_user(sc):
    """User-recorded screen capture: slow down (60fps source stays smooth),
    freeze last frame until narration finishes, captions + narration."""
    sid = sc["id"]; narr = tts[sid]["dur"]
    src = ROOT / sc["src"]
    total = sc["lead"] + narr + sc["hold"]
    slow = sc["slow"]
    fl = (f"[0:v]setpts=PTS/{slow},fps={FPS},scale=-2:{H},"
          f"pad={W}:{H}:(ow-iw)/2:0:black,"
          f"tpad=stop_mode=clone:stop_duration={total:.2f}[scaled]")
    capf, capins, outl = caption_overlays(sid, sc["lead"], narr, "scaled")
    args = ["ffmpeg", "-y", "-i", src]
    base = 1
    if capf:
        for i in range(len(capins)):
            args += ["-loop", "1", "-framerate", str(FPS), "-i", capins[i]]
            capf = capf.replace(f"[cin{i}]", f"[{base+i}:v]")
        fl += ";" + capf
    ain = base + len(capins)
    args += ["-i", AUD / f"{sid}.wav"]
    fl += (f";[{ain}:a]adelay={int(sc['lead']*1000)}|{int(sc['lead']*1000)},"
           f"apad=whole_dur={total:.3f},aformat=channel_layouts=stereo[aout]")
    args += ["-filter_complex", fl, "-map", f"[{outl}]", "-map", "[aout]",
             "-t", f"{total:.3f}", "-r", str(FPS), "-pix_fmt", "yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-c:a", "aac", "-ar", "48000", SEG / f"{sid}.mp4"]
    sh(args)

def build_vhs(sc):
    sid = sc["id"]; narr = tts[sid]["dur"]
    src = ROOT / sc["src"]
    src_dur = probe_dur(src)
    # speed-warped video
    segs, fl_parts, labels = sc["speed"], [], []
    for i, (a, b, sp) in enumerate(segs):
        b = src_dur if b is None else min(b, src_dur)
        fl_parts.append(
            f"[0:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{sp}[w{i}]")
        labels.append(f"[w{i}]")
    fl = ";".join(fl_parts) + f";{''.join(labels)}concat=n={len(segs)}:v=1:a=0[warp]"
    # scale 1240x720 -> 1860x1080, pad to 1920
    fl += f";[warp]scale=1860:1080,pad={W}:{H}:30:0:black,fps={FPS}[scaled]"
    warped = sum((min(b if b is not None else src_dur, src_dur) - a) / sp
                 for a, b, sp in segs)
    total = max(warped, sc["lead"] + narr + 0.5)
    capf, capins, outl = caption_overlays(sid, sc["lead"], narr, "scaled")
    args = ["ffmpeg", "-y", "-i", src]
    base = 1
    if capf:
        for i in range(len(capins)):
            args += ["-loop", "1", "-framerate", str(FPS), "-i", capins[i]]
            capf = capf.replace(f"[cin{i}]", f"[{base+i}:v]")
        fl += ";" + capf
    ain = base + len(capins)
    args += ["-i", AUD / f"{sid}.wav"]
    fl += (f";[{ain}:a]adelay={int(sc['lead']*1000)}|{int(sc['lead']*1000)},"
           f"apad=whole_dur={total:.3f},aformat=channel_layouts=stereo[aout]")
    args += ["-filter_complex", fl, "-map", f"[{outl}]", "-map", "[aout]",
             "-t", f"{total:.3f}", "-r", str(FPS), "-pix_fmt", "yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-c:a", "aac", "-ar", "48000", SEG / f"{sid}.mp4"]
    sh(args)

def build_scene(sc):
    print(f"[compose] scene {sc['id']} ({sc['type']})", flush=True)
    {"design": build_design, "shots": build_shots, "vhs": build_vhs,
     "user": build_user}[sc["type"]](sc)

def concat_and_mix():
    print("[compose] concat + music mix", flush=True)
    lst = ROOT / "segments/list.txt"
    lst.write_text("".join(f"file '{SEG}/{sc['id']}.mp4'\n" for sc in SCENES))
    joined = SEG / "_joined.mp4"
    sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
        "-vf", "setsar=1", "-r", str(FPS), "-pix_fmt", "yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-ar", "48000", joined])
    total = probe_dur(joined)
    # stems: narration track (from joined), ducked music track
    sh(["ffmpeg", "-y", "-i", joined, "-vn", "-c:a", "aac", "-b:a", "192k",
        AUD / "narration_track.m4a"])
    fade_at = max(0.0, total - 3.0)
    sh(["ffmpeg", "-y", "-stream_loop", "-1", "-i", MUSIC, "-i", joined,
        "-filter_complex",
        f"[0:a]atrim=0:{total:.3f},volume=-19dB[m];"
        f"[1:a]aformat=channel_layouts=stereo[n];"
        f"[m][n]sidechaincompress=threshold=0.02:ratio=8:attack=80:release=600[duck];"
        f"[duck]afade=t=out:st={fade_at:.2f}:d=3[mout]",
        "-map", "[mout]", "-c:a", "aac", "-b:a", "192k", AUD / "music_track.m4a"])
    # final mix
    out = ROOT.parent / "mirasim-demo.mp4"
    sh(["ffmpeg", "-y", "-i", joined, "-i", AUD / "music_track.m4a",
        "-filter_complex",
        "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", out])
    print(f"[compose] done → {out} ({total:.1f}s)", flush=True)

if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for sc in SCENES:
        if only and sc["id"] != only: continue
        build_scene(sc)
    if not only:
        concat_and_mix()
