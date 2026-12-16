import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from host_bridge import HostBridge


class DoubaoPluginTest(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "macOS shell handler")
    def test_archive(self):
        builder = Path(__file__).resolve().parents[1] / "adapters/doubao/package.py"
        with tempfile.TemporaryDirectory(prefix="comi plugin ") as tmp:
            root = Path(tmp)
            subprocess.run([sys.executable, str(builder)], cwd=root, check=True)
            with zipfile.ZipFile(root / "build/comi-pet.zip") as archive:
                self.assertEqual(len(archive.namelist()), 4)
                archive.extractall(root)
                hooks = json.loads(archive.read("com.doubao/hooks/hooks.json"))["hooks"]
            inbox = root / ".iven-pet" / "events"
            inbox.parent.mkdir()
            bridge = HostBridge(inbox)
            for name in ("UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop"):
                command = hooks[name][0]["hooks"][0]["command"]
                data = dict(hook_event_name=name, session_id="PRIVATE", prompt="PRIVATE")
                result = subprocess.run(["/bin/sh", "-c", command], check=True,
                                        input=json.dumps(data), text=True, capture_output=True,
                                        env=dict(PATH=os.environ["PATH"], HOME=tmp, PLUGIN_ROOT=tmp))
                self.assertEqual(result.stdout, "")
                record, = inbox.glob("*.json")
                self.assertNotIn("PRIVATE", record.read_text())
                bridge.poll()
                self.assertEqual(bridge.source_status("doubao-work"),
                                 "空闲（已收到事件）" if name == "Stop" else "工作中")
