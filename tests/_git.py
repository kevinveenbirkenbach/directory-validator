import os
import subprocess
import tempfile
import unittest
from pathlib import Path

GIT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "test",
    "GIT_AUTHOR_EMAIL": "test@example.org",
    "GIT_COMMITTER_NAME": "test",
    "GIT_COMMITTER_EMAIL": "test@example.org",
}
SCRIPTS = Path(__file__).resolve().parents[1] / ".github" / "scripts"


class GitTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="dirval_git_")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "checkout"
        self.folder.mkdir()
        inherited = {name: text for name, text in os.environ.items() if not name.startswith("GIT_")}
        self.env = {**inherited, **GIT, "GITHUB_OUTPUT": str(self.folder / "output")}
        self.git("init", "--quiet")

    def git(self, *words):
        done = subprocess.run(
            ["git", *words],
            cwd=self.folder,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    def commit(self, message):
        self.git("commit", "--quiet", "--allow-empty", "--message", message)
        return self.git("rev-parse", "HEAD")

    def script(self, name, *words):
        return subprocess.run(
            ["bash", str(SCRIPTS / name), *words],
            cwd=self.folder,
            env=self.env,
            check=False,
            capture_output=True,
        ).returncode
