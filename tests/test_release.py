import unittest

from tests._git import GitTest


class TestRelease(GitTest):
    def setUp(self):
        super().setUp()
        self.older = self.commit("state")
        self.newer = self.commit("state")

    def decide(self, *words):
        output = self.folder / "output"
        output.write_text("")
        code = self.script("release.sh", *words)
        return code, output.read_text()

    def test_a_commit_that_is_no_release_ends_green_and_publishes_nothing(self):
        self.assertEqual(self.decide(self.newer), (0, "publish=false\n"))
        self.git("tag", "v1.2.3", self.older)
        self.git("tag", "stable", "v1.2.3")
        self.assertEqual(self.decide(self.newer), (0, "publish=false\n"))
        self.git("tag", "v1.2.4", self.newer)
        self.assertEqual(self.decide(self.newer), (0, "publish=false\n"))

    def test_a_commit_of_a_fork_that_is_not_here_ends_green_and_publishes_nothing(self):
        self.git("tag", "v1.2.3", self.newer)
        self.git("tag", "stable", "v1.2.3")
        self.assertEqual(self.decide(40 * "a"), (0, "publish=false\n"))

    def test_a_stable_commit_without_a_version_tag_ends_red(self):
        self.git("tag", "stable", self.newer)
        self.assertEqual(self.decide(self.newer), (1, ""))
        self.git("tag", "v1.2.3-rc1", self.newer)
        self.git("tag", "v1.2.3", self.older)
        self.assertEqual(self.decide(self.newer), (1, ""))

    def test_a_release_is_published_whatever_kind_its_tags_are(self):
        self.git("tag", "v1.2.3", self.older)
        self.git("tag", "stable", "v1.2.3")
        self.assertEqual(self.decide(self.older), (0, "publish=true\n"))
        self.git("tag", "--annotate", "--message", "release", "v1.2.4", self.newer)
        self.git("tag", "--force", "stable", "v1.2.4")
        self.assertEqual(self.decide(self.newer), (0, "publish=true\n"))

    def test_a_question_that_cannot_be_answered_ends_red(self):
        code, output = self.decide()
        self.assertNotEqual(code, 0)
        self.assertEqual(output, "")
        self.git("tag", "stable", f"{self.newer}^{{tree}}")
        code, output = self.decide(self.newer)
        self.assertNotEqual(code, 0)
        self.assertEqual(output, "")
        (self.folder / ".git").rename(self.folder / "away")
        code, output = self.decide(self.newer)
        self.assertNotEqual(code, 0)
        self.assertEqual(output, "")


if __name__ == "__main__":
    unittest.main()
