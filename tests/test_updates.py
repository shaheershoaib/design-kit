"""Exercise upgrades in disposable checkouts with synthetic Git responses."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check
import update


def bump(number):
    major, minor, patch_number = update.version(number)
    return f"{major}.{minor}.{patch_number + 1}"


def ref(tag, sha):
    return f"{sha}\trefs/tags/{tag}\n".encode()


class Updates(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for path in ("plugins", ".agents", ".claude-plugin"):
            shutil.copytree(update.ROOT / path, self.root / path)
        for path in ("LICENSE", "NOTICE", "upstreams.json"):
            shutil.copyfile(update.ROOT / path, self.root / path)
        self.plugin = self.root / update.PLUGIN
        self.pins = update.check_pins(self.root)
        self.refs = {update.url(name): ref(pin["tag"], pin["commit"]) for name, pin in self.pins.items()}
        self.snapshots = {}
        commands = patch.object(update, "git", side_effect=self.git)
        fetch = patch.object(update, "snapshot", side_effect=lambda name, sha: self.snapshots[name, sha])
        commands.start()
        self.fetch = fetch.start()
        self.addCleanup(commands.stop)
        self.addCleanup(fetch.stop)

    def git(self, command, flags, url, pattern):
        self.assertEqual((command, flags), ("ls-remote", "--tags"))
        return self.refs[url]

    def offer(self, name):
        prefix = update.SOURCES[name][1]
        old = self.pins[name]["tag"].removeprefix(prefix)
        new = bump(old)
        files = update.inventory(self.plugin / "skills" / name)
        files["SKILL.md"] = (False, files["SKILL.md"][1].replace(old.encode(), new.encode(), 1))
        sha = update.digest(files)[:40]
        self.refs[update.url(name)] += ref(prefix + new, sha)
        self.snapshots[name, sha] = files
        return files

    def test_stable_tags_and_peeled_commits(self):
        pin = {"tag": "skill-v1.0.9", "commit": "a" * 40}
        refs = ref(pin["tag"], pin["commit"]) + ref("skill-v1.0.10", "b" * 40)
        refs += ref("skill-v1.0.10^{}", "c" * 40) + ref("skill-v2.0.0-rc.1", "d" * 40)
        refs += ref("v5.0.0", "e" * 40)
        self.assertEqual(update.latest("impeccable", pin, refs.decode()), ("skill-v1.0.10", "c" * 40))
        for tag in ("skill-v1.0.8", pin["tag"]):
            with self.assertRaisesRegex(ValueError, "missing or moved"):
                update.latest("impeccable", pin, ref(tag, "b" * 40).decode())

    def test_noop_and_verify_are_read_only(self):
        before = update.inventory(self.root)
        self.assertFalse(update.refresh(self.root))
        self.fetch.assert_not_called()
        for name, pin in self.pins.items():
            self.snapshots[name, pin["commit"]] = update.inventory(self.plugin / "skills" / name)
        self.offer("caliper")
        self.assertFalse(update.refresh(self.root, verify=True))
        self.assertEqual(self.fetch.call_count, 2)
        self.assertEqual(update.inventory(self.root), before)

    def upgrade(self, name, unchanged):
        initial = check.check(self.root)
        files = self.offer(name)
        self.assertTrue(update.refresh(self.root))
        self.assertEqual(check.check(self.root), bump(initial))
        pins = update.check_pins(self.root)
        self.assertEqual(pins[unchanged], self.pins[unchanged])
        self.assertEqual(pins[name]["sha256"], update.digest(files))
        self.assertNotEqual(pins[name]["commit"], self.pins[name]["commit"])
        self.assertFalse(update.refresh(self.root))

    def test_caliper_only(self):
        self.upgrade("caliper", "impeccable")

    def test_impeccable_only(self):
        self.upgrade("impeccable", "caliper")

    def test_incompatible_second_candidate_leaves_entire_checkout_intact(self):
        first, second = self.pins
        self.offer(first)
        files = self.offer(second)
        before = update.inventory(self.root)
        for key, replacement in (("scripts/extra.js", (False, b"new")),
                                 ("LICENSE", (False, b"other terms")),
                                 ("SKILL.md", (True, files["SKILL.md"][1])),
                                 ("SKILL.md", (False, b"---\nname: different\n---"))):
            with self.subTest(key=key), patch.dict(files, {key: replacement}):
                with self.assertRaises(ValueError):
                    update.refresh(self.root)
                self.assertEqual(update.inventory(self.root), before)

    def test_rejects_misaligned_versions_before_update(self):
        self.offer("caliper")
        path = self.root / update.MANIFESTS[0]
        manifest = update.read_json(path)
        manifest["version"] = bump(manifest["version"])
        update.write_json(path, manifest)
        before = update.inventory(self.root)
        with self.assertRaisesRegex(ValueError, "versions"):
            update.refresh(self.root)
        self.assertEqual(update.inventory(self.root), before)

    def test_rollback_requires_restoring_both_guides_and_pins(self):
        before = update.inventory(self.root)
        initial = check.check(self.root)
        for name in self.pins:
            self.offer(name)
        self.assertTrue(update.refresh(self.root))
        self.assertEqual(check.check(self.root), bump(initial))
        for path in [*update.MANIFESTS, "upstreams.json"]:
            shutil.copyfile(update.ROOT / path, self.root / path)
        with self.assertRaisesRegex(ValueError, "snapshot drift"):
            check.check(self.root)
        for name in self.pins:
            skill = update.PLUGIN / "skills" / name / "SKILL.md"
            shutil.copyfile(update.ROOT / skill, self.root / skill)
        self.assertEqual(check.check(self.root), initial)
        self.assertEqual(update.inventory(self.root), before)

    def test_rejects_missing_platform(self):
        scripts = self.plugin / "skills/impeccable/scripts"
        checksums = scripts / "engine-checksums.txt"
        checksums.write_text("\n".join(row for row in checksums.read_text().splitlines()
                                       if "linux-arm64" not in row))
        with self.assertRaisesRegex(ValueError, "linux-arm64"):
            check.check_engine(scripts)

    def test_rejects_broken_launcher_mode(self):
        (self.plugin / "skills/impeccable/scripts/impeccable").chmod(0o644)
        with self.assertRaisesRegex(ValueError, "snapshot drift"):
            check.check(self.root)

    def test_rejects_hollow_guide(self):
        files = self.offer("caliper")
        header = files["SKILL.md"][1].split(b"---", 2)[1]
        files["SKILL.md"] = (False, b"---" + header + b"---\n")
        with self.assertRaisesRegex(ValueError, "instructions"):
            update.refresh(self.root)

    def test_rejects_stub_launcher(self):
        scripts = self.plugin / "skills/impeccable/scripts"
        (scripts / "impeccable").write_text("#!/bin/sh\n# engine-checksums.txt\nexit 1\n")
        with self.assertRaisesRegex(ValueError, "launcher"):
            check.check_engine(scripts)

    def test_checks_script_syntax_without_executing(self):
        check.check_syntax(self.root)
        for key, bad in (("caliper/scripts/compare.cjs", "function broken( {"),
                         ("impeccable/scripts/impeccable", "if then")):
            with self.subTest(key=key):
                path = self.plugin / "skills" / key
                path.write_text(bad)
                with self.assertRaisesRegex(ValueError, "syntax"):
                    check.check_syntax(self.root)
                shutil.copyfile(update.ROOT / update.PLUGIN / "skills" / key, path)
