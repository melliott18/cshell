"""Fail-closed validation orchestration; no real workload is retried."""
from pathlib import Path
import os
import subprocess
from types import SimpleNamespace
from unittest.mock import patch
import tempfile
import unittest

import validate


class Validation(unittest.TestCase):
    def test_vm_quiescence_requires_disposable_marker_even_as_root(self):
        script = Path(__file__).with_name('quiesce-vm.sh').resolve()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, body in (('id', 'echo 0'), ('cat', 'exit 1'),
                               ('systemctl', 'touch systemctl-was-called')):
                command = root / name
                command.write_text('#!/bin/sh\n' + body + '\n')
                command.chmod(0o755)
            result = subprocess.run(['bash', str(script)], cwd=root,
                                    env={**os.environ, 'PATH': str(root) + ':' + os.defpath},
                                    capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b'explicitly marked disposable', result.stderr)
            self.assertFalse((root / 'systemctl-was-called').exists())

    def test_launcher_does_not_replace_retained_image_identity(self):
        script = Path(__file__).with_name('linux.sh').resolve()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'build').mkdir()
            record = root / 'build/csh144-image.json'
            record.write_text('retained image identity')
            docker = root / 'docker'
            docker.write_text('#!/bin/sh\ntouch docker-was-called\n')
            docker.chmod(0o755)
            result = subprocess.run(['sh', str(script)], cwd=root,
                                    env={**os.environ, 'PATH': str(root) + ':' + os.defpath},
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(record.read_text(), 'retained image identity')
            self.assertFalse((root / 'docker-was-called').exists())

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
