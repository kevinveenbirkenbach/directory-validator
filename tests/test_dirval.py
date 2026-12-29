import contextlib
import hashlib
import os
import json
import shutil
import tempfile
import unittest
from unittest import mock

from dirval.core import (
    generate_directory_hash,
    create_stamp_file,
    validate,
    STAMP_FILENAME,
)


class TestDirectoryValidator(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="dirval_test_")
        os.makedirs(os.path.join(self.tmpdir, "subdir"), exist_ok=True)
        with open(os.path.join(self.tmpdir, "a.txt"), "w") as f:
            f.write("hello\n")
        with open(os.path.join(self.tmpdir, "subdir", "b.txt"), "w") as f:
            f.write("world\n")

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_generate_hash_consistency(self):
        h1 = generate_directory_hash(self.tmpdir)
        h2 = generate_directory_hash(self.tmpdir)
        self.assertIsInstance(h1, str)
        self.assertEqual(h1, h2, "Hash should be deterministic for unchanged directories")

    def test_generate_hash_nonexistent_dir(self):
        missing = os.path.join(self.tmpdir, "does_not_exist")
        h = generate_directory_hash(missing)
        self.assertEqual(h, -1)

    def test_stamp_creation_and_successful_validation(self):
        create_stamp_file(self.tmpdir)

        stamp_path = os.path.join(self.tmpdir, STAMP_FILENAME)
        self.assertTrue(os.path.exists(stamp_path))

        with open(stamp_path, "r") as f:
            data = json.load(f)
        self.assertIn("hash", data)
        self.assertIn("date", data)

        with self.assertRaises(SystemExit) as cm:
            validate(self.tmpdir)
        self.assertEqual(cm.exception.code, 0)

    def test_validation_fails_when_changed(self):
        create_stamp_file(self.tmpdir)

        with open(os.path.join(self.tmpdir, "new_file.txt"), "w") as f:
            f.write("change\n")

        with self.assertRaises(SystemExit) as cm:
            validate(self.tmpdir)
        self.assertEqual(cm.exception.code, 1, "Validation should fail after changes")

    def exit_code_of_validate(self):
        with self.assertRaises(SystemExit) as cm:
            validate(self.tmpdir)
        return cm.exception.code

    def write_stamp(self, text):
        with open(os.path.join(self.tmpdir, STAMP_FILENAME), "w") as f:
            f.write(text)

    def test_validation_fails_when_a_file_was_emptied(self):
        create_stamp_file(self.tmpdir)
        open(os.path.join(self.tmpdir, "a.txt"), "w").close()
        self.assertEqual(self.exit_code_of_validate(), 1)

    def test_validation_fails_when_a_link_points_elsewhere(self):
        link = os.path.join(self.tmpdir, "link")
        os.symlink("a.txt", link)
        create_stamp_file(self.tmpdir)
        self.assertEqual(self.exit_code_of_validate(), 0)
        os.remove(link)
        os.symlink("subdir", link)
        self.assertEqual(self.exit_code_of_validate(), 1)

    def test_a_dangling_link_and_a_pipe_can_be_stamped(self):
        os.symlink("nowhere", os.path.join(self.tmpdir, "dangling"))
        os.mkfifo(os.path.join(self.tmpdir, "pipe"))
        create_stamp_file(self.tmpdir)
        self.assertEqual(self.exit_code_of_validate(), 0)

    def test_a_stamp_without_content_hash_covers_the_names_only(self):
        create_stamp_file(self.tmpdir)
        self.write_stamp(json.dumps({"hash": generate_directory_hash(self.tmpdir), "date": "2026-01-16"}))
        with mock.patch("dirval.core.generate_content_hash", side_effect=AssertionError("content was read")):
            self.assertEqual(self.exit_code_of_validate(), 0)

    def test_the_entry_hash_still_covers_the_sorted_names(self):
        create_stamp_file(self.tmpdir)
        with open(os.path.join(self.tmpdir, STAMP_FILENAME)) as f:
            self.assertEqual(json.load(f)["hash"], hashlib.sha256(b"a.txtsubdirsubdir/b.txt").hexdigest())

    def test_a_file_that_holds_no_stamp_exits_with_code_3(self):
        create_stamp_file(self.tmpdir)
        for text in (
            "", "{", "[]", "null", "{}",
            '{"hash": null}', '{"hash": ""}', '{"hash": 5}', '{"hash": "a"}',
            json.dumps({"hash": 64 * "a", "content_hash": None}), json.dumps({"hash": 64 * "a", "content_hash": "a"}),
        ):
            with self.subTest(text=text):
                self.write_stamp(text)
                self.assertEqual(self.exit_code_of_validate(), 3)

    def test_a_directory_that_cannot_be_read_exits_with_code_4(self):
        create_stamp_file(self.tmpdir)
        scandir = os.scandir

        def broken_scandir(path):
            if str(path).endswith("subdir"):
                raise OSError(5, "Input/output error", str(path))
            return scandir(path)

        with mock.patch("os.scandir", broken_scandir):
            self.assertEqual(self.exit_code_of_validate(), 4)
        with mock.patch("pathlib.Path.open", side_effect=OSError(5, "Input/output error")):
            self.assertEqual(self.exit_code_of_validate(), 4)

    def test_an_entry_that_does_not_tell_what_it_is_exits_with_code_4(self):
        create_stamp_file(self.tmpdir)
        lstat = os.lstat

        def broken_lstat(path, **options):
            if str(path).endswith("a.txt"):
                raise PermissionError(13, "Permission denied", str(path))
            return lstat(path, **options)

        with mock.patch("os.lstat", broken_lstat):
            self.assertEqual(self.exit_code_of_validate(), 4)
        entry = mock.Mock(is_dir=mock.Mock(side_effect=OSError(5, "Input/output error")))
        entry.name = "subdir"
        with mock.patch("os.scandir", return_value=contextlib.nullcontext([entry])):
            self.assertEqual(self.exit_code_of_validate(), 4)

    def test_a_directory_that_goes_away_exits_with_code_4(self):
        create_stamp_file(self.tmpdir)
        away = f"{self.tmpdir}-away"

        def load_and_take_away(text):
            os.rename(self.tmpdir, away)
            return json.JSONDecoder().decode(text)

        with mock.patch("json.loads", load_and_take_away):
            self.assertEqual(self.exit_code_of_validate(), 4)
        os.rename(away, self.tmpdir)

    def test_a_stamp_that_cannot_be_reached_exits_with_code_4(self):
        create_stamp_file(self.tmpdir)
        with mock.patch("pathlib.Path.exists", side_effect=PermissionError(13, "Permission denied")):
            self.assertEqual(self.exit_code_of_validate(), 4)

    def test_stamp_exists_exits_with_code_2(self):
        create_stamp_file(self.tmpdir)
        with self.assertRaises(SystemExit) as cm:
            create_stamp_file(self.tmpdir)
        self.assertEqual(cm.exception.code, 2)

    def test_missing_stamp_exits_with_code_3(self):
        with self.assertRaises(SystemExit) as cm:
            validate(self.tmpdir)
        self.assertEqual(cm.exception.code, 3)

    def test_hash_ignores_stamp_file(self):
        before = generate_directory_hash(self.tmpdir)
        create_stamp_file(self.tmpdir)
        after = generate_directory_hash(self.tmpdir)
        self.assertEqual(before, after, "Hash must not change after creating the stamp file")

    def test_stamp_nonexistent_directory_exits_with_code_3(self):
        missing = os.path.join(self.tmpdir, "does_not_exist")
        with self.assertRaises(SystemExit) as cm:
            create_stamp_file(missing)
        self.assertEqual(cm.exception.code, 3)

    def test_stamp_path_is_file_exits_with_code_3(self):
        file_path = os.path.join(self.tmpdir, "somefile.txt")
        with open(file_path, "w") as f:
            f.write("not a directory\n")

        with self.assertRaises(SystemExit) as cm:
            create_stamp_file(file_path)
        self.assertEqual(cm.exception.code, 3)

    def test_validate_nonexistent_directory_exits_with_code_3(self):
        missing = os.path.join(self.tmpdir, "does_not_exist")
        with self.assertRaises(SystemExit) as cm:
            validate(missing)
        self.assertEqual(cm.exception.code, 3)

    def test_validate_path_is_file_exits_with_code_3(self):
        file_path = os.path.join(self.tmpdir, "somefile.txt")
        with open(file_path, "w") as f:
            f.write("not a directory\n")

        with self.assertRaises(SystemExit) as cm:
            validate(file_path)
        self.assertEqual(cm.exception.code, 3)

    def test_a_file_that_cannot_be_read_while_stamping_exits_with_code_4(self):
        with mock.patch("pathlib.Path.open", side_effect=OSError(5, "Input/output error")):
            with self.assertRaises(SystemExit) as cm:
                create_stamp_file(self.tmpdir)
        self.assertEqual(cm.exception.code, 4)

    def test_a_directory_that_goes_away_while_stamping_exits_with_code_4(self):
        with mock.patch("dirval.core.generate_directory_hash", return_value=-1):
            with self.assertRaises(SystemExit) as cm:
                create_stamp_file(self.tmpdir)
        self.assertEqual(cm.exception.code, 4)

    def test_a_deeply_nested_stamp_file_exits_with_code_3(self):
        create_stamp_file(self.tmpdir)
        with mock.patch("json.loads", side_effect=RecursionError("maximum recursion depth exceeded")):
            self.assertEqual(self.exit_code_of_validate(), 3)

    def test_a_non_utf8_entry_name_can_be_stamped_and_validated(self):
        if os.name != "posix":
            self.skipTest("non-UTF-8 byte filenames require POSIX")
        with open(os.path.join(os.fsencode(self.tmpdir), b"bad-\xff.txt"), "wb") as f:
            f.write(b"data\n")
        create_stamp_file(self.tmpdir)
        self.assertEqual(self.exit_code_of_validate(), 0)
