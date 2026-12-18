---
name: ai-video-editor
description: Claude Code as a video editor for short-form talking-head videos (TikTok, Reels, Shorts) and code-built launch films. Sets up the workspace (video-use, FFmpeg, HyperFrames, Remotion, yt-dlp, earshot, local Whisper), learns an editing style from 5 reference videos, edits raw footage, runs a click-a-frame review player on localhost:4747 whose notes become standing rules, and exports per platform with a hook and captions. Use when the user wants to set up the AI video editor, edit raw footage into a short, teach Claude an editing style, apply review notes, or export a final cut.
---

# AI video editor

A six-step loop, built from a public "Claude AI video editor set-up" guide and adapted to run free and
locally (no paid APIs):

1. **Workspace**: one folder, opened in Claude Code.
2. **Tools**: video-use (cuts pauses and mistakes), FFmpeg (cut and render), HyperFrames + Remotion
   (motion graphics), yt-dlp (fetch reference videos), earshot (sound effects).
3. **Transcription**: local faster-whisper by default. ElevenLabs Scribe only if the user supplies a key.
4. **Style**: study 5 reference videos and write an editing-style skill.
5. **Review**: Claude cuts, the user clicks frames and leaves notes in the review player, Claude applies
   them all in one pass, and each note becomes a rule in `rules.md`.
6. **Export**: approve, then per-platform files plus a written hook and captions.

Paths below: `WS` = the workspace folder (ask the user where; it needs a few GB free for tools and footage),
`PY` = `WS/tools/.venv/Scripts/python`
(`bin/python` off Windows), `S` = this skill's `scripts/` folder, `H` = `WS/tools/video-use/helpers`.

## Steps 1-3: set up or repair

Needs Git, Python 3.10+, FFmpeg on PATH and Node.js 22+ (for HyperFrames and Remotion). The checklist below reports
any that are missing; help the user install them rather than working around them.

```
python S/setup_workspace.py <WS>
```

It is safe to re-run, and it also updates the tools. It creates `raw/ references/ exports/ review/ tools/`, clones the
four repos into `tools/`, builds `tools/.venv`, links all third-party skills into `WS/.claude/skills/`,
writes `CLAUDE.md`, `.claude/settings.json` (`PYTHONUTF8=1`) and `rules.md`, and ends with a checklist made
from real commands. Report the checklist. Then tell the user to open `WS` in Claude Code (Code tab, Local) so the
project skills load.

How this setup differs from the original guide, and why:
- **The tool skills are project-local, not separate plugin installs.** HyperFrames (9 skills), Remotion (14),
  earshot (2) and video-use load only inside `WS`, so they add no context cost anywhere else.
- **There is no ElevenLabs key.** `S/transcribe_local.py` writes Scribe-shaped JSON, so video-use's helpers
  run unchanged. Whisper can drop some "um"s, and every word is tagged `speaker_0` (there is no
  diarization). Use `H/transcribe.py` (Scribe) only if the user gives a key. Never create the account or paste
  the key for them.
- **HyperFrames is cloned without its git-LFS test media** (sparse `skills/` checkout). A full clone pulls
  several GB of test media.
- **One upstream fix is re-applied after every pull**: video-use `render.py` passes the subtitles path to
  ffmpeg with backslashes, which breaks on Windows. The setup script patches it to `as_posix()`.

## Step 4: learn an editing style

1. References go in `WS/references/<style-name>/`: five of the user's own videos, or five from a creator
   whose style they want. If the user gives URLs, fetch them with
   `PY -m yt_dlp -o "references/<style-name>/%(id)s.%(ext)s" <url>`. Only download URLs the user gave you.
2. `PY S/study_style.py references/<style-name>`. This gives per-video `stats.json` (cuts, shot length, cuts in
   the first 3 s, WPM, first-word time, pauses, LUFS) and `hook.jpg`, `cuts.jpg` and `strip.jpg`, plus
   `_study/summary.md`.
3. **Open every jpg.** The numbers show pace. The pictures show zoom punch-ins, caption style
   (size, case, words per card, position, highlight colour), b-roll, screen recordings, pop-in graphics, colour and
   framing. A style skill written from the numbers alone is wrong.
