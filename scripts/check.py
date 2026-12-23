"""Check a finished render: check.py VIDEO --project WS/my-reel.json"""
import argparse, json, re, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common import ff, probe

p = argparse.ArgumentParser(); p.add_argument("video"); p.add_argument("--project", required=True); a = p.parse_args()
d = json.loads(Path(a.project).read_text("utf-8")); v = Path(a.video); info = probe(v)
starts, at = [], 0
for s in d["scenes"]: starts.append(at); at += s["frames"]
fps = d.get("fps", 30); bad = []
if abs(info["duration"] - at / fps) > 0.2: bad.append(f"length is {info['duration']:.2f}s, project says {at / fps:.2f}s")


def decode(): return subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), "-f", "null", "-"], capture_output=True, text=True).stderr.strip()
def sheet(): ff("-i", v, "-vf", f"fps={27 / info['duration']:.5f},scale=216:-2,tile=9x3", "-frames:v", "1", v.with_suffix(".sheet.png"))
def cuts():  # the first 3 frames of each shot, where gaps and black edges hide
    pick = "+".join(f"between(n,{s},{s + 2})" for s in starts[1:13])
    if pick: ff("-i", v, "-vf", f"select='{pick}',scale=180:-2,tile=9x4", "-fps_mode", "vfr", "-frames:v", "1", v.with_suffix(".cuts.png"))
def black(): return re.findall(r"black_start:[\d.]+ black_end:[\d.]+", ff("-i", v, "-an", "-vf", "blackdetect=d=0.05:pix_th=0.05", "-f", "null", "-"))
def loud():
    log = ff("-i", v, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-").rsplit("Summary:", 1)[-1]
    return re.findall(r"I:\s+(\S+ LUFS)", log) + re.findall(r"Peak:\s+(\S+ dBFS)", log)


with ThreadPoolExecutor(3) as ex:
    de, bl, lo = ex.submit(decode), ex.submit(black), ex.submit(loud) if info["audio"] else None
    sh, cu = ex.submit(sheet), ex.submit(cuts)
sh.result(); cu.result()
if de.result(): bad.append("decode errors: " + de.result()[:300])
if bl.result(): bad.append("black frames: " + ", ".join(bl.result()[:5]))
print(f"{info['video']['width']}x{info['video']['height']}, {info['duration']:.2f}s, loudness {lo.result() if lo else 'no audio'}")
print("Look at:", v.with_suffix(".sheet.png"), "and", v.with_suffix(".cuts.png"))
if bad: raise SystemExit("PROBLEMS: " + "; ".join(bad))
print("No technical problems found")
