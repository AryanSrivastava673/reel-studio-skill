# Project format

A project is `WS/NAME.json`. Files are named relative to `WS/public/`. Times are in **frames** unless noted; `x`, `y` and `w` are fractions of the frame (0 to 1) and mark the centre.

```json
{"fps": 30, "width": 1080, "height": 1920, "scenes": [], "captions": [], "audio": [], "style": {}}
```

Scenes play in order, and the video's length is the sum of their `frames`.

## Scenes

| Field | Meaning |
|---|---|
| `type` | `video`, `image`, `color` or `nested` |
| `frames` | length (required) |
| `src`, `trim` | file, and the first frame to use from a video |
| `position` | crop focus, e.g. `"50% 20%"` |
| `color` | background colour |
| `zoom`, `origin` | `[start, end]` scale (1 or more), and the point it zooms to, e.g. `"50% 35%"` |
| `punch` | `[{"at": 8, "by": 0.3}]`, sudden zooms |
| `beatFrames` | pulse every N frames; 120 BPM at 30 fps is 15 |
| `transition` | how the scene enters: `cut`, `flash`, `whip` or `whip-flash` |
| `shake` | impact shake in pixels, e.g. 18 |
| `dim`, `grade` | darkness 0 to 1, and a CSS filter such as `"contrast(1.08) saturate(1.15)"` |
| `texts` | `{text, at, until, x, y, size, color, bg, rotate, font, anim}`; `anim` is `pop`, `slam`, `fade` or `none` |
| `images` | small pictures: `{src, at, until, x, y, w, rotate, anim}` |
| `sequence` | transparent frames from `title3d.py`: `{"dir": "NAME/title", "count": 30, "offsetY": -0.07}` |
| `captions` | `false` hides captions during this scene |

The original sound of `video` scenes is not played. Add it under `audio`.

## Nested photo zoom

Each photo turns out to be a small picture inside the next.

```json
{"type": "nested", "frames": 151, "stepSeconds": 0.28, "steps": [2.2, 1.45, 1],
 "photos": [{"src": "trip/01.jpg"}, {"src": "trip/02.jpg", "slot": {"x": 0.7, "y": 0.25, "w": 0.28}}]}
```

`slot` is where the **previous** photo sits, so the first photo needs none. `steps` are the zoom levels each photo snaps through. Length in frames is about `photos x steps x stepSeconds x fps`. Two snaps per beat is `stepSeconds = 30 / BPM`. Shrink huge phone photos to about 2400 pixels first.

For a pop-up collage opening, put an `image` scene before it with several `images`, each with its own `at` and `until`.

## Captions, audio and style

- `captions`: `[{"t": "word", "s": 0.98, "e": 1.14}]`, in **seconds** of the finished video. `prep.py` writes these. If you change scene lengths or order, shift them too.
- `audio`: `[{"src": "trip/song.mp3", "volume": 0.2, "at": 0, "trim": 0}]`. About 0.2 suits music under a voice; use 1 alone.
- `style`: `captionY` (0.66), `captionSize` in pixels, `captionWords` (3), `highlight`, `captionColor`, `captionFont`, `uppercase`, `progressBar`.

## Problems already met

| Symptom | Cause and fix |
|---|---|
| Whisper fails with `metadata_errors` | Its audio decoder version differs. The scripts pass samples directly; do the same in new code. |
| Black strip at a transition | The picture moved without extra zoom. `whip` and `shake` compensate; custom moves must too. |
| Rendering is slow | Time `--gl angle` against `swangle` with `--frames 0-29`. Software was over twice as fast on a 4-core PC with a GTX 1050 Ti. |
| Washed-out colours from a phone | The clip is probably HDR. Convert it to SDR with FFmpeg before `prep.py`. |
| Too few or too many cuts | Raise `--noise` to -30 for a noisy room; adjust `--min-silence`. |
| First Blender frame is slow | Shader warm-up, normal once per run. |
