"""Reject incomplete or failed stability evidence without historical fallback."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from verify import stability


class StabilityEvidence(unittest.TestCase):
    def check(self, change=None):
        with tempfile.TemporaryDirectory() as temporary:
            evidence = Path(temporary)
            command = {'status': 0, 'argv': ['python3', 'diagnose-boundary.py', '--iterations', '10000']}
            rows = [{'uid': 10001}, {'iterations': 10000, 'rechecks_per_chain': 5, 'failures': 0}]
            if change:
                change(command, rows)
            (evidence / 'linux-stability-before.json').write_text(json.dumps(command))
            (evidence / 'linux-stability-before.log.gz').write_bytes(gzip.compress(
                '\n'.join(json.dumps(row) for row in rows).encode()))
            return stability(evidence, 'before')

    def test_complete_success(self):
        self.assertEqual(self.check()['failures'], 0)

    def test_nonzero_command_rejected(self):
        with self.assertRaises(AssertionError):
            self.check(lambda command, rows: command.update(status=1))

    def test_failure_count_rejected(self):
        with self.assertRaises(AssertionError):
            self.check(lambda command, rows: rows[-1].update(failures=1))

    def test_hidden_intermediate_failure_rejected(self):
        with self.assertRaises(AssertionError):
            self.check(lambda command, rows: rows.insert(1, {'errors': ['boundary changed']}))

    def test_reduced_iterations_rejected(self):
        with self.assertRaises(AssertionError):
            self.check(lambda command, rows: rows[-1].update(iterations=100))

    def test_wrong_identity_rejected(self):
        with self.assertRaises(AssertionError):
            self.check(lambda command, rows: rows[0].update(uid=0))

    def test_missing_evidence_has_no_fallback(self):
        with tempfile.TemporaryDirectory() as temporary, self.assertRaises(FileNotFoundError):
            stability(Path(temporary), 'before')


if __name__ == '__main__':
    unittest.main()
