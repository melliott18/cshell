"""Negative controls against the retained CSH-145 evidence verifier."""
import copy
import unittest
from unittest.mock import patch

import verify


class EvidenceTests(unittest.TestCase):
    def reject(self, mutate, message):
        record = copy.deepcopy(verify.load('native-recursive-cycles'))
        mutate(record)
        with patch.object(verify, 'load', return_value=record):
            with self.assertRaisesRegex(SystemExit, message):
                verify.verify()

    def test_missing_case(self):
        self.reject(lambda r: r['cases'].pop(), 'missing/duplicate assertions')

    def test_duplicate_case(self):
        self.reject(lambda r: r['cases'].__setitem__(1, copy.deepcopy(r['cases'][0])), 'missing/duplicate assertions')

    def test_missing_source(self):
        self.reject(lambda r: r['source_identity']['files'].pop('tests/host_filesystem_ls_recursive_cycles.py'), 'source set/hash mismatch')

    def test_cleanup_failure(self):
        self.reject(lambda r: r['cases'][0].__setitem__('cleanup', False), 'failed assertion/cleanup')

    def test_incorrect_output(self):
        self.reject(lambda r: r['cases'][0]['actual']['stdout'].__setitem__('hex', b'wrong\n'.hex()), 'cycle output mismatch')

    def test_success_status_after_cycle(self):
        def mutate(report):
            row = next(r for r in report['cases'] if r['ls_recursive_cycles_environment']['spec']['follow'] == 'L')
            row['actual']['status'] = 0
        self.reject(mutate, "cycle status mismatch")


if __name__ == '__main__':
    unittest.main()
