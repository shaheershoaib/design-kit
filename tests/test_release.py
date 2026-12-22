"""Simulate the release boundary without GitHub credentials or a network."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release


class Release(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, GITHUB_REPOSITORY=release.REPO, GITHUB_REF="refs/heads/main",
                         GITHUB_EVENT_NAME="schedule", GITHUB_SHA="base", TESTED_TREE="tree", TESTED_HASH="sum")
        env.start()
        self.addCleanup(env.stop)
        self.git = patch.object(release, "git").start()
        self.gh = patch.object(release, "gh").start()
        self.addCleanup(patch.stopall)

    def test_refuse_untrusted_or_different_candidate_before_network(self):
        for change in ({"GITHUB_REF": "refs/heads/fork"}, {"GITHUB_EVENT_NAME": "pull_request"},
                       {"GITHUB_REPOSITORY": "other/design-kit"}, {"TESTED_TREE": "wrong"},
                       {"TESTED_HASH": "wrong"}):
            with self.subTest(change=change), patch.dict(os.environ, change):
                with self.assertRaises(ValueError):
                    release.publish("v1.2.3", "tree", "sum")
        self.git.assert_not_called()
        self.gh.assert_not_called()

    def test_stale_head(self):
        self.git.return_value = b"base"
        self.gh.return_value = "advanced"
        with self.assertRaisesRegex(ValueError, "Main advanced"):
            release.publish("v1.2.3", "tree", "sum")
        self.assertEqual(len(self.git.mock_calls), 1)
        self.assertEqual(len(self.gh.mock_calls), 1)

    def test_no_duplicate_release_or_reused_tag(self):
        assets = [{"name": name} for name in release.ASSETS]
        self.git.side_effect = [b"base", b"tree", b"base refs/tags/v1.2.3"]
        self.gh.side_effect = ["base", json.dumps(dict(assets=assets, isDraft=False, isPrerelease=False))]
        release.publish("v1.2.3", "tree", "sum")
        self.assertEqual(self.gh.call_args.args[:2], ("release", "view"))
        self.git.side_effect = [b"base", b"other-tree", b"base refs/tags/v1.2.3"]
        self.gh.side_effect = ["base"]
        with self.assertRaisesRegex(ValueError, "reuse"):
            release.publish("v1.2.3", "tree", "sum")

    def test_resume_after_push_without_recommitting(self):
        self.git.side_effect = [b"base", b"tree", b""]
        self.gh.side_effect = ["base", "base", "published"]
        release.publish("v1.2.3", "tree", "sum")
        call = self.gh.call_args.args
        self.assertEqual(call[:3], ("release", "create", "v1.2.3"))
        self.assertEqual(call[call.index("--target") + 1], "base")
