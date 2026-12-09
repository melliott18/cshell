"""Fail-closed validation orchestration; no real workload is retried."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import tempfile
import unittest

import validate


class Validation(unittest.TestCase):
    def check_statuses(self, statuses, expected, calls):
        with tempfile.TemporaryDirectory() as temporary, \
                patch.object(validate, 'OUT', Path(temporary)), \
                patch('validate.subprocess.run') as run:
            run.side_effect = [SimpleNamespace(returncode=n) for n in statuses]
            self.assertEqual(validate.main(run), expected)
            self.assertEqual(run.call_count, calls)
            self.assertEqual(len(list(Path(temporary).glob('*.json'))), calls)
            for call in run.call_args_list:
                self.assertNotIn('shell', call.kwargs)

    def test_suite_preserves_every_predecessor_command_and_status(self):
        here = Path(__file__).resolve().parent
        original = (here.with_name('csh-142') / 'validate.py').read_text()
        current = (here / 'suite.py').read_text()
        current = current.replace(
            "out = Path(os.environ.get('CSH144_OUTPUT', 'build/csh142-validation'))",
            "out = Path('build/csh142-validation')")
        self.assertEqual(current.splitlines()[1:], original.splitlines()[1:])

    def test_success_requires_both_stability_checks_and_validation(self):
        self.check_statuses([0, 0, 0], 0, 3)

    def test_preflight_failure_stops_validation(self):
        self.check_statuses([1], 1, 1)

    def test_validation_failure_is_retained_and_still_bracketed(self):
        self.check_statuses([0, 1, 0], 1, 3)

    def test_closing_instability_rejects_passing_validation(self):
        self.check_statuses([0, 0, 1], 1, 3)

    def test_no_overwrite_or_automatic_retry(self):
        with tempfile.TemporaryDirectory() as temporary, \
                patch.object(validate, 'OUT', Path(temporary)), \
                patch('validate.subprocess.run') as run:
            record = Path(temporary) / 'linux-stability-before.log'
            record.write_text('retained failure')
            with self.assertRaises(SystemExit):
                validate.main(run)
            run.assert_not_called()
            self.assertEqual(record.read_text(), 'retained failure')


if __name__ == '__main__':
    unittest.main()
