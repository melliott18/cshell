"""Verify development artifact identity and refusal of misleading packages."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "ci_package", Path(__file__).resolve().parents[1] / "tools/ci/package.py")
ci_package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci_package)


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        old = Path.cwd()
        os.chdir(self.temporary.name)
        self.addCleanup(os.chdir, old)
        self.binary = Path("cshell")
        self.binary.write_bytes(b"tested executable fixture\n")
        self.binary.chmod(0o755)
        self.sha = "a" * 40
        for target, value in (("system", "Linux"), ("machine", "x86_64")):
            mock = patch.object(ci_package.platform, target, return_value=value)
            mock.start()
            self.addCleanup(mock.stop)
        mock = patch.object(ci_package.subprocess, "check_output", return_value=self.sha + "\n")
        mock.start()
        self.addCleanup(mock.stop)

    def test_archive_contains_tested_binary_and_verifiable_identity(self):
        ci_package.package(self.sha, Path("dist"))
        archive = next(Path("dist").glob("*.tar.gz"))
        with tarfile.open(archive) as bundle:
            binary = bundle.extractfile("cshell").read()
            manifest = json.load(bundle.extractfile("manifest.json"))
            self.assertEqual(bundle.getnames(), ["cshell", "manifest.json"])
        self.assertEqual(binary, self.binary.read_bytes())
        self.assertEqual(manifest["commit"], self.sha)
        self.assertEqual(manifest["sha256"], hashlib.sha256(binary).hexdigest())
        self.assertEqual(manifest["architecture"], "x86_64")

    def test_mismatched_source_cannot_produce_artifact(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            ci_package.package("b" * 40, Path("dist"))
        self.assertFalse(Path("dist").exists())

    def test_missing_or_nonexecutable_binary_cannot_produce_artifact(self):
        self.binary.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "build the executable"):
            ci_package.package(self.sha, Path("dist"))
        self.assertFalse(Path("dist").exists())

    def test_existing_artifacts_are_not_overwritten(self):
        Path("dist").mkdir()
        marker = Path("dist/retained")
        marker.write_text("previous evidence")
        with self.assertRaises(FileExistsError):
            ci_package.package(self.sha, Path("dist"))
        self.assertEqual(marker.read_text(), "previous evidence")


if __name__ == "__main__":
    unittest.main()
