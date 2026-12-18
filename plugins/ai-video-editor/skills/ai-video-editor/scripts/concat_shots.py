"""Join per-shot video segments into one file without dropping or duplicating frames.

Why: `ffmpeg -f concat -c copy` leaves uneven timestamps at every join. Any constant-frame-rate
step after that (an export, a filter, a re-encode) then drops or duplicates frames, so flash
frames vanish and the cut drifts. Restamping the concat output with setpts does not fix it.

Fix used here: decode the concat with `-fps_mode passthrough` into a raw-video pipe (no
timestamps survive), re-encode from `-f rawvideo -r <fps>` so every frame gets a clean slot,
then assert that the output frame count equals the sum of the inputs.

Usage:
  python concat_shots.py shot01.mp4 shot02.mp4 ... -o joined.mp4 [--fps 25] [--crf 16] [--no-audio]
  python concat_shots.py --list shots.txt -o joined.mp4     (one path per line)

All segments must share resolution and pixel format. They should share a frame rate. If they don't,
pass --fps; every frame is kept and the timing is re-slotted to that rate.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from fractions import Fraction


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
         "-show_entries", "stream=width,height,r_frame_rate,nb_read_packets",
         "-of", "json", path],
        capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    has_audio = bool(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip())
    return {"w": int(s["width"]), "h": int(s["height"]),
            "fps": Fraction(s["r_frame_rate"]), "frames": int(s["nb_read_packets"]),
            "audio": has_audio}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("segments", nargs="*")
    ap.add_argument("--list", help="text file with one segment path per line")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--fps", help="output frame rate, e.g. 25 or 30000/1001 (default: first segment's)")
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--no-audio", action="store_true")
    a = ap.parse_args()

    segs = list(a.segments)
    if a.list:
        with open(a.list, encoding="utf-8") as f:
            segs += [ln.strip().strip('"') for ln in f if ln.strip() and not ln.startswith("#")]
    if len(segs) < 1:
        sys.exit("no segments given")
    segs = [os.path.abspath(p) for p in segs]
    missing = [p for p in segs if not os.path.isfile(p)]
    if missing:
        sys.exit(f"segment not found: {missing}")

    info = [probe(p) for p in segs]
    w, h = info[0]["w"], info[0]["h"]
    bad = [p for p, i in zip(segs, info) if (i["w"], i["h"]) != (w, h)]
    if bad:
        sys.exit(f"resolution differs from {w}x{h}: {bad} (scale them first)")
    rates = {i["fps"] for i in info}
    fps = Fraction(a.fps) if a.fps else info[0]["fps"]
    if len(rates) > 1 and not a.fps:
        sys.exit(f"segments have mixed frame rates {sorted(map(str, rates))}; pass --fps")
    expected = sum(i["frames"] for i in info)
    audio = (not a.no_audio) and all(i["audio"] for i in info)
    if not a.no_audio and not audio and any(i["audio"] for i in info):
        print("warning: only some segments have audio; output will be silent (mix audio separately)")

    fd, lst = tempfile.mkstemp(suffix=".txt", text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        for p in segs:
            f.write("file '" + p.replace("\\", "/").replace("'", "'\\''") + "'\n")

    try:
        dec = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
             "-map", "0:v:0", "-fps_mode", "passthrough", "-pix_fmt", "yuv420p",
             "-f", "rawvideo", "-"],
            stdout=subprocess.PIPE)
        enc_cmd = ["ffmpeg", "-v", "error", "-y",
                   "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
        if audio:
            enc_cmd += ["-f", "concat", "-safe", "0", "-i", lst, "-map", "0:v", "-map", "1:a:0",
                        "-c:a", "aac", "-b:a", "256k"]
        enc_cmd += ["-c:v", "libx264", "-preset", a.preset, "-crf", str(a.crf), "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", a.out]
        enc = subprocess.Popen(enc_cmd, stdin=dec.stdout)
        dec.stdout.close()
        enc.wait()
        dec.wait()
        if dec.returncode or enc.returncode:
            sys.exit(f"ffmpeg failed (decode {dec.returncode}, encode {enc.returncode})")
    finally:
        os.remove(lst)

    got = probe(a.out)["frames"]
    status = "OK" if got == expected else "MISMATCH"
    print(f"{status}: {len(segs)} segments, {expected} frames in, {got} frames out, {fps} fps -> {a.out}")
    if got != expected:
        sys.exit(1)


if __name__ == "__main__":
    main()
