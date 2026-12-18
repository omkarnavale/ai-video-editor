"""Measure the editing style of a set of reference videos (step 4).

For each video in <refs_dir> it writes <refs_dir>/_study/<stem>/:
    stats.json      duration, cuts, shot lengths, hook pacing, speech rate, pauses, loudness
    hook.jpg        first 3 s, 12 frames: how the video opens
    cuts.jpg        the frame just after each cut (up to 24): framing, zooms, text, graphics
    strip.jpg       one frame every ~duration/16 s: overall look
and one <refs_dir>/_study/summary.md table across all videos.

Claude then LOOKS at the jpgs (captions, zoom punch-ins, b-roll, graphics, colour)
and writes the style skill from numbers + pictures. The numbers alone are not a style.

Usage:
    python study_style.py <refs_dir> [--no-transcribe] [--threshold 3.0]
"""

from __future__ import annotations

import argparse
import json
import re
import statistics as stats
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
W, H, FPS = 64, 114, 10  # analysis frames: tiny grey, 10 fps
# drawtext needs an explicit font file on Windows (no fontconfig config there).
_win_font = Path("C:/Windows/Fonts/arial.ttf")
FONT = "fontfile='C\\:/Windows/Fonts/arial.ttf':" if _win_font.exists() else ""


def probe(f: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(f)],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {"width": s["width"], "height": s["height"], "fps": round(int(num) / int(den), 2),
            "duration": round(float(j["format"]["duration"]), 2)}


def frames(f: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf",
                          f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=disable,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, H, W).astype(np.float32)


def detect_cuts(fr: np.ndarray, k: float) -> list[float]:
    """A cut is a frame difference far above the local norm. Catches jump cuts
    and punch-in zooms on the same background that ffmpeg's scene score misses."""
    if len(fr) < 3:
        return []
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    cuts, last = [], -99
    for i in range(len(d)):
        lo, hi = max(0, i - 15), min(len(d), i + 16)
        local = np.median(d[lo:hi]) + 1e-3
        if d[i] > max(k * local, 6.0) and i - last >= 3:  # >= 0.3 s apart
            cuts.append(round((i + 1) / FPS, 2))
            last = i
    return cuts


def loudness(f: Path) -> float | None:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    return float(m[-1]) if m else None


def sheet(f: Path, times: list[float], out: Path, cols: int, label: bool = True) -> None:
    if not times:
        return
    tmp = out.parent / "_frames"
    tmp.mkdir(exist_ok=True)
    paths = []
    for i, t in enumerate(times):
        p = tmp / f"{i:03d}.jpg"
        vf = "scale=240:-2"
        if label:
            vf += f",drawtext={FONT}text='{t:.2f}s':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(f), "-frames:v", "1",
                        "-vf", vf, "-q:v", "4", str(p)], check=False)
        if p.exists():
            paths.append(p)
    if not paths:
        return
    rows = (len(paths) + cols - 1) // cols
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-i", str(tmp / "%03d.jpg"),
                    "-vf", f"tile={cols}x{rows}:padding=4:color=white", "-frames:v", "1", "-q:v", "3", str(out)],
                   check=False)
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()


def speech(edit_dir: Path, stem: str) -> dict:
    tr = edit_dir / "transcripts" / f"{stem}.json"
    if not tr.exists():
        return {}
    words = [w for w in json.loads(tr.read_text(encoding="utf-8"))["words"] if w["type"] == "word"]
    if len(words) < 5:
        return {"words": len(words)}
    span = words[-1]["end"] - words[0]["start"]
    gaps = [b["start"] - a["end"] for a, b in zip(words, words[1:])]
    first = words[0]["start"]
    return {"words": len(words), "wpm": round(len(words) / span * 60), "first_word_at": round(first, 2),
            "pauses_over_0.4s": sum(g > 0.4 for g in gaps), "longest_pause": round(max(gaps), 2),
            "opening_line": " ".join(w["text"] for w in words if w["start"] < first + 3.5)}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("refs", type=Path)
    ap.add_argument("--no-transcribe", action="store_true")
    ap.add_argument("--threshold", type=float, default=3.0, help="cut sensitivity: lower finds more cuts")
    a = ap.parse_args()
    refs = a.refs.resolve()
    vids = sorted(p for p in refs.iterdir() if p.suffix.lower() in VIDEO_EXT)
    if not vids:
        sys.exit(f"no videos in {refs}")
    study = refs / "_study"
    study.mkdir(exist_ok=True)
    if not a.no_transcribe:
        subprocess.run([sys.executable, str(HERE / "transcribe_local.py"), str(refs), "--edit-dir", str(study / "edit")],
                       check=False)
    rows = []
    for v in vids:
        print(f"studying {v.name}")
        d = study / v.stem
        d.mkdir(exist_ok=True)
        info = probe(v)
        cuts = detect_cuts(frames(v), a.threshold)
        bounds = [0.0] + cuts + [info["duration"]]
        shots = [round(b - a_, 2) for a_, b in zip(bounds, bounds[1:]) if b - a_ > 0.05]
        s = {
            "file": v.name, **info,
            "cuts": len(cuts), "cut_times": cuts,
            "avg_shot_s": round(stats.mean(shots), 2) if shots else None,
            "median_shot_s": round(stats.median(shots), 2) if shots else None,
            "longest_shot_s": max(shots) if shots else None,
            "cuts_per_10s": round(len(cuts) / info["duration"] * 10, 2),
            "cuts_in_first_3s": sum(c < 3 for c in cuts),
            "loudness_lufs": loudness(v),
            **speech(study / "edit", v.stem),
        }
        (d / "stats.json").write_text(json.dumps(s, indent=2), encoding="utf-8")
        sheet(v, [i * 0.25 for i in range(12)], d / "hook.jpg", cols=6)
        sheet(v, [min(c + 0.1, info["duration"] - 0.05) for c in cuts[:24]], d / "cuts.jpg", cols=6)
        n = 16
        sheet(v, [info["duration"] * (i + 0.5) / n for i in range(n)], d / "strip.jpg", cols=8)
        rows.append(s)

    cols = ["file", "duration", "cuts", "avg_shot_s", "cuts_in_first_3s", "wpm", "first_word_at",
            "pauses_over_0.4s", "loudness_lufs"]
    md = ["# Reference study", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    md += ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in rows]
    med = lambda k: round(stats.median([r[k] for r in rows if r.get(k) is not None]), 2) if any(r.get(k) is not None for r in rows) else None  # noqa: E731
    md += ["", "## Medians", ""] + [f"- {k}: {med(k)}" for k in cols[1:]]
    md += ["", "## Opening lines", ""] + [f"- {r['file']}: \"{r.get('opening_line', '')}\"" for r in rows]
    md += ["", "Now open every hook.jpg, cuts.jpg and strip.jpg before writing the style skill."]
    (study / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
