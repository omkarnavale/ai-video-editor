"""Export the approved version for each platform (step 6).

Reads review/<project>/state.json, takes the approved version, and writes
exports/<project>/<project>_<platform>.mp4 for each approved platform:
1080x1920 by default (--size WxH for 16:9 or 1:1) H.264 High (CRF 18), AAC 192k 48 kHz, two-pass loudnorm to -14 LUFS /
-1.5 dBTP, +faststart. One master encode, copied per platform.

The hook and platform captions are NOT made here: Claude writes
exports/<project>/post.md from the transcript, the style skill and rules.md.

Usage:
    python export.py <project> [--workspace DIR] [--platforms instagram tiktok youtube] [--version N] [--size 1920x1080]
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

LIMITS = {"instagram": 180, "tiktok": 600, "youtube": 180}  # seconds; Reels and Shorts cap at 3 min


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def audio_encoder() -> list[str]:
    encs = run(["ffmpeg", "-hide_banner", "-encoders"]).stdout
    # aac_mf (Windows Media Foundation) leaves a cleaner residual than native aac here.
    return ["-c:a", "aac_mf", "-b:a", "192k"] if " aac_mf " in encs else ["-c:a", "aac", "-b:a", "192k"]


def measure(src: Path) -> dict:
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af",
               "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]).stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    return json.loads(m.group(0)) if m else {}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--workspace", default=".")
    ap.add_argument("--platforms", nargs="*")
    ap.add_argument("--size", default="1080x1920", help="WxH: 1080x1920 (Reels/TikTok/Shorts), 1920x1080, 1080x1080")
    ap.add_argument("--version", type=int)
    a = ap.parse_args()
    ws = Path(a.workspace).resolve()
    stp = ws / "review" / a.project / "state.json"
    if not stp.exists():
        sys.exit(f"no review state at {stp}")
    st = json.loads(stp.read_text(encoding="utf-8"))
    appr = st.get("approved") or {}
    vnum = a.version or appr.get("v")
    if not vnum:
        sys.exit("nothing approved yet: approve a version in the review player first (or pass --version)")
    ver = next(v for v in st["versions"] if v["v"] == vnum)
    src = Path(ver["file"]) if Path(ver["file"]).is_absolute() else ws / ver["file"]
    platforms = a.platforms or appr.get("platforms") or ["instagram", "tiktok", "youtube"]

    out_dir = ws / "exports" / a.project
    out_dir.mkdir(parents=True, exist_ok=True)
    dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)]).stdout)

    m = measure(src)
    if m:
        ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    else:
        ln = "loudnorm=I=-14:TP=-1.5:LRA=11"
    W, H = (int(x) for x in a.size.lower().split("x"))
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,format=yuv420p")
    master = out_dir / f"{a.project}_v{vnum}_{W}x{H}.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0?",
           "-vf", vf, "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "18",
           "-af", f"{ln},aresample=48000", *audio_encoder(), "-ar", "48000", "-movflags", "+faststart",
           str(master)]
    print(f"encoding v{vnum} ({dur:.1f}s) -> {master.name}")
    r = run(cmd)
    if r.returncode:
        sys.exit(r.stderr[-1500:])

    after = measure(master)
    written = []
    for p in platforms:
        dst = out_dir / f"{a.project}_{p}.mp4"
        shutil.copyfile(master, dst)
        written.append(dst.name)
        if dur > LIMITS.get(p, 1e9):
            print(f"  WARNING {p}: {dur:.0f}s is over its {LIMITS[p]}s limit")
    master.unlink()
    manifest = {"project": a.project, "version": vnum, "source": ver["file"], "duration_s": round(dur, 2),
                "platforms": platforms, "files": written,
                "loudness_lufs": after.get("input_i"), "true_peak_dbtp": after.get("input_tp")}
    (out_dir / "export.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    if not (out_dir / "post.md").exists():
        print("\nnext: write exports/%s/post.md (hook + caption per platform)" % a.project)


if __name__ == "__main__":
    main()