4. Write `WS/.claude/skills/<style-name>-style/SKILL.md` (use `my-editing-style` for the user's own style), with
   these sections:
   **Pacing** (target shot length, how hard pauses get cut, WPM), **Hooks** (first 3 s: first word at, on-screen
   hook text, cuts), **Zooms** (punch-in frequency and size, on which words), **Captions** (style, so that
   render.py's `SUB_FORCE_STYLE` or an overlay can match it), **Graphics** (what pops in, when, made with what:
   HyperFrames, Remotion or PIL), **Sound** (music bed, SFX on cuts and pop-ins, made with earshot),
   **Numbers** (the medians table). Give it a description that names the style, so it triggers in `WS`.
5. Show the user the skill and ask what's off before using it.

## Edit a video

Footage goes in `WS/raw/<project>/`. video-use's rules apply in full: read `WS/.claude/skills/video-use/SKILL.md`
(its 12 Hard Rules are non-negotiable).

1. Read `WS/rules.md` and the style skill. Rules beat style where they conflict.
2. `PY S/transcribe_local.py raw/<project>` (cached), then `PY H/pack_transcripts.py --edit-dir raw/<project>/edit`.
3. Inventory and converse as video-use describes. Propose the strategy in plain English and **wait for the OK**.
4. Write `raw/<project>/edit/edl.json`. Graphics go in parallel sub-agents per video-use (HyperFrames or Remotion
   inside `edit/animations/slot_N/`, using `npx` there). SFX:
   `tools/.venv/Scripts/earshot make "<words>" -o raw/<project>/edit/sfx/<name>.wav`.
5. Render each version to its own file so older versions stay playable:
   `PY H/render.py raw/<project>/edit/edl.json -o raw/<project>/edit/v<N>.mp4 --build-subtitles` (`--preview` for drafts).
6. Self-evaluate as video-use says (timeline_view at every cut, ebur128), and only then:
   `PY S/review.py --workspace WS add-version <project> raw/<project>/edit/v<N>.mp4 --edl raw/<project>/edit/edl.json --summary "<what changed>"`
7. Start the player with `PY S/review.py --workspace WS serve` as a background command (or a preview/launch
   config, if the app has one). Give the user `http://localhost:4747/?p=<project>`. The player fits 9:16, 16:9 and 1:1.

## Step 5: review notes ("apply my review notes for X")

The user clicks a frame and writes a note with a tag (cut, caption, graphic, zoom, sound, pacing). **Send to
Claude** marks the notes submitted.

1. `PY S/review.py --workspace WS pending <project>` lists each note with its output time, the source clip, the
   source time and the words spoken there (the bracketed word is under the playhead). Use those numbers. Don't
   re-watch.
2. Apply **all** notes in one EDL/overlay pass, render `v<N+1>.mp4`, self-eval, `add-version`, then
   `review.py applied <project> <ids...> --version <N+1>`. The open player picks up the new version within seconds.
3. **Learn.** For each note, add one line to `WS/rules.md` that states the general rule behind it, with its source:
   `- Start every segment on the first word; no breath before it. (demo v1, 0:06)`.
   Skip notes that only make sense for this one video's content, and merge new rules into existing ones rather than
   piling up duplicates. Tell the user which rules you added. When rules.md contradicts the style skill, the rule
   wins. Fold settled rules into the style skill now and then.

## Films built from scratch

Not every job is cutting a talking head. A launch film or event opener built from a VO, footage and kinetic type
(for example with the `saas-launch-trailer-style` skill) still uses the review loop and export. Render each version to
its own file, `add-version` it without `--edl`, and read notes by output time. Export at the film's own aspect
with `--size`. When the film is assembled from per-shot segments, join them with
`PY S/concat_shots.py shot01.mp4 shot02.mp4 ... -o raw/<project>/edit/v<N>.mp4`, never `-f concat -c copy`
(see Known gotchas). It exits non-zero if a single frame is lost.

## Step 6: approve and export

The user clicks **Approve** in the player and picks platforms. Then:

1. `PY S/export.py <project> --workspace WS [--size 1920x1080]` makes `exports/<project>/<project>_<platform>.mp4`: 1080x1920 by default, H.264
   CRF 18, aac_mf 192k, two-pass loudnorm to -14 LUFS / -1.5 dBTP, faststart, plus `export.json`. It warns past
   3 min for Reels and Shorts.
2. Write `exports/<project>/post.md` from the transcript, the style skill and rules.md: **Hook** (the first spoken
   line and the on-screen hook text), **Instagram** caption plus 3-5 hashtags, **TikTok** caption, **YouTube Shorts**
   title (100 characters or fewer) and description. Write it in the creator's voice, not generic social copy. Burned-in captions
   are already in the video from `--build-subtitles`.

## Known gotchas

- Windows: set `PYTHONUTF8=1` (the workspace settings do this) or video-use crashes printing `→` on cp1252.
- Some PyAV versions break faster-whisper's own decoder (`metadata_errors` TypeError), so transcribe_local reads
  audio through ffmpeg instead. Without the CUDA libraries (cublas64_12) Whisper falls back to CPU, about 4x
  realtime with `small`. That is expected, not an error.
- Windows: ffmpeg `drawtext` needs an explicit `fontfile` (no fontconfig). study_style handles this.
- Film grain makes H.264 balloon (CRF 17 gave 83 Mbps on a grainy 1080p film). For grain-heavy work, cap it with
  `-tune grain -maxrate 40M -bufsize 80M`.
- **Concat drift.** Joining per-shot segments with `ffmpeg -f concat -c copy` leaves uneven timestamps at the
  joins. Every constant-frame-rate step after that (export, filters, re-encode) drops or duplicates frames:
  one-frame flashes vanish and cuts slide off the beat. Restamping the concat output with `setpts` does not fix it.
  Use `S/concat_shots.py`. It decodes the concat with `-fps_mode passthrough` into a raw-video pipe,
  re-encodes from `-f rawvideo -r <fps>`, and asserts that output frames = the sum of input frames. If you hand-roll
  a join, do the same and check the frame count.
- Setup puts pip's temp files and the venv on the workspace drive, so a nearly full system drive is fine.
