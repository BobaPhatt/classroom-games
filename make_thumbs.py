"""Make a preview picture for every game, for the cards on index.html.

Run from this folder after adding games (needs Google Chrome and cwebp):
    python3 make_thumbs.py          # only games without a preview yet
    python3 make_thumbs.py --all    # redo every preview
Then run make_index.py.

Each game opens offline in headless Chrome at 1280x720. Its first screen is
saved as thumbs/<class>/<folder>/<game>.webp, 480 pixels wide.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLASSES = ["Nursery", "Pre-K", "K1", "K2", "K3"]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def games():
    for cls in CLASSES:
        base = os.path.join(HERE, cls)
        for root, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d != "assets" and not d.startswith("."))
            for f in sorted(files):
                if f.lower().endswith(".html") and root != base:
                    yield os.path.relpath(os.path.join(root, f), HERE)


def thumb_path(rel):
    return os.path.join(HERE, "thumbs", os.path.splitext(rel)[0] + ".webp")


def shoot(rel, tmp):
    png = os.path.join(tmp, "shot.png")
    if os.path.exists(png):
        os.remove(png)
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio",
         "--user-data-dir=" + os.path.join(tmp, "profile"),
         "--proxy-server=127.0.0.1:9", "--virtual-time-budget=5000",
         "--window-size=1280,720", "--screenshot=" + png,
         "file://" + os.path.join(HERE, rel)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90,
    )
    if not os.path.exists(png):
        return False
    out = thumb_path(rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["cwebp", "-quiet", "-q", "72", "-resize", "480", "270", png, "-o", out], check=True)
    return True


if __name__ == "__main__":
    redo = "--all" in sys.argv
    made, failed = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        for rel in games():
            if not redo and os.path.exists(thumb_path(rel)):
                continue
            try:
                ok = shoot(rel, tmp)
            except subprocess.TimeoutExpired:
                ok = False
            if ok:
                made += 1
                print("ok  ", rel)
            else:
                failed.append(rel)
                print("FAIL", rel)
    print(f"made {made}, failed {len(failed)}")
