# AI video editor (Claude Code plugin)

This plugin turns Claude Code into a video editor that runs on your own machine with free tools. It has two skills:

- **ai-video-editor** sets up a workspace and runs the whole loop:
  1. Transcribe your footage locally.
  2. Cut out pauses and mistakes.
  3. Add graphics, captions and sound effects.
  4. Review the cut in a browser player, where you click any frame and leave a note.
  5. Export for each platform, with a written hook and captions.

  It can also study five reference videos and write their editing style up as a new skill.
- **saas-launch-trailer-style** is a ready-made style for launch films and event openers in the "Netflix trailer" look:
  a manifesto voiceover, about one cut per second, one word on screen at a time, a faded-film grade, and a quiet reveal at the end.

## What you need first

- Claude Code (the desktop app's Code tab, or the CLI)
- Git, Python 3.10 or newer, FFmpeg on your PATH, and Node.js 22 or newer
- A few GB free on the drive where you put the workspace

You don't need any paid API keys. Transcription runs locally with Whisper.

The setup downloads third-party tools (video-use, HyperFrames, Remotion, earshot, yt-dlp, faster-whisper), each
under its own licence. Remotion in particular needs a paid company licence for larger companies; see the
repository README for the full list.

## Start

1. Install the plugin. In Claude Code run `/plugin marketplace add omkarnavale/ai-video-editor`, then
   `/plugin install ai-video-editor@ai-video-editor`.
2. Ask Claude: *"Set up the AI video editor in D:\Video\editor"* (use any folder you like). Claude runs the setup:
   - it downloads video-use, HyperFrames, Remotion and earshot into the folder's `tools/` subfolder,
   - builds a Python environment there,
   - and prints a checklist. If anything is missing, the checklist names it.
3. Open that folder in Claude Code. The video tools' own skills only load there.
4. Put footage in `raw/<project>/` and ask Claude to edit it. To learn a style, give Claude five video links or files.

The review player runs at http://localhost:4747. Each note you send there becomes a rule in the workspace's
`rules.md`, so the editor follows your feedback on later edits.

## Changes

- **1.0.1**: adds `concat_shots.py`, which joins per-shot segments without dropping or duplicating frames.
  A plain `ffmpeg -f concat -c copy` join used to lose one-frame flashes and push cuts off the beat once the film
  was re-encoded. The script checks the frame count and stops if a single frame is missing.
- **1.0.0**: first release.
