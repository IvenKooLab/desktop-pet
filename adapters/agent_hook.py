"""Status-only hooks. --config prints a fragment, never edits host settings."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

from hook_common import clean, run

COMMON = {"PreToolUse": "tool.started", "PostToolUse": "tool.finished",
          "Stop": "turn.ended"}
EVENTS = {
    "antigravity": {"PreInvocation": "turn.started", **COMMON},
    "trae": {"UserPromptSubmit": "turn.started", **COMMON,
             "Notification": "permission.required"},
}
DOUBAO = {"start": "turn.started", "wait": "permission.required",
          "stop": "turn.ended", "fail": "turn.failed"}


def event(source, data):
    google = source == "antigravity"
    name = data.get("hookEventName" if google else "hook_event_name")
    kind = EVENTS[source].get(name)
    if not kind:
        return None
    if name == "Notification" and data.get("notification_type") not in (
            "permission_prompt", "document_review", "ask_user_question", "browser_interaction"):
        return None
    session = data.get("conversationId" if google else "session_id")
    fields = {"session_id": clean(session, 64) or "unknown"}
    if name in ("PreToolUse", "PostToolUse"):
        call = data.get("toolCall") or {} if google else data
        fields["tool_name"] = clean(call.get("name" if google else "tool_name"), 64)
        fields["tool_call_id"] = clean(call.get("id" if google else "tool_use_id"), 64)
        if google and name == "PostToolUse" and data.get("error"):
            kind = "tool.failed"
    return kind, fields


def config(source):
    args = [sys.executable, str(Path(__file__).resolve()), source]
    command = subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args)
    handler = {"type": "command", "command": command}
    if source == "doubao-work":
        return {key: command + " " + key for key in DOUBAO}
    hooks = {}
    for name in EVENTS[source]:
        tool = name in ("PreToolUse", "PostToolUse")
        group = {"hooks": [handler]}
        if tool:
            group["matcher"] = "*"
        hooks[name] = [group if tool or source == "trae" else handler]
    return {"version": 1, "hooks": hooks} if source == "trae" else {"comi-pet": hooks}


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--config":
        print(json.dumps(config(args[1]), indent=2))
    elif len(args) == 1 and args[0] in EVENTS:
        run(lambda data: event(args[0], data), args[0], stdin_cap=4194304)
    elif len(args) == 2 and args[0] == "doubao-work" and args[1] in DOUBAO:
        # Explicit binding for personal plugins, independent of their stdin schema.
        from host_bridge import default_dir, write_event
        write_event(default_dir(), args[0], DOUBAO[args[1]], session_id="local")
