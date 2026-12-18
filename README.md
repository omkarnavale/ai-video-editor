# AI video editor for Claude Code

A Claude Code plugin that turns Claude into a video editor running on your own machine with free tools.

- **Cuts your footage.** Local transcription, pause and mistake removal, captions, motion graphics and sound effects.
- **Review by clicking frames.** A browser player at `localhost:4747`: click any frame, leave a note, and Claude applies
  every note in one pass.
- **Learns as you go.** Each note becomes a standing rule in your workspace's `rules.md`, so the next edit already
  follows it.
- **Learns styles.** Give it five videos you like and it writes their editing style up as a reusable skill. One style
  ships with it: a "Netflix trailer" look for product-launch films.
- **Exports per platform.** Reels, TikTok, Shorts or 16:9, loudness-normalised, with a written hook and captions.

No paid API keys are needed. Transcription runs locally with Whisper.

## Install

You need Claude Code, plus Git, Python 3.10+, FFmpeg on your PATH and Node.js 22+, and a few GB free on the drive
where the workspace will live.

In Claude Code:

```
/plugin marketplace add omkarnavale/ai-video-editor
/plugin install ai-video-editor@ai-video-editor
```

Then ask Claude: *"Set up the AI video editor in D:\Video\editor"* (any folder you like). It downloads the tools into
that folder, builds a Python environment there and prints a checklist of anything missing. Open that folder in Claude
Code afterwards: the video tools' own skills only load there.

See [plugins/ai-video-editor/README.md](plugins/ai-video-editor/README.md) for the full walkthrough.

## Third-party tools and their licences

This plugin does not bundle these tools. The setup step downloads each one from its own source onto your machine,
and each comes under its own licence:

| Tool | What it does here | Licence |
|---|---|---|
| [video-use](https://github.com/browser-use/video-use) | cuts pauses and mistakes, renders | MIT |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | HTML/GSAP motion graphics | Apache 2.0 |
| [Remotion Claude Code plugin](https://github.com/remotion-dev/claude-code-plugin) | Remotion skills | MIT |
| [Remotion](https://www.remotion.dev) (installed when you build a Remotion graphic) | React motion graphics | **Remotion License**: free for individuals and small teams; larger companies need a paid company licence. [Check the terms](https://www.remotion.dev/docs/license) before using it commercially. |
| [earshot](https://github.com/Leonxlnx/earshot) | sound effects | MIT |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | fetches reference videos | Unlicense |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | local transcription | MIT |
| [FFmpeg](https://ffmpeg.org) | cutting and encoding (you install it) | LGPL/GPL |

Only download reference videos you have the right to use, and don't reuse other people's footage in your own films.

## Licence

[MIT](LICENSE). This covers the plugin's own skills, scripts and player. The tools listed above keep their own licences.
