"""Free, offline stand-in for video-use's ElevenLabs Scribe transcriber.

Runs faster-whisper locally and writes Scribe-shaped JSON (word / spacing entries
with start, end, speaker_id) to <edit_dir>/transcripts/<stem>.json, so
video-use's pack_transcripts.py, timeline_view.py and render.py read it unchanged.

Cached like the original: an existing transcript is never redone unless --force.

Usage:
    python transcribe_local.py <video_or_folder> [--edit-dir DIR] [--model small]
                               [--language en] [--force]

Notes:
- Whisper drops some fillers ("um", "uh"). The initial prompt below is written
  with fillers in it, which makes Whisper keep most of them. Still check
  takes_packed.md against a timeline_view before trusting a filler cut.
- No diarization: every word is speaker_0. Fine for one-person talking heads.
- Tries the GPU first and falls back to CPU int8 if CUDA libraries are missing.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mts", ".wav", ".mp3", ".m4a"}

FILLER_PROMPT = (
    "Um, so, uh, I was like, you know, thinking... Hmm. Okay, uh, so basically, "
    "um, I mean, right, uh-huh."
)

FILLERS = {"um", "uh", "erm", "er", "ah", "hmm", "mm", "uh-huh", "mhm", "like"}


def load_model(name: str):
    from faster_whisper import WhisperModel

    for device, ctype in (("cuda", "float16"), ("cpu", "int8")):
        try:
            m = WhisperModel(name, device=device, compute_type=ctype)
            # Touch the backend so a missing cuBLAS shows up now, not mid-file.
            # transcribe() is lazy, so run the encoder directly.
            m.detect_language(np.zeros(16000 * 2, dtype=np.float32))
            print(f"whisper {name} on {device}", file=sys.stderr)
            return m
        except Exception as e:  # noqa: BLE001
            print(f"  {device} unavailable ({str(e)[:80]})", file=sys.stderr)
    sys.exit("could not load faster-whisper on GPU or CPU")


def read_audio(src: Path) -> np.ndarray:
    # Read via ffmpeg -> wav -> numpy. faster-whisper's own decoder breaks on
    # some PyAV versions (metadata_errors TypeError), so never hand it a path.
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:a:0", "-vn",
             "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)],
            check=True,
        )
        with wave.open(str(wav)) as w:
            pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return pcm.astype(np.float32) / 32768.0


def to_scribe(segments, language: str) -> dict:
    words: list[dict] = []
    prev_end = None
    for seg in segments:
        for w in seg.words or []:
            text = w.word.strip()
            if not text:
                continue
            start, end = round(float(w.start), 3), round(float(w.end), 3)
            if prev_end is not None and start > prev_end:
                words.append({"text": " ", "start": prev_end, "end": start,
                              "type": "spacing", "speaker_id": "speaker_0"})
            entry = {"text": text, "start": start, "end": end, "type": "word",
                     "speaker_id": "speaker_0", "logprob": round(float(w.probability), 3)}
            if text.lower().strip(",.?!") in FILLERS:
                entry["filler"] = True
            words.append(entry)
            prev_end = end
    full = " ".join(w["text"] for w in words if w["type"] == "word")
    return {"language_code": language, "language_probability": 1.0, "text": full,
            "words": words, "engine": "faster-whisper (local)"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("--edit-dir", type=Path)
    ap.add_argument("--model", default="small")
    ap.add_argument("--language", default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    src = a.src.resolve()
    files = sorted(p for p in src.iterdir() if p.suffix.lower() in VIDEO_EXT) if src.is_dir() else [src]
    if not files:
        sys.exit(f"no media in {src}")
    base = src if src.is_dir() else src.parent
    edit_dir = (a.edit_dir or base / "edit").resolve()
    out_dir = edit_dir / "transcripts"
    out_dir.mkdir(parents=True, exist_ok=True)

    todo = [f for f in files if a.force or not (out_dir / f"{f.stem}.json").exists()]
    for f in files:
        if f not in todo:
            print(f"cached  {f.name}")
    if not todo:
        return
    model = load_model(a.model)
    for f in todo:
        audio = read_audio(f)
        segs, info = model.transcribe(
            audio, language=a.language, word_timestamps=True, vad_filter=False,
            initial_prompt=FILLER_PROMPT, condition_on_previous_text=False,
        )
        data = to_scribe(list(segs), info.language)
        (out_dir / f"{f.stem}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        n = sum(1 for w in data["words"] if w["type"] == "word")
        print(f"wrote   {f.name}: {n} words, {len(audio)/16000:.1f}s -> {out_dir / (f.stem + '.json')}")


if __name__ == "__main__":
    main()
