import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "uploaded.py"
WHEEL, SOURCE = "demo-1.2.3-py3-none-any.whl", "demo-1.2.3.tar.gz"
RELEASE = "/pypi/demo/1.2.3/json"
FIRST, LATER = 1_000_000_000, 1_700_000_000


def wheel(files, packed):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, text in files.items():
            year = 2001 if packed == FIRST else 2023
            archive.writestr(zipfile.ZipInfo(name, (year, 1, 1, 0, 0, 0)), text)
    return data.getvalue()


def source(files, packed):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        folder = tarfile.TarInfo("demo-1.2.3")
        folder.type, folder.mtime = tarfile.DIRTYPE, packed
        archive.addfile(folder)
        for name, text in files.items():
            entry = tarfile.TarInfo(f"demo-1.2.3/{name}")
            entry.size, entry.mtime = len(text), packed
            archive.addfile(entry, io.BytesIO(text.encode()))
    return data.getvalue()


def packed(text, time):
    files = {"demo.py": text, "LICENSE": "MIT\n"}
    return {WHEEL: wheel(files, time), SOURCE: source(files, time)}


BUILT = packed("print('demo')\n", FIRST)
BUILT_LATER = packed("print('demo')\n", LATER)
CHANGED = packed("print('changed')\n", FIRST)


class PyPI(BaseHTTPRequestHandler):
    def do_GET(self):
        answer = self.server.answers[self.path] if self.path in self.server.answers else 404
        self.send_response(answer if isinstance(answer, int) else 200)
        self.end_headers()
        if isinstance(answer, bytes):
            self.wfile.write(answer)

    def log_message(self, *_):
        pass


class TestUploaded(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="uploaded_")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.pypi = ThreadingHTTPServer(("127.0.0.1", 0), PyPI)
        self.pypi.answers = {}
        self.address = f"http://127.0.0.1:{self.pypi.server_port}"
        threading.Thread(target=self.pypi.serve_forever, daemon=True).start()
        self.addCleanup(self.pypi.server_close)
        self.addCleanup(self.pypi.shutdown)

    def holds(self, files):
        urls = [{"filename": name, "url": f"{self.address}/files/{name}"} for name in files]
        self.pypi.answers = {f"/files/{name}": data for name, data in files.items()}
        self.pypi.answers[RELEASE] = json.dumps({"urls": urls}).encode()

    def decide(self, files):
        output, dist = self.folder / "output", self.folder / "dist"
        output.write_text("")
        dist.mkdir(exist_ok=True)
        for name, data in files.items():
            (dist / name).write_bytes(data)
        done = subprocess.run(
            [sys.executable, str(SCRIPT), f"{self.address}/pypi", str(dist)],
            env={**os.environ, "GITHUB_OUTPUT": str(output), "no_proxy": "*"},
            check=False,
            capture_output=True,
            text=True,
        )
        return done.returncode, output.read_text(), done.stderr

    def test_a_version_that_pypi_does_not_know_is_uploaded(self):
        self.assertEqual(self.decide(BUILT), (0, "publish=true\n", ""))

    def test_a_second_run_with_the_same_files_ends_green_and_uploads_nothing(self):
        self.holds(BUILT)
        self.assertEqual(self.decide(BUILT), (0, "publish=false\n", ""))

    def test_the_same_files_packed_at_another_time_are_the_same(self):
        self.holds(BUILT)
        self.assertNotEqual(BUILT_LATER, BUILT)
        self.assertEqual(self.decide(BUILT_LATER), (0, "publish=false\n", ""))

    def refuses(self, files, *named):
        code, output, said = self.decide(files)
        self.assertEqual((code, output), (1, ""))
        self.assertEqual([name for name in (WHEEL, SOURCE) if name in said], list(named))

    def test_other_contents_under_the_same_version_end_red(self):
        self.holds(BUILT)
        self.refuses(CHANGED, WHEEL, SOURCE)
        self.refuses(BUILT | {SOURCE: CHANGED[SOURCE]}, SOURCE)

    def test_a_version_that_lacks_a_file_ends_red(self):
        self.holds({WHEEL: BUILT[WHEEL]})
        self.refuses(BUILT, SOURCE)

    def test_a_pypi_that_gives_no_answer_ends_red(self):
        self.pypi.answers[RELEASE] = 503
        code, output, _ = self.decide(BUILT)
        self.assertNotEqual(code, 0)
        self.assertEqual(output, "")


if __name__ == "__main__":
    unittest.main()
