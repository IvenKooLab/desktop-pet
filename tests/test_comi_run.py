"""Exercise the real CLI with a private bridge inbox and child process."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from host_bridge import HostBridge, write_event

RUNNER = Path(__file__).resolve().parents[1] / "tools/comi_run.py"


class CommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.inbox = Path(tmp.name)
        self.bridge = HostBridge(directory=self.inbox)

    def invoke(self, *args):
        return subprocess.run([sys.executable, str(RUNNER), *args],
                              env=dict(os.environ, COMI_BRIDGE_DIR=str(self.inbox)),
                              capture_output=True, text=True, timeout=10)

    def test_output_and_arguments_are_private(self):
        result = self.invoke("--", sys.executable, "-c",
                             "import sys;print(sys.argv[1]);print('private',file=sys.stderr)",
                             "a b && not-a-shell")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "a b && not-a-shell")
        self.assertEqual(result.stderr.strip(), "private")
        for path in self.inbox.glob("*.json"):
            self.assertNotIn("private", path.read_text())
            self.assertNotIn("not-a-shell", path.read_text())
        notice = self.bridge.poll()[-1]
        self.assertEqual((notice.kind, notice.source, notice.label),
                         ("task.completed", "terminal", None))
        self.assertIsNone(self.bridge.mode)

    def test_failure_while_another_source_is_waiting(self):
        write_event(self.inbox, "dsh", "permission.required")
        result = self.invoke("--label", "Build", "--", sys.executable, "-c", "exit(17)")
        self.assertEqual(result.returncode, 17)
        notice = self.bridge.poll()[-1]
        self.assertEqual((notice.kind, notice.label, notice.source),
                         ("turn.failed", "Build", "terminal"))
        self.assertEqual((self.bridge.mode, self.bridge.source), ("waiting", "dsh"))

    def test_missing_and_interrupted_commands_do_not_celebrate(self):
        self.assertEqual(self.invoke("--", "no-such-command-comi-9876").returncode, 127)
        self.assertEqual(self.bridge.poll()[-1].kind, "turn.failed")
        result = self.invoke("--", sys.executable, "-c", "exit(130)")
        self.assertEqual(result.returncode, 130)
        self.assertFalse(any(n.kind == "task.completed" for n in self.bridge.poll()))
        self.assertIsNone(self.bridge.mode)
