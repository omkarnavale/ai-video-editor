"""Set up (or repair) an AI video editor workspace. Safe to re-run.

    python setup_workspace.py <workspace_dir>

Does steps 1-3 of the setup:
  1. folders: raw/ references/ exports/ review/ tools/
  2. clones into tools/: browser-use/video-use, heygen-com/hyperframes (skills only,
     no LFS test media), remotion-dev/claude-code-plugin, Leonxlnx/earshot;
     `git pull --ff-only` if already there
  3. tools/.venv (inherits system site-packages): video-use deps, earshot, yt-dlp,
     faster-whisper (the free local stand-in for ElevenLabs Scribe)
  4. links every third-party skill into <workspace>/.claude/skills/ so they load
     ONLY when Claude is opened in this folder (no per-turn cost elsewhere)
  5. writes CLAUDE.md, .claude/settings.json (PYTHONUTF8=1) and rules.md if missing
  6. prints a checklist from real commands, not file-existence checks

Everything heavy goes on the workspace's drive (pip temp + no pip cache).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
WIN = os.name == "nt"

REPOS = {
    "video-use": ("https://github.com/browser-use/video-use", None),
    "earshot": ("https://github.com/Leonxlnx/earshot", None),
    "remotion-plugin": ("https://github.com/remotion-dev/claude-code-plugin", None),
    "hyperframes": ("https://github.com/heygen-com/hyperframes", ["/*.md", "/skills/**"]),
}
# skill folders to expose to Claude, relative to tools/
SKILL_SOURCES = ["hyperframes/skills", "remotion-plugin/skills", "earshot/skills"]


def sh(cmd, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def step(msg: str) -> None:
    print(f"\n== {msg}", flush=True)


def clone(tools: Path, env: dict) -> None:
    for name, (url, sparse) in REPOS.items():
        d = tools / name
        if (d / ".git").exists():
            for rel, *_ in PATCHES:  # drop our local patch so the pull applies cleanly
                if rel.startswith(name + "/"):
                    sh(["git", "-C", str(d), "checkout", "--", rel.split("/", 1)[1]], env=env)
            r = sh(["git", "-C", str(d), "pull", "--ff-only", "-q"], env=env)
            print(f"  {name}: {'updated' if r.returncode == 0 else 'pull failed: ' + r.stderr.strip()[:120]}")
            continue
        if sparse:
            sh(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", url, str(d)], env=env)
            sh(["git", "-C", str(d), "sparse-checkout", "set", "--no-cone", *sparse], env=env)
            sh(["git", "-C", str(d), "checkout", "-q"], env=env)
        else:
            sh(["git", "clone", "-q", "--depth", "1", url, str(d)], env=env)
        print(f"  {name}: {'cloned' if d.exists() else 'CLONE FAILED'}")


# Local fixes to upstream code, re-applied after every pull: (file, old, new, why)
PATCHES = [
    ("video-use/helpers/render.py",
     'str(subtitles_path.resolve()).replace(":", r"\\:")',
     'subtitles_path.resolve().as_posix().replace(":", r"\\:")',
     "Windows: backslashes in the subtitles= path are read as filter escapes"),
]


def patch(tools: Path) -> None:
    for rel, old, new, why in PATCHES:
        f = tools / rel
        if not f.exists():
            continue
        s = f.read_text(encoding="utf-8")
        if new in s:
            print(f"  {rel}: already patched")
        elif old in s:
            f.write_text(s.replace(old, new), encoding="utf-8")
            print(f"  {rel}: patched ({why})")
        else:
            print(f"  {rel}: upstream changed, patch not needed or needs a look ({why})")


def venv(tools: Path, env: dict) -> Path:
    v = tools / ".venv"
    py = v / ("Scripts/python.exe" if WIN else "bin/python")
    if not py.exists():
        sh([sys.executable, "-m", "venv", "--system-site-packages", str(v)])
    pkgs = ["-e", str(tools / "video-use"), str(tools / "earshot"), "yt-dlp"]
    if sh([str(py), "-c", "import faster_whisper"]).returncode:
        pkgs.append("faster-whisper")
    r = sh([str(py), "-m", "pip", "install", "-q", *pkgs], env=env)
    print("  pip:", "ok" if r.returncode == 0 else r.stderr.strip()[-400:])
    return py


def link(src: Path, dst: Path) -> None:
    if dst.exists() or dst.is_symlink():
        return
    if WIN:  # a junction needs no admin rights or developer mode
        sh(["cmd", "/c", "mklink", "/J", str(dst), str(src)])
    else:
        dst.symlink_to(src, target_is_directory=True)


def skills(ws: Path, tools: Path) -> list[str]:
    sk = ws / ".claude" / "skills"
    sk.mkdir(parents=True, exist_ok=True)
    names = []
    link(tools / "video-use", sk / "video-use")  # SKILL.md must stay next to helpers/
    names.append("video-use")
    for rel in SKILL_SOURCES:
        base = tools / rel
        for d in sorted(base.iterdir()) if base.exists() else []:
            if (d / "SKILL.md").exists():
                link(d, sk / d.name)
                names.append(d.name)
    return names


CLAUDE_MD = """# AI video editor workspace

