"""Create or repair a workspace: python setup.py D:/reel-studio [--blender PATH] [--model base.en]"""
import argparse, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from glob import glob
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEED_GB = 3


def run(name, cmd, cwd):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"{name} failed:\n{(r.stdout + r.stderr)[-2000:]}")
    print(f"ok: {name}", flush=True)


def venv_python(ws):
    return ws / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def find_blender(given):
    if given:
        if not Path(given).is_file():
            sys.exit(f"No Blender at {given}")
        return str(Path(given))
    found = [os.environ.get("BLENDER"), shutil.which("blender"),
             *sorted(glob("C:/Program Files/Blender Foundation/*/blender.exe"), reverse=True),
             "/Applications/Blender.app/Contents/MacOS/Blender"]
    return next((f for f in found if f and Path(f).is_file()), None)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("workspace"); p.add_argument("--blender"); p.add_argument("--model", default="base.en")
    a = p.parse_args()
    ws = Path(a.workspace).resolve()
    missing = [t for t in ("ffmpeg", "ffprobe", "node", "npm") if not shutil.which(t)]
    if missing:
        sys.exit("Install these first: " + ", ".join(missing))
    if os.name == "nt" and len(str(ws)) > 80:
        sys.exit("Choose a shorter path: deep node_modules folders break on long Windows paths.")
    drive = next(d for d in (ws, *ws.parents) if d.exists())
    free = shutil.disk_usage(drive).free / 1e9
    if free < NEED_GB and not (ws / "node_modules").exists():
        sys.exit(f"Only {free:.1f} GB free there; about {NEED_GB} GB is needed. Pick another drive.")
    for d in ("src", "public", "work", "out"):
        (ws / d).mkdir(parents=True, exist_ok=True)
    for f in ("package.json", "package-lock.json", "src/index.jsx"):
        if not (ws / f).exists():  # keep local edits
            shutil.copy(ROOT / "template" / f, ws / f)
    blender = find_blender(a.blender)

    def node():
        if not (ws / "node_modules" / "remotion").exists():
            run("Remotion", [shutil.which("npm"), "ci", "--no-audit", "--no-fund"], ws)
        run("render browser", ["node", "node_modules/@remotion/cli/remotion-cli.js", "browser", "ensure"], ws)

    def python():
        py = venv_python(ws)
        if not py.exists():
            run("Python environment", [sys.executable, "-m", "venv", ws / ".venv"], ws)
        run("Whisper", [py, "-m", "pip", "install", "--no-cache-dir", "-q", "-r", ROOT / "requirements.txt"], ws)
        run("speech model", [py, "-c", "import sys;from faster_whisper import WhisperModel;"
            "WhisperModel(sys.argv[1],device='cpu',compute_type='int8',download_root='models')", a.model], ws)

    with ThreadPoolExecutor(2) as ex:
        jobs = [ex.submit(node), ex.submit(python)]
    errors = [str(j.exception()) for j in jobs if j.exception()]
    if errors:
        sys.exit("\n".join(errors))
    cfg = ws / "config.json"
    old = json.loads(cfg.read_text("utf-8")) if cfg.exists() else {}
    cfg.write_text(json.dumps({**old, "blender": blender or old.get("blender")}, indent=1), "utf-8")
    print("Blender:", blender or old.get("blender") or "not found (only needed for 3D; pass --blender PATH)")
    print("Python for the other scripts:", venv_python(ws))


if __name__ == "__main__":
    main()
