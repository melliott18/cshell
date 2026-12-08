"""Regression checks for evidence routing without modifying historical records."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys

from verify import verifier


class EvidenceRouting(unittest.TestCase):
    def test_separate_evidence_directory_and_summary(self):
        original = (verifier.HERE / 'summary.json').read_bytes()
        with tempfile.TemporaryDirectory() as temporary:
            evidence = Path(temporary)
            for source in verifier.HERE.glob('native-*'):
                (evidence / source.name).symlink_to(source)
            with contextlib.redirect_stdout(io.StringIO()):
                verifier.verify(('native',), {'native': evidence}, evidence / 'summary.json')
            self.assertEqual(json.loads((evidence / 'summary.json').read_text()),
                             json.loads(original))
        self.assertEqual((verifier.HERE / 'summary.json').read_bytes(), original)

    def test_alternate_command_failure_is_not_hidden_by_original(self):
        with tempfile.TemporaryDirectory() as temporary:
            evidence = Path(temporary)
            commands = json.loads((verifier.HERE / 'native-commands.json').read_text())
            commands[4]['status'] = 1
            (evidence / 'native-commands.json').write_text(json.dumps(commands))
            with self.assertRaises(AssertionError):
                verifier.verify(('native',), {'native': evidence}, evidence / 'summary.json')
            self.assertFalse((evidence / 'summary.json').exists())

    def test_missing_alternate_evidence_does_not_fall_back(self):
        with tempfile.TemporaryDirectory() as temporary:
            evidence = Path(temporary)
            with self.assertRaises(FileNotFoundError):
                verifier.verify(('native',), {'native': evidence}, evidence / 'summary.json')
            self.assertFalse((evidence / 'summary.json').exists())

    def test_unqualified_profile_failure_must_match_exactly(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(AssertionError):
                verifier.verify(('linux',), {'linux': Path(__file__).resolve().parent},
                                Path(temporary) / 'summary.json',
                                unqualified_profile_failures={'linux': [('wrong-case', 'stdin', [])]})

    def test_completion_audit_returns_failure_for_unresolved_qualification(self):
        here = Path(__file__).resolve().parent
        result = subprocess.run([sys.executable, str(here / 'verify.py')],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(result.returncode, 1, result.stderr.decode())
        self.assertEqual(result.stderr, b'')
        self.assertIn(b'Linux qualification remains BLOCKED', result.stdout)
        summary = json.loads((here / 'summary.json').read_text())
        self.assertFalse(summary['linux']['qualification_passed'])
        self.assertEqual(summary['linux']['totals']['profile']['FAIL'], 1)


if __name__ == '__main__':
    unittest.main()
