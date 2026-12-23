"""Raw talking clips -> silence-cut footage, word timings and a starter project.
prep.py CLIP [CLIP ...] --workspace WS --name my-reel [--bpm 120] [--fix "rock lips=raw clips"]"""
import argparse, json, math, re
from pathlib import Path
from common import ff, probe, transcribe

p = argparse.ArgumentParser()
p.add_argument("clips", nargs="+"); p.add_argument("--workspace", required=True); p.add_argument("--name", required=True)
p.add_argument("--size", default="1080x1920"); p.add_argument("--fps", type=int, default=30)
p.add_argument("--crop-x", type=float, default=0.5, help="0 keeps the left edge, 1 the right")
p.add_argument("--noise", type=float, default=-40, help="silence level in dB; raise (e.g. -30) for noisy rooms")
p.add_argument("--min-silence", type=float, default=0.6); p.add_argument("--pad", type=float, default=0.06)
p.add_argument("--bpm", type=float, help="stretch each shot to end on this beat"); p.add_argument("--music", help="file name inside public/")
p.add_argument("--model", default="base.en"); p.add_argument("--language")
p.add_argument("--fix", action="append", default=[], help='transcript correction "heard=correct"')
a = p.parse_args()
if not re.fullmatch(r"[\w-]+", a.name):
    raise SystemExit("--name: use letters, numbers, - and _ only")
ws = Path(a.workspace); W, H = map(int, a.size.split("x"))
pub = ws / "public" / a.name; pub.mkdir(parents=True, exist_ok=True)

shots, pos = [], 0.0
for ci, clip in enumerate(a.clips):
    info = probe(clip); L = info["duration"]
    if not info["audio"]:
        raise SystemExit(f"{clip} has no sound; add it to the project as a plain video scene instead")
    log = ff("-i", clip, "-vn", "-af", f"silencedetect=noise={a.noise}dB:d={a.min_silence}", "-f", "null", "-")
    starts = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    segs, cur = [], 0.0
    for i, s in enumerate(starts):
        if s - cur > 0.2: segs.append((cur, s))
        cur = ends[i] if i < len(ends) else L
    if L - cur > 0.2: segs.append((cur, L))
    for i, (s, e) in enumerate(segs):
        s0 = max(0, s - a.pad); limit = segs[i + 1][0] - a.pad if i + 1 < len(segs) else L
        need = min(e + a.pad, limit) - s0; end = pos + need
        if a.bpm: end = math.ceil((pos + need - 0.02) * a.bpm / 60) * 60 / a.bpm
        f0, f1 = round(pos * a.fps), max(round(pos * a.fps) + 1, round(end * a.fps))
        shots.append({"clip": ci, "src": s0, "take": min((f1 - f0) / a.fps, limit - s0), "frames": f1 - f0}); pos = end
if not shots:
    raise SystemExit("No speech found; try a higher --noise such as -30")

fc = []
for i, s in enumerate(shots):  # a shot that runs out of footage holds its last frame
    d = s["frames"] / a.fps; t = f"start={s['src']:.4f}:duration={s['take']:.4f}"
    fc.append(f"[{s['clip']}:v]trim={t},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H}:(iw-{W})*{a.crop_x}:(ih-{H})/2,setsar=1,fps={a.fps},format=yuv420p,"
              f"tpad=stop_mode=clone:stop_duration={d:.4f},trim=end_frame={s['frames']},setpts=PTS-STARTPTS[v{i}]")
    fc.append(f"[{s['clip']}:a]atrim={t},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
              f"afade=t=in:d=0.015,apad,atrim=duration={d:.5f}[a{i}]")
fc.append("".join(f"[v{i}][a{i}]" for i in range(len(shots))) + f"concat=n={len(shots)}:v=1:a=1[v][a]")
graph = ws / "work" / f"{a.name}.filter"; graph.parent.mkdir(exist_ok=True); graph.write_text(";\n".join(fc), "utf-8")
ff(*[x for c in a.clips for x in ("-i", c)], "-/filter_complex", graph,
   "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-g", "15", pub / "cut.mp4",
   "-map", "[a]", pub / "voice.wav")

words = transcribe(pub / "voice.wav", ws, a.model, a.language)
norm = lambda x: re.sub(r"[^\w']", "", x).lower()
for f in a.fix:
    old, new = (x.split() for x in f.split("=", 1)); i = 0; hit = False
    while i <= len(words) - len(old):
        if [norm(w["t"]) for w in words[i:i + len(old)]] == [norm(o) for o in old]:
            s, e = words[i]["s"], words[i + len(old) - 1]["e"]; k = (e - s) / max(1, len(new)); hit = True
            words[i:i + len(old)] = [{"t": n, "s": round(s + j * k, 3), "e": round(s + (j + 1) * k, 3)} for j, n in enumerate(new)]
            i += len(new)
        else: i += 1
    if not hit: print(f'warning: "{f}" matched nothing')

scenes, at = [], 0
for i, s in enumerate(shots):
    scenes.append({"type": "video", "src": f"{a.name}/cut.mp4", "trim": at, "frames": s["frames"],
                   "zoom": [1, 1.08] if i % 2 == 0 else [1.12, 1.04], "transition": "cut" if i == 0 else "flash"}); at += s["frames"]
audio = [{"src": f"{a.name}/voice.wav", "volume": 1}]
if a.music: audio.append({"src": a.music, "volume": 0.2})
proj = ws / f"{a.name}.json"
if proj.exists(): proj.replace(ws / f"{a.name}.previous.json"); print("kept the old project as", f"{a.name}.previous.json")
proj.write_text(json.dumps({"fps": a.fps, "width": W, "height": H, "scenes": scenes, "captions": words, "audio": audio, "style": {}},
                           indent=1, ensure_ascii=False), "utf-8")
raw = sum(probe(c)["duration"] for c in a.clips)
print(f"{raw:.1f}s raw -> {at / a.fps:.1f}s in {len(shots)} shots; project: {proj}")
print("PROOFREAD:", " ".join(w["t"] for w in words))
