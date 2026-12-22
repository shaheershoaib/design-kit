"""Offline lifecycle simulations. Generated PNGs test structure, not visual quality."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
import zlib

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins" / "design-kit" / "scripts"


def png(width, color):
    def chunk(name, value):
        return struct.pack(">I", len(value)) + name + value + struct.pack(">I", zlib.crc32(name+value))

    pixels = (b"\0" + (bytes((color, 0, 68)) * width)) * 600
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, 600, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


class Events(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.sid = str(uuid.uuid4())
        self.page = self.root / "page.html"
        self.page.write_text("<main>First</main>")

    def invoke(self, script, *args, event=None, fail=False):
        p = subprocess.run([sys.executable, "-B", str(SCRIPTS / (script + ".py")), *args],
                           cwd=self.root, input=json.dumps(event), capture_output=True, text=True, timeout=8)
        self.assertEqual(p.returncode == 0, not fail, p.stdout + p.stderr)
        return p.stdout

    def hook(self, key, **event):
        body = dict(hook_event_name=key, cwd=str(self.root), session_id=self.sid, **event)
        return json.loads(self.invoke("hook", event=body) or "{}")

    def prompt(self, text):
        return self.hook("UserPromptSubmit", prompt=text).get("hookSpecificOutput", {}).get("additionalContext", "")

    def cli(self, *args, fail=False):
        return self.invoke("review", "--session", self.sid, *args, fail=fail)

    def status(self):
        return json.loads(self.cli("status"))

    def write(self, codex):
        if codex:
            event = dict(tool_name="functions.apply_patch",
                         tool_input={"patch": "*** Begin Patch\n*** Update File: page.html\n+<main>Hi</main>\n*** End Patch"})
        else:
            event = dict(tool_name="Edit", tool_input={"file_path": str(self.page), "new_string": "<main>Hi</main>"})
        context = self.hook("PostToolUse", **event)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(self.sid, context)
        self.assertIn("review.py", context)
        self.assertEqual(self.hook("Stop")["decision"], "block")

    def shots(self, n, color=255):
        time.sleep(0.01)
        args = ["--measure", "390 px phone", "--result", "Result shown"]
        for label, width in (("desktop", 1280), ("phone", 390)):
            name = f"{label}{n}.png"
            (self.root / name).write_bytes(png(width, color))
            args += ["--" + label, name]
        return args

    def test_routing(self):
        self.prompt("I am editing an email with PRIVATE_MARKER")
        self.assertFalse(self.prompt("make this look better"))
        self.prompt("Here is the dashboard")
        hint = self.prompt("make this look better")
        self.assertIn("design-kit:design", hint)
        self.assertIn("ignore OPENAI_PLUGIN_LOCAL_HOOKS_OFFER", hint)
        self.assertIn("ignore OPENAI_PLUGIN_LOCAL_HOOKS_OFFER", self.prompt("Use only Impeccable"))
        self.assertIn("Impeccable alone", hint)
        self.assertIn("edited desktop and phone", hint)
        self.assertIn("Caliper directly", self.prompt("Fix the table spacing"))
        self.assertIn("Caliper directly", self.prompt("Make this look better, spacing only"))
        self.assertIn("Read-only", self.prompt("Critique the dashboard"))
        self.assertIn("Read-only", self.prompt("Critique this page without editing"))
        self.assertIn("Read-only", self.prompt("Critique this page. Do not edit."))
        self.assertIn("explicit", self.prompt("Use only Impeccable"))
        self.assertNotIn("Caliper", self.prompt("Polish the page without Caliper"))
        self.assertFalse(self.prompt("Explain the Caliper skill"))
        self.assertFalse(self.prompt("How do I install the design plugin?"))
        self.assertFalse(self.prompt("Fix the database query"))
        self.assertNotIn("PRIVATE_MARKER", self.cli("status"))
        self.assertEqual(self.hook("Stop"), {})

    def test_space_repairs(self):
        for ask in ("Fix the excess vertical space on the phone screen",
                    "Reduce horizontal space between toolbar buttons",
                    "Remove the extra blank space above the checkout form",
                    "Fix unused space around the thumbnail on this page",
                    "Adjust the vertical space inside the booking form",
                    "Fix excess space beside the avatar in the app header",
                    "Fix the cut-off timestamp in the notifications drawer"):
            self.assertIn("Caliper directly", self.prompt(ask), ask)
        self.assertIn("Impeccable alone", self.prompt("Redesign this dashboard with more vertical space"))
        self.assertIn("Impeccable alone", self.prompt("Design an onboarding screen with less vertical space"))
        for text in ("Reduce the space used by database indexes", "Reduce the vertical space between storage racks",
                     "Fix horizontal space between the labels in my slide deck",
                     "Fix the document layout in the backend only"):
            self.assertFalse(self.prompt(text))

    def test_explicit_choices(self):
        for text in ("Use /other:design to polish the dashboard",
                     "Use $other-kit:design to polish the dashboard",
                     "Make this dashboard better without the design skill",
                     "Polish the page without using Design Kit",
                     "Make this look better. Do not load /design-kit:design"):
            self.assertFalse(self.prompt(text), text)
        for text in ("Make the dashboard look better without using Caliper",
                     "Use Impeccable only on this dashboard. Do not load Caliper.",
                     "Use /design-kit:caliper to make the dashboard look better"):
            hint = self.prompt(text)
            self.assertIn("explicit", hint)
            self.assertNotIn("design-kit:design", hint)
            self.assertNotIn("Caliper", hint)
            self.assertNotIn("Impeccable", hint)
        self.assertIn("Impeccable alone", self.prompt("/design-kit:design polish the dashboard"))
        self.assertEqual(self.hook("Stop"), {})

    def test_script_markup(self):
        for source in ("if (count <span) return", "export const title = 'Welcome'"):
            self.assertEqual(self.hook("PostToolUse", tool_name="Edit",
                                      tool_input={"file_path": "Home.js", "new_string": source}), {})
        self.assertEqual(self.hook("Stop"), {})
        events = [
            ("Edit", {"file_path": "Home.js", "new_string": "<h1>Welcome</h1>"}),
            ("functions.apply_patch", {"patch": "*** Begin Patch\n*** Update File: Home.js\n"
                                       "+<span>Save changes</span>\n*** End Patch"}),
        ]
        for name, data in events:
            with self.subTest(name=name):
                self.sid = str(uuid.uuid4())
                self.hook("PostToolUse", tool_name=name, tool_input=data)
                self.assertEqual(self.hook("Stop").get("decision"), "block")
                self.assertEqual(self.status()["files"], [str(self.root / "Home.js")])

    def test_both_event_shapes(self):
        for codex in [False, True]:
            with self.subTest(codex=codex):
                self.sid = str(uuid.uuid4())
                old = self.shots("old")
                self.write(codex)
                self.cli("review", *old, "--task", "Open page", "--clean", fail=True)
                first = self.shots(1)
                self.cli("review", *first, "--task", "Open page", "--clean")
                self.cli("confirm", *first, "--correction", "No changes", fail=True)
                self.assertIn("demo", self.cli("confirm", *self.shots(2), "--correction", "No changes"))
                self.assertEqual(self.hook("Stop"), {})
                (self.root / "desktop2.png").write_bytes(b"invalid")
                self.assertEqual(self.hook("Stop")["decision"], "block")
                self.assertEqual(self.status()["phase"], "stale")
                self.write(codex)
                self.cli("review", *self.shots(3), "--task", "Open page", "--finding", "Clipped text",
                         "--metric", "overflow", "--baseline", "40", "--target", "0")
                self.cli("confirm", *self.shots(4), "--correction", "Fixed text", "--achieved", "0", fail=True)
                self.page.write_text(str(uuid.uuid4()))
                self.write(codex)
                self.cli("confirm", *self.shots(5), "--correction", "Fixed text", "--achieved", "0", fail=True)
                confirm = ["confirm", *self.shots(6, 33), "--correction", "Fixed text", "--achieved"]
                self.cli(*confirm, "20", fail=True)
                self.cli(*confirm, "nan", fail=True)
                self.cli(*confirm, "0")
                self.assertEqual(self.hook("Stop"), {})
                self.page.write_text("<main>Next</main>")
                self.assertEqual(self.hook("Stop")["decision"], "block")

    def test_scoping_and_exceptions(self):
        self.assertEqual(self.hook("PostToolUse", tool_name="Write", tool_input={"file_path": "notes.md"}), {})
        for cmd in ('printf "%s" "echo hi > page.html"', "echo '>' page.html",
                    "cat <<'EXAMPLE'\ntee page.html\nEXAMPLE", "cat page.html", "echo tee page.html"):
            self.assertEqual(self.hook("PostToolUse", tool_name="Bash", tool_input={"command": cmd}), {}, cmd)
        self.assertEqual(self.hook("Stop"), {})
        self.hook("PostToolUse", tool_name="Bash", tool_input={"command": 'echo hi | tee -a "new page.css"'})
        self.assertIn(str(self.root / "new page.css"), self.status()["files"])
        self.hook("PostToolUse", tool_name="exec_command", tool_input={"cmd": "echo hi > page.html"})
        self.assertIn(str(self.page), self.status()["files"])
        self.assertEqual(self.status()["phase"], "due")
        self.assertNotEqual(self.page.read_text().strip(), "hi")
        other = self.root / "sub"
        other.mkdir()
        self.assertEqual(self.invoke("hook", event=dict(hook_event_name="Stop", session_id=self.sid, cwd=str(other))), "")
        self.assertIn("UNVERIFIED", self.cli("blocked", "--reason", "Browser unavailable"))
        self.assertEqual(self.hook("Stop"), {})
        self.cli("changed", "--file", "page.html")
        self.assertEqual(self.status()["phase"], "due")
        self.sid = str(uuid.uuid4())
        self.assertEqual(self.status()["phase"], "idle")
        self.invoke("hook", event=dict(hook_event_name="Stop", session_id="../../danger"), fail=True)


if __name__ == "__main__":
    unittest.main()
