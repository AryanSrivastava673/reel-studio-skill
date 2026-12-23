"""Render a project: render.py WS/my-reel.json [--out FILE] [--draft] [--frames 0-59] [--still 45]"""
import argparse, json, os, subprocess, time
from pathlib import Path
from common import ff, probe

p = argparse.ArgumentParser()
p.add_argument("project"); p.add_argument("--out"); p.add_argument("--draft", action="store_true", help="half size, faster encode")
p.add_argument("--frames", help="only this range, e.g. 0-59, to check a change cheaply"); p.add_argument("--still", type=int)
p.add_argument("--scale", type=float); p.add_argument("--concurrency", type=int, default=max(1, min(8, os.cpu_count() or 2)))
p.add_argument("--gl", default="swangle", help="swangle (software) or angle (GPU); time both on a new machine")
a = p.parse_args()
proj = Path(a.project).resolve(); ws = proj.parent; d = json.loads(proj.read_text("utf-8"))
missing = []


def walk(x):
    if isinstance(x, dict):
        if isinstance(x.get("src"), str) and not (ws / "public" / x["src"]).is_file(): missing.append(x["src"])
        if "dir" in x and not (ws / "public" / x["dir"]).is_dir(): missing.append(x["dir"] + "/")
        for v in x.values(): walk(v)
    elif isinstance(x, list):
        for v in x: walk(v)


walk(d)
if missing: raise SystemExit("Missing from public/: " + ", ".join(sorted(set(missing))))
scale = a.scale or (0.5 if a.draft else 1)
base = ["node", "node_modules/@remotion/cli/remotion-cli.js"]
common = [f"--props={proj}", f"--gl={a.gl}", f"--scale={scale}", "--log=error"]


def remotion(*cmd):
    if subprocess.run([*base, *map(str, cmd), *common], cwd=ws).returncode: raise SystemExit("Remotion failed (see above)")


t = time.time()
if a.still is not None:
    out = Path(a.out or ws / "out" / f"{proj.stem}-{a.still}.png").resolve()
    remotion("still", "src/index.jsx", "Reel", out, f"--frame={a.still}")
else:
    tag = "-draft" if a.draft else ""
    out = Path(a.out or ws / "out" / f"{proj.stem}{tag}.mp4").resolve(); tmp = out.with_name(out.stem + ".tmp.mp4")
    extra = ["--muted"] if not d.get("audio") else []
    if a.frames: extra.append(f"--frames={a.frames}")
    remotion("render", "src/index.jsx", "Reel", tmp, f"--concurrency={a.concurrency}", f"--crf={26 if a.draft else 18}", *extra)
    if d.get("audio") and probe(tmp)["audio"]:
        ff("-i", tmp, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
        tmp.unlink()
    else: tmp.replace(out)
print(f"{out} in {time.time() - t:.0f}s")
