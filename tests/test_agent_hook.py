import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from host_bridge import HostBridge

SCRIPT = Path(__file__).resolve().parents[1] / "adapters" / "agent_hook.py"


class AgentHookTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bridge = HostBridge(self.root)

    def send(self, *args, **data):
        result = subprocess.run([sys.executable, str(SCRIPT), *args],
                                env=dict(os.environ, COMI_BRIDGE_DIR=str(self.root)),
                                input=json.dumps(data), capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, "")
        records = [p.read_text() for p in self.root.glob("*.json")]
        self.assertNotIn("PRIVATE", "".join(records))
        self.bridge.poll()
        return [json.loads(r)["kind"] for r in records]

    def test_concurrent(self):
        self.assertEqual(self.send("antigravity", conversationId="same", hookEventName="PreToolUse",
                                   toolCall=dict(id="1", name="read_file", args="PRIVATE"),
                                   lastUserInput="PRIVATE"*12000), ["tool.started"])
        self.send("trae", session_id="same", hook_event_name="Notification",
                  notification_type="permission_prompt", message="PRIVATE")
        self.send("doubao-work", "start")
        self.assertEqual(self.bridge.source_status("trae"), "等你确认")
        self.assertEqual(self.bridge.source_status("antigravity"), "工作中")
        self.assertEqual(self.bridge.source_status("doubao-work"), "工作中")
        self.assertEqual(self.send("trae", session_id="same", hook_event_name="Stop"), ["turn.ended"])
        self.assertEqual(self.send("doubao-work", "stop"), ["turn.ended"])
        self.assertEqual(self.bridge.source_status("antigravity"), "工作中")
        self.assertEqual(self.send("antigravity", conversationId="same", hookEventName="PostToolUse",
                                   error="PRIVATE", result="PRIVATE"), ["tool.failed"])

    def test_ignore(self):
        self.assertEqual(self.send("trae", hook_event_name="Notification", notification_type="idle_prompt"), [])
        self.assertEqual(self.send("antigravity", hookEventName="Unknown"), [])

    def test_config(self):
        def config(name):
            return json.loads(subprocess.check_output([sys.executable, str(SCRIPT), "--config", name]))
        self.assertIn("command", config("antigravity")["comi-pet"]["PreInvocation"][0])
        self.assertIn("hooks", config("trae")["hooks"]["Notification"][0])
        self.assertIn("doubao-work wait", config("doubao-work")["wait"])
