"""Doubao personal plugin. No network, prompt logging or approval decisions."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import runpy
from datetime import datetime, timezone

EVENTS = {"UserPromptSubmit": "turn.started", "PreToolUse": "tool.started",
          "PostToolUse": "tool.finished", "Stop": "turn.ended"}


def mark(stage):
    if os.environ.get("PLUGIN_DATA"):
        try:
            folder = Path(os.environ["PLUGIN_DATA"])
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "comi-hook-state").write_text(stage, encoding="utf-8")
        except OSError:
            pass


def report():
    mark("python")
    data = json.load(sys.stdin.buffer)
    kind = EVENTS[data["hook_event_name"]]
    session = data["session_id"]
    if isinstance(session, int):
        session = str(session)
    if not isinstance(session, str) or not session:
        return
    home = runpy.run_path(str(Path(__file__).with_name("comi_home.py")))
    directory = Path(home["env"]("COMI_BRIDGE_DIR") or home["subdir"]("events"))

    uid = os.urandom(16).hex()
    event = dict(version=1, source="doubao-work", kind=kind, event_id=uid,
                 timestamp=datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                 session_id=hashlib.sha256(session.encode()).hexdigest())
    try:
        directory.mkdir(parents=True, exist_ok=True)
        tmp = directory / (uid + ".tmp")
        tmp.write_text(json.dumps(event), encoding="utf-8")
        tmp.replace(directory / f"{time.time_ns():019d}-doubao-work-{uid}.json")
        mark("delivered")
    except OSError:
        if os.environ.get("PLUGIN_DATA"):
            mark("inbox-unavailable")


if __name__ == "__main__":
    try:
        report()
    except Exception:
        mark("failed")
