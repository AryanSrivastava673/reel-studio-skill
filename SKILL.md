---
name: reel-studio
description: Make and edit finished videos on the local machine with FFmpeg, Remotion, Whisper and Blender. Use whenever the user wants a reel, short, TikTok, promo, montage, photo edit, talking-head cut, captions, silence removal, beat-synced cuts, animated text or a 3D title, or says things like "make a video like this one", "edit these clips", "turn my photos into a reel" or "here's my plan/script, make the video", even if they name no tool. Works from a reference video, a written plan, raw clips, photos, or any mix.
---

# Reel Studio

Turn a reference, a plan, clips or photos into a rendered video. Every video is one JSON project file that `template/src/index.jsx` draws, so an edit is a change to data, not new code.

`SKILL` below is this folder. `WS` is the workspace holding the installed tools, media and renders. Keep media out of `SKILL`: it is a git repository.

## 1. Find or create the workspace

Ask where the workspace is, or look for a folder with `config.json` and `node_modules/remotion`. If there is none, create one:

```
python SKILL/scripts/setup.py WS [--blender PATH] [--model base]
```

It needs FFmpeg, Node and Python, and about 3 GB. Check free space on **every** drive and prefer the roomiest; use a short path on Windows. The setup downloads packages, a headless browser and a speech model, so get the user's OK first. Look for an existing Blender on all drives before suggesting a download; it is only needed for 3D.

Run the other scripts with the workspace's Python (`WS/.venv/Scripts/python.exe`, or `WS/.venv/bin/python`).

## 2. Work out the starting point

| The user has | Do this |
|---|---|
| A reference video | Step 3, then list exactly which media you need from them |
| Raw talking clips | `prep.py` (step 4), then style the project it writes |
| Photos or b-roll | Copy into `WS/public/NAME/` and write the project by hand |
| A plan or script | Turn it into a shot list with timings, confirm it, then build scenes |

Settle the shape (9:16, 4:3, 16:9), length, text and music if they are not clear. Assume sensible defaults for the rest.

## 3. Study a reference

```
PY SKILL/scripts/analyze.py REF --workspace WS
```

Look at all the sheets it writes, because numbers alone miss the idea of the edit: `overview.png` shows structure, `opening.png` the hook, `motion.png` consecutive frames around a cut. Use `cut_interval` and `bpm_if_cut_to_beat` for rhythm. The scene detector also counts hard zoom steps as cuts.

Describe the recipe in plain words, say what will differ, and list the media needed. Copy the style, not the reference's footage, logo, script or music.

## 4. Cut talking clips

```
PY SKILL/scripts/prep.py CLIP [CLIP ...] --workspace WS --name NAME [--bpm 120] [--crop-x 0.5] [--fix "heard=correct"]
```

This removes silences, crops, times every word and writes `WS/NAME.json`. **Proofread the transcript it prints**: small speech models mishear words, and a wrong caption is the most visible mistake in a reel. Correct with `--fix`, or use a larger `--model`. For languages other than English use `--model small --language hi` (or the right code). The crop is fixed, so look at frames to be sure the speaker stays inside it.

`--bpm` stretches shots to the beat grid. It lines up with real music only if the track has that tempo and starts on a beat; trim the track's start to fit.

## 5. Build the project

Read `references/project-format.md` for all fields and examples, including the nested photo zoom. Edit `WS/NAME.json`; change `WS/src/index.jsx` only for an effect the format cannot express.

For a 3D title:

```
BLENDER -b --factory-startup --python-exit-code 1 -P SKILL/scripts/title3d.py -- --lines "STOP|SCROLLING" --at 0,8 --out WS/public/NAME/title
```

`BLENDER` is in `WS/config.json`. Test one frame with `--only 20` first. If the title repeats what the captions say, set `"captions": false` on that scene.

Choices that hold up:
- Keep text between about 12% and 75% of the height; apps cover the rest with their buttons.
- Put bright graphics on a dimmed background (`dim`), or they vanish into it.
- Use one or two effects per shot, and match them to the words or the beat.
- For nested zooms, choose each slot by looking at the photo so it does not cover a face.

## 6. Render and check

```
PY SKILL/scripts/render.py WS/NAME.json --still 45       # one frame
PY SKILL/scripts/render.py WS/NAME.json --frames 0-59    # one section
PY SKILL/scripts/render.py WS/NAME.json --draft          # everything, half size
PY SKILL/scripts/render.py WS/NAME.json                  # final, about -14 LUFS
PY SKILL/scripts/check.py WS/out/NAME.mp4 --project WS/NAME.json
```

Work up from stills to a draft to the final, because a full render takes minutes. `check.py` finds technical faults only, so open both images it writes. `cuts.png` shows the first frames of each shot, where black strips and half-placed graphics hide.

You cannot watch or hear the result as a viewer does. Tell the user what you checked, and ask them to judge the feel and sound. For a new style, show the first 5 to 10 seconds before finishing the rest.

## Limits

No face tracking, automatic filler-word removal, masking or trend lookup. Use music and media the user has the right to use. Remotion needs a paid licence for larger companies.
