"""Offline notice checks for the marketplace and installed plugin."""
from hashlib import sha256
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "design-kit"


class Attribution(unittest.TestCase):
    def test_distribution(self):
        self.assertEqual((ROOT / "LICENSE").read_bytes(), (PLUGIN / "LICENSE").read_bytes())
        notice = (PLUGIN / "NOTICE").read_text(encoding="utf-8")
        self.assertEqual((ROOT / "NOTICE").read_text(encoding="utf-8"), notice)
        self.assertIn("Copyright 2026 Shaheer Shoaib", notice)
        for component in (PLUGIN, PLUGIN / "skills/caliper", PLUGIN / "skills/impeccable"):
            license_text = (component / "LICENSE").read_text(encoding="utf-8")
            self.assertIn("Apache License", license_text)
            self.assertIn("Version 2.0, January 2004", license_text)
        for path, credit in (("skills/caliper/NOTICE", "Shaheer Shoaib"),
                             ("skills/impeccable/NOTICE.md", "platform-design-skills")):
            self.assertIn(path, notice)
            self.assertIn(credit, (PLUGIN / path).read_text(encoding="utf-8"))

    def test_third_party_licenses(self):
        # SHA-256 of the upstream LICENSE files, including original line endings.
        expected = {
            "ehmo/platform-design-skills": "1126322e2cc8d165adc4c792eeb195717de2bcc7b39be1ce77959d78e87ef685",
            "qq15725/modern-screenshot": "1daae2db27daba18a7e21bb56e12e19b8de6c1197658921f09bbe550f7106579",
            "feathericons/feather": "308028e93fcf84972523cdf6e616f73168546b4953895f516d01287f16fe7bee",
            "lucide-icons/lucide": "1e7290b35280a048667bbf0ebabac1c7fd52a75300e8b2946ac165715997f2bc",
        }
        notice = (PLUGIN / "NOTICE").read_text(encoding="utf-8")
        for repo, digest in expected.items():
            with self.subTest(repo=repo):
                path = f"third-party/{repo.split('/')[1]}/LICENSE"
                self.assertIn("https://github.com/" + repo, notice)
                self.assertIn(path, notice)
                self.assertEqual(sha256((PLUGIN / path).read_bytes()).hexdigest(), digest)
