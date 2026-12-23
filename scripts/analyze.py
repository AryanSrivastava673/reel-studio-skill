"""Break a reference video into sheets and numbers: analyze.py REF --workspace WS"""
import argparse, json, re, statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common import ff, probe, transcribe

p = argparse.ArgumentParser()
p.add_argument("video"); p.add_argument("--workspace", required=True)
p.add_argument("--threshold", type=float, default=0.2, help="scene-cut sensitivity; lower finds more")
p.add_argument("--model", default="base.en"); p.add_argument("--language")
a = p.parse_args()
info = probe(a.video); L = info["duration"]
out = Path(a.workspace) / "out" / ("ref-" + re.sub(r"\W+", "-", Path(a.video).stem)); out.mkdir(parents=True, exist_ok=True)


def cuts():
    log = ff("-i", a.video, "-an", "-vf", f"scale=320:-2,select='gt(scene,{a.threshold})',showinfo", "-f", "null", "-")
    return [round(float(x), 3) for x in re.findall(r"pts_time:([\d.]+)", log)]


def sheet(name, vf, *seek):
    ff(*seek, "-i", a.video, "-an", "-vf", vf, "-frames:v", "1", out / name)


with ThreadPoolExecutor(3) as ex:
    c = ex.submit(cuts)
    ex.submit(sheet, "overview.png", f"fps={40 / L:.5f},scale=240:-2,tile=8x5")
    ex.submit(sheet, "opening.png", "fps=6,scale=300:-2,tile=6x4", "-t", "4")
    w = ex.submit(transcribe, a.video, a.workspace, a.model, a.language, True) if info["audio"] else None
c = c.result(); words = w.result() if w else []
if c:  # consecutive frames around a middle cut show how the motion moves
    sheet("motion.png", "scale=240:-2,tile=8x3", "-ss", f"{max(0, c[len(c) // 2] - 0.1):.3f}")
gaps = [b - x for x, b in zip(c, c[1:]) if b - x > 0.06]
r = {"duration": L, "size": [info["video"]["width"], info["video"]["height"]], "fps": info["video"]["r_frame_rate"],
     "cuts": c, "transcript": " ".join(x["t"] for x in words), "words": words}
if len(gaps) > 3:
    mid = statistics.median(gaps); m = statistics.fmean([g for g in gaps if abs(g - mid) < 0.3 * mid]); bpm = 60 / m
    while bpm > 160: bpm /= 2
    while bpm < 80: bpm *= 2
    r["cut_interval"] = round(m, 4)
    r["regular"] = statistics.pstdev(gaps) < 0.15 * m
    r["bpm_if_cut_to_beat"] = round(bpm, 1)
(out / "analysis.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), "utf-8")
print(json.dumps({k: v for k, v in r.items() if k != "words"}, ensure_ascii=False)); print("Look at the sheets in", out)
