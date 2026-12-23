"""End-to-end check on generated media: <workspace python> tests/smoke.py WORKSPACE"""
import json, subprocess, sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve(); S = Path(__file__).resolve().parent.parent / "scripts"; sys.path.insert(0, str(S))
from common import ff

m = ws / "public" / "smoke"; m.mkdir(parents=True, exist_ok=True)
run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True)
# 6s landscape clip with sound at 0.5-1.5, 3-4 and 5-5.7s: must become exactly 3 shots
ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=6", "-f", "lavfi", "-i", "sine=f=300:d=6", "-af",
   "volume='between(t,0.5,1.5)+between(t,3,4)+between(t,5,5.7)':eval=frame", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", m / "raw.mp4")
run(S / "prep.py", m / "raw.mp4", "--workspace", ws, "--name", "smoke", "--bpm", "120")
f = ws / "smoke.json"; d = json.loads(f.read_text("utf-8"))
assert len(d["scenes"]) == 3, d["scenes"]
assert all(s["frames"] % 15 == 0 for s in d["scenes"]), "shots must end on the beat"
for i, c in enumerate(["0xcc3344", "0x3377cc", "0x33aa66"]):
    ff("-f", "lavfi", "-i", f"gradients=s=1080x1920:c0={c}:c1=0x111122:d=1", "-frames:v", "1", m / f"p{i}.png")
d["scenes"][1].update(transition="whip", shake=18, punch=[{"at": 6, "by": 0.4}])
d["scenes"].append({"type": "nested", "stepSeconds": 0.1, "frames": 27, "photos": [
    {"src": "smoke/p0.png"}, {"src": "smoke/p1.png", "slot": {"x": .7, "y": .25, "w": .3}}, {"src": "smoke/p2.png", "slot": {"x": .3, "y": .7, "w": .3}}]})
d["scenes"].append({"type": "image", "src": "smoke/p1.png", "frames": 20, "dim": .3, "images": [{"src": "smoke/p2.png", "x": .3, "y": .7, "w": .2}],
                    "texts": [{"text": "SMOKE", "anim": "slam"}, {"text": "TEST", "y": .5, "at": 8, "bg": "#ff2e63"}]})
d["captions"] = [{"t": "caption", "s": .1, "e": .4}, {"t": "नमस्ते", "s": .4, "e": .8}]; d["style"] = {"progressBar": True}
f.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
out = ws / "out" / "smoke.mp4"
run(S / "render.py", f, "--draft", "--scale", "0.25", "--out", out); run(S / "check.py", out, "--project", f)
print("SMOKE TEST PASSED")
