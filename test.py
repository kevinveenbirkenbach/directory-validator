import os
import json
import shutil
import tempfile
import unittest

from main import (
    generate_directory_hash,
    create_stemp_file,
    validate,
)


class TestDirectoryValidator(unittest.TestCase):
    def setUp(self):
        # Fresh temporary directory for each test
        self.tmpdir = tempfile.mkdtemp(prefix="dirval_test_")
        # Create example directory structure
        os.makedirs(os.path.join(self.tmpdir, "subdir"), exist_ok=True)
        with open(os.path.join(self.tmpdir, "a.txt"), "w") as f:
            f.write("hello\n")
        with open(os.path.join(self.tmpdir, "subdir", "b.txt"), "w") as f:
            f.write("world\n")

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    # --- generate_directory_hash ---

    def test_generate_hash_consistency(self):
        h1 = generate_directory_hash(self.tmpdir)
        h2 = generate_directory_hash(self.tmpdir)
        self.assertIsInstance(h1, str)
        self.assertEqual(h1, h2, "Hash should be deterministic for unchanged directories")

    def test_generate_hash_nonexistent_dir(self):
        missing = os.path.join(self.tmpdir, "does_not_exist")
        h = generate_directory_hash(missing)
        self.assertEqual(h, -1)

    # --- create_stemp_file + validate ---

    def test_stamp_creation_and_successful_validation(self):
        # Create stamp
        create_stemp_file(self.tmpdir)

        # Stamp file exists?
        stamp_path = os.path.join(self.tmpdir, "directory_stemp.json")
        self.assertTrue(os.path.exists(stamp_path))

        # Stamp JSON readable?
        with open(stamp_path, "r") as f:
            data = json.load(f)
        self.assertIn("hash", data)
        self.assertIn("date", data)

        # validate() should exit with code 0
        with self.assertRaises(SystemExit) as cm:
            validate(self.tmpdir)
        self.assertEqual(cm.exception.code, 0)

    def test_validation_fails_when_changed(self):
        create_stemp_file(self.tmpdir)

        # Modify directory (add new file)
        with open(os.path.join(self.tmpdir, "new_file.txt"), "w") as f:
            f.write("change\n")

        with self.assertRaises(SystemExit) as cm:
            validate(self.tmpdir)
        self.assertEqual(cm.exception.code, 1, "Validation should fail after changes")

    def test_stamp_exists_exits_with_code_2(self):
        create_stemp_file(self.tmpdir)
        # Second attempt should exit with code 2
        with self.assertRaises(SystemExit) as cm:
            create_stemp_file(self.tmpdir)
        self.assertEqual(cm.exception.code, 2)

    def test_missing_stamp_exits_with_code_3(self):
        # Without a stamp file -> validate should exit with code 3
        with self.assertRaises(SystemExit) as cm:
            validate(self.tmpdir)
        self.assertEqual(cm.exception.code, 3)

    def test_hash_ignores_stamp_file(self):
        # Hash before creating stamp
        before = generate_directory_hash(self.tmpdir)

        # Create stamp
        create_stemp_file(self.tmpdir)

        # Hash after creating stamp (should ignore the stamp file)
        after = generate_directory_hash(self.tmpdir)
        self.assertEqual(
            before, after,
            "Hash must not change after creating the stamp file in the directory root",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