This folder is an AI video editor for vertical talking-head videos (9:16, 1080x1920)
for TikTok, Instagram Reels and YouTube Shorts. Follow the `ai-video-editor` skill.

- Python: `tools/.venv/Scripts/python` (Windows) or `tools/.venv/bin/python`.
- Editing helpers: `tools/video-use/helpers/` (read `.claude/skills/video-use/SKILL.md` before editing).
- Workflow scripts: the `scripts/` folder of the `ai-video-editor` skill (load the skill; its base
  directory is given when it loads). Don't hard-code that path: it changes when the plugin updates.
- Transcribe with `transcribe_local.py` (free, local). Use video-use's `transcribe.py` only if
  `ELEVENLABS_API_KEY` is set and the user asks for Scribe.
- Before every edit read `rules.md` and `.claude/skills/my-editing-style/SKILL.md` if it exists.
- Footage: `raw/<project>/`. Work files: `raw/<project>/edit/`. Render each version to
  `raw/<project>/edit/v<N>.mp4` and register it with `review.py add-version`.
- Reference videos for style study: `references/`. Finals: `exports/<project>/`.
"""

RULES_MD = """# Editing rules

Standing rules learned from review notes. Claude adds one line per note that generalises
beyond a single video, and reads this file before every edit. Newest last.

"""


def check(ws: Path, py: Path, names: list[str]) -> None:
    step("checklist")
    tools = ws / "tools"

    def row(ok: bool, label: str, extra: str = "") -> None:
        print(f"  [{'x' if ok else ' '}] {label}{('  ' + extra) if extra else ''}")

    for f in ("raw", "references", "exports", "review"):
        row((ws / f).is_dir(), f"{f}/")
    ff = sh(["ffmpeg", "-version"])
    row(ff.returncode == 0, "FFmpeg", ff.stdout.split("\n")[0][:60] if ff.returncode == 0 else "install ffmpeg")
    node = sh(["node", "-v"], shell=WIN)
    nv = node.stdout.strip()
    row(node.returncode == 0 and int(nv.lstrip("v").split(".")[0] or 0) >= 22, "Node.js 22+ (HyperFrames)", nv)
    h = sh([str(py), str(tools / "video-use/helpers/timeline_view.py"), "--help"])
    row(h.returncode == 0, "video-use helpers")
    e = sh([str(py), "-c", "import earshot;print(earshot.__version__)"])
    row(e.returncode == 0, "earshot", e.stdout.strip())
    y = sh([str(py), "-m", "yt_dlp", "--version"])
    row(y.returncode == 0, "yt-dlp", y.stdout.strip())
    w = sh([str(py), "-c", "import faster_whisper;print(faster_whisper.__version__)"])
    row(w.returncode == 0, "faster-whisper (local transcription)", w.stdout.strip())
    row(bool(os.environ.get("ELEVENLABS_API_KEY")) or (tools / "video-use/.env").exists(),
        "ElevenLabs key (optional)", "not needed: local Whisper is the default")
    row(all((ws / ".claude/skills" / n / "SKILL.md").exists() for n in names), f"{len(names)} project skills linked",
        ", ".join(names))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ws = Path(sys.argv[1]).resolve()
    tools = ws / "tools"
    tmp = tools / ".tmp"
    for f in ("raw", "references", "exports", "review", "tools"):
        (ws / f).mkdir(parents=True, exist_ok=True)
    tmp.mkdir(exist_ok=True)
    env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1", "PIP_NO_CACHE_DIR": "1",
           "TMP": str(tmp), "TEMP": str(tmp), "TMPDIR": str(tmp), "PYTHONUTF8": "1"}

    step("clone tools")
    if not shutil.which("git"):
        sys.exit("git is missing: install Git first")
    clone(tools, env)
    patch(tools)
    step("python environment")
    py = venv(tools, env)
    step("project skills")
    names = skills(ws, tools)
    print("  linked:", ", ".join(names))
    step("workspace files")
    cm = ws / "CLAUDE.md"
    if not cm.exists():
        cm.write_text(CLAUDE_MD, encoding="utf-8")
        print("  wrote CLAUDE.md")
    st = ws / ".claude" / "settings.json"
    if not st.exists():
        st.write_text('{\n  "env": { "PYTHONUTF8": "1" }\n}\n', encoding="utf-8")
        print("  wrote .claude/settings.json")
    if not (ws / "rules.md").exists():
        (ws / "rules.md").write_text(RULES_MD, encoding="utf-8")
        print("  wrote rules.md")
    gi = ws / ".gitignore"
    if not gi.exists():
        gi.write_text("tools/\nraw/\nreferences/\nexports/\n.env\n", encoding="utf-8")
    check(ws, py, names)


if __name__ == "__main__":
    main()
