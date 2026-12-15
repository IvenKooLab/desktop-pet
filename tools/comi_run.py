#!/usr/bin/env python3
"""Run a foreground command and send its lifecycle to the local Comi bridge."""
import argparse
from pathlib import Path
import subprocess
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from host_bridge import default_dir, write_event  # noqa: E402


def run(command, label=None):
    directory = default_dir()
    session = uuid.uuid4().hex

    def emit(kind):
        # Command arguments, directory and output never go into the inbox.
        write_event(directory, "terminal", kind, session_id=session, task_label=label)

    try:
        process = subprocess.Popen(command)
    except OSError as exc:
        emit("turn.failed")
        print(f"comi-run: {exc}", file=sys.stderr)
        return 127 if isinstance(exc, FileNotFoundError) else 126

    emit("turn.started")
    try:
        while True:
            try:
                code = process.wait(timeout=60)
                break
            except subprocess.TimeoutExpired:
                # Restore the working state even if the pet just started.
                emit("turn.started")
    except KeyboardInterrupt:
        # A foreground child normally receives Ctrl+C in the same process group.
        emit("interrupted")
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait()
        return 130

    if code < 0 or code in (130, 0xC000013A):
        emit("interrupted")
    else:
        emit("task.completed" if code == 0 else "turn.failed")
    return 128 - code if code < 0 else code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", help="Optional public task name shown by Comi")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- program [args...]")
    args = parser.parse_args()
    command = args.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        parser.error("provide a command after --")
    return run(command, args.label)


if __name__ == "__main__":
    sys.exit(main())
