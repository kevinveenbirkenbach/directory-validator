import unittest

from tests._git import GitTest


class TestStable(GitTest):
    def setUp(self):
        super().setUp()
        remote = str(self.folder.parent / "remote")
        self.git("init", "--quiet", "--bare", remote)
        self.git("remote", "add", "origin", remote)

    def push(self, tag):
        self.commit(tag)
        self.git("tag", tag)
        self.git("push", "--quiet", "origin", f"refs/tags/{tag}")

    def release(self, tag):
        self.push(tag)
        return self.script("stable.sh", tag)

    def stable(self):
        names = self.git("ls-remote", "--tags", "origin").splitlines()
        commits = dict(reversed(line.split("\t")) for line in names)
        stable = commits.pop("refs/tags/stable", None)
        return [name.rpartition("/")[2] for name, commit in commits.items() if commit == stable]

    def test_stable_follows_every_newer_release(self):
        for tag in ("v1.2.9", "v1.2.10", "v2.0.0"):
            self.assertEqual(self.release(tag), 0)
            self.assertEqual(self.stable(), [tag])

    def test_a_tag_that_is_no_release_does_not_move_stable(self):
        self.release("v1.2.3")
        for tag in ("v1.3.0-rc1", "v2", "v2.0.0.1", "version-3.0.0", "vNext"):
            self.assertEqual(self.release(tag), 0)
            self.assertEqual(self.stable(), ["v1.2.3"])

    def test_a_tag_that_is_no_release_does_not_keep_stable_from_the_next_release(self):
        self.release("v1.3.0-rc1")
        self.release("v1.3.0")
        self.assertEqual(self.stable(), ["v1.3.0"])

    def test_an_older_version_released_late_does_not_take_stable_away(self):
        self.release("v1.10.0")
        self.assertEqual(self.release("v1.9.1"), 0)
        self.assertEqual(self.stable(), ["v1.10.0"])

    def test_a_newer_release_that_only_the_remote_knows_keeps_an_older_one_from_stable(self):
        self.release("v1.1.0")
        self.push("v1.2.0")
        self.push("v1.1.1")
        self.git("tag", "--delete", "v1.2.0")
        self.assertEqual(self.script("stable.sh", "v1.1.1"), 0)
        self.assertEqual(self.stable(), ["v1.1.0"])


if __name__ == "__main__":
    unittest.main()
