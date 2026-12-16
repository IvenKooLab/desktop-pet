"""Build the private Doubao plugin ZIP without any local paths or settings."""
import json
from pathlib import Path
import zipfile

from status import EVENTS


def build(target):
    handler = dict(type="command", timeout=5,
                   command=('if [ -n "$PLUGIN_DATA" ]; then mkdir -p "$PLUGIN_DATA"; '
                            'echo started > "$PLUGIN_DATA/comi-hook-state"; fi; '
                            'python3 -I "$PLUGIN_ROOT/com.doubao/hooks/scripts/status.py"'),
                   commandWindows='python -I "%PLUGIN_ROOT%\\com.doubao\\hooks\\scripts\\status.py"')
    handler["async"] = False
    hooks = {name: [{"hooks": [handler]}] for name in EVENTS}
    manifest = dict(name="comi-pet", version="1.0.2",
                    description="可米桌宠工作状态联动。仅向本机写入任务状态和会话哈希，不保存对话。")
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("plugin.json", json.dumps(manifest, ensure_ascii=False))
        archive.writestr("com.doubao/hooks/hooks.json", json.dumps(dict(hooks=hooks)))
        archive.write(Path(__file__).resolve().parents[2] / "comi_home.py", "com.doubao/hooks/scripts/comi_home.py")
        archive.write(Path(__file__).with_name("status.py"), "com.doubao/hooks/scripts/status.py")


if __name__ == "__main__":
    build(Path("build/comi-pet.zip"))
