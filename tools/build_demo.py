"""Build a static Comi playground from public files only, without dev dependencies."""
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "demo"


def main():
    frames = ROOT / "frames3d"
    clips = json.loads((frames / "animation.json").read_text(encoding="utf8"))["clips"]
    assets = {name for clip in clips.values() for name in clip["frames"]} | {"fall_0"}
    target = OUT / "frames3d"
    target.mkdir(parents=True, exist_ok=True)
    for name in assets:
        if not name.isidentifier():
            raise ValueError(name)
        shutil.copyfile(frames / (name + ".png"), target / (name + ".png"))
    shutil.copyfile(frames / "animation.json", target / "animation.json")
    for name in ("index.html", "player.js", "sky.js", "style.css", "cover.png"):
        shutil.copyfile(ROOT / "demo" / name, OUT / name)
    (OUT / ".nojekyll").touch()
    print(f"Built {len(assets)} sprites in {OUT}")


if __name__ == "__main__":
    main()
