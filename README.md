# Reel Studio

A Claude skill for making videos on your own computer from a reference video, a written plan, raw clips, photos, or a mix.

It uses [FFmpeg](https://ffmpeg.org) for cutting and sound, [Remotion](https://remotion.dev) for captions and motion, [faster-whisper](https://github.com/SYSTRAN/faster-whisper) for speech timing, and optionally [Blender](https://blender.org) for 3D titles.

## Install

You need Git, FFmpeg, Node 18+, Python 3.10+ and about 3 GB of free space.

1. Clone this repository into your Claude skills folder as `reel-studio`:
   - Windows: `git clone <repo-url> "$HOME\.claude\skills\reel-studio"`
   - Mac or Linux: `git clone <repo-url> ~/.claude/skills/reel-studio`
2. Create a workspace on a drive with room: `python scripts/setup.py D:/reel-studio`
3. Test it with the workspace's Python: `D:/reel-studio/.venv/Scripts/python.exe tests/smoke.py D:/reel-studio`

## Use

Start a new Claude Code session and ask, for example:

- "Make a video like `D:\media\reference.mp4` with the photos in `D:\media\trip`"
- "Cut the silences from this clip and add captions"
- "Here's my script, plan the shots and make a 20-second reel"

## What's inside

| Path | Purpose |
|---|---|
| `SKILL.md` | The workflow Claude follows |
| `references/project-format.md` | Every project option, plus known problems |
| `scripts/` | Setup, reference analysis, cutting, 3D titles, rendering, checking |
| `template/` | The Remotion project copied into a workspace |
| `tests/smoke.py` | End-to-end test on generated media |

Footage, renders, models and installed tools stay in the workspace and are ignored by Git. Tested on Windows 10 with Blender 4.5; Mac and Linux are untested. Remotion is free for individuals and small companies; larger ones need a [licence](https://remotion.dev/license).
