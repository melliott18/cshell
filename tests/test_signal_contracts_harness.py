"""Require complete, strict exit-operand evidence in every invocation mode."""
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import signal_contracts


class SignalContractCoverageTests(unittest.TestCase):
    def test_exit_operand_matrix_is_complete_and_strict(self):
        captured = []

        def capture_suite(argv, **kwargs):
            self.assertTrue(kwargs['check'])
            self.assertEqual(kwargs['timeout'], 600)
            suite = Path(argv[argv.index('--suite') + 1])
            captured.extend(json.loads(suite.read_text())['cases'])
            return subprocess.CompletedProcess(argv, 0)

        probes = [subprocess.CompletedProcess([], 0, b'', b''),
                  subprocess.CompletedProcess([], 0, b"trap -- '-' EXIT\n", b'')]
        with patch('signal_contracts.sys.argv', ['signals', '/unused/cshell', '/unused/helper']), \
                patch('signal_contracts.bounded_run', side_effect=probes), \
                patch('signal_contracts.subprocess.run', side_effect=capture_suite):
            signal_contracts.main()
        operands = [c for c in captured if c['name'].startswith('signal contracts: exit operand ')]
        expected = {(n, mode) for n in range(256) for mode in ('string', 'file', 'stdin')}
        observed = set()
        for fixture in operands:
            n = int(fixture['expect']['stdout'].strip())
            name = fixture['name']
            mode = name.rsplit('(', 1)[1][:-1]
            key = (n, mode)
            self.assertNotIn(key, observed)
            observed.add(key)
            self.assertEqual(fixture['expect'], dict(stdout=f'{n}\n', stderr='', status=0))
            self.assertNotIn('timeout', fixture)
            script = f'(exit {n}); printf "%s\\n" "$?"\n'
            if mode == 'string':
                self.assertEqual(fixture['args'], ['-c', script])
            elif mode == 'file':
                self.assertEqual(fixture['args'], ['script'])
                self.assertEqual(fixture['setup'], {'script': script})
            else:
                self.assertEqual(fixture['stdin'], script)
        self.assertEqual(observed, expected)
        self.assertEqual(len(operands), 768)


if __name__ == '__main__':
    unittest.main()
