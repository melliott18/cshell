"""Negative controls for CSH-073 qualification and owned-process cleanup."""
import copy
import os
from pathlib import Path
import signal
import sys
import tempfile
import unittest

from host_text import run_case, stream_matches
from host_text_cases import UTILITIES, case, cases, crc
from host_text_boundaries import signal_case


class TextEvidenceTests(unittest.TestCase):
    def test_live_stream_rejects_buffering_and_missing_copies(self):
        from host_text_streams import run_case as stream_case
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            provider = root/'provider'
            for tool, program in (
                ('cat', 'import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())'),
                ('tee', 'import os; [open(n,"wb").close() for n in ("one","two")]; '
                        '\nwhile True:\n b=os.read(0,4096)\n if not b: break\n os.write(1,b)')):
                provider.write_text('#!'+sys.executable+'\n'+program+'\n')
                provider.chmod(0o700)
                row = stream_case(Path('/bin/sh'), os.defpath, str(provider),
                                  tool, 'unbuffered-live', 'direct', root, timeout=.3)
                self.assertEqual(row['verdict'], 'FAIL')
                self.assertTrue(row['leader_reaped'])
                self.assertTrue(row['fixture_removed'])

    def test_crc_independent_known_answers(self):
        self.assertEqual(crc(b''), 4294967295)
        self.assertEqual(crc(b'123456789'), 930766865)

    def test_every_provider_has_positive_and_error_evidence(self):
        rows=list(cases('en_US.UTF-8', True))
        self.assertEqual(len({r['id'] for r in rows}),len(rows))
        self.assertEqual({r['utility'] for r in rows},set(UTILITIES))
        for tool in UTILITIES:
            self.assertTrue(any(r['utility']==tool and r['status']==0 for r in rows))
        self.assertFalse(any('gap' in r for r in rows))

    def test_numeric_padding_cannot_hide_changed_counts_or_output(self):
        row=next(r for r in cases() if r['id']=='wc/counts')
        self.assertTrue(stream_matches(row,'stdout',b'  1  3 13\n'))
        for bad in (b'1 4 13\n',b'1 3 13\nextra',b'1 3 13',b'1\n3 13\n'):
            self.assertFalse(stream_matches(row,'stdout',bad))
        od=next(r for r in cases() if r['id']=='od/skip-count')
        self.assertTrue(stream_matches(od,'stdout',b' 3 4 5 6\n'))
        for bad in (b'3 4 5 7\n',b'3 4 5 6 rubbish\n',b'3 4 5 6 7\n'):
            self.assertFalse(stream_matches(od,'stdout',bad))

    def test_darwin_write_observer_rejects_wrong_pid_and_nonwrite_samples(self):
        from host_text_observer import sampled_write
        sample = 'Process: cat [123]\nCall graph:\n  20 write  (in libsystem_kernel.dylib) + 8\nTotal number in stack\n'
        self.assertTrue(sampled_write(sample,123))
        self.assertFalse(sampled_write(sample,124))
        self.assertFalse(sampled_write(sample.replace('20 write','20 read'),123))
        self.assertFalse(sampled_write(sample.replace('20 write','1 write'),123))
        self.assertFalse(sampled_write(sample.replace('Call graph:','Summary:'),123))

    def test_fault_requires_injection_attestation(self):
        from unittest.mock import patch, MagicMock
        from host_text_faults import run_case as fault_run
        child=MagicMock()
        child.returncode=0
        with patch('host_text_faults.subprocess.Popen',return_value=child), \
             patch('host_text_faults.collect',return_value=(b'alpha\nbeta\ngamma\n'*200,b'')), \
             patch('host_text_faults.finish',return_value=True):
            row=fault_run(Path('/bin/sh'),os.defpath,Path('/unused'),
                         'cat','read-short','direct')
        self.assertEqual(row['verdict'],'FAIL')
        self.assertTrue(row['fixture_removed'])

    def test_unknown_disk_attachment_keeps_image_for_recovery(self):
        import json, subprocess
        from unittest.mock import patch
        import host_text_capacity
        with tempfile.TemporaryDirectory() as temporary:
            record=Path(temporary)/'result.json'
            def command(argv, **kwargs):
                if argv[1]=='create':
                    Path(argv[-1]).write_bytes(b'private test image')
                    return subprocess.CompletedProcess(argv,0,b'created',b'')
                if argv[1]=='attach':
                    raise subprocess.TimeoutExpired(argv,30)
                raise subprocess.CalledProcessError(1,argv,stderr=b'unknown attachment')
            with patch.object(host_text_capacity.platform,'system',return_value='Darwin'), \
                 patch.object(host_text_capacity.subprocess,'run',side_effect=command):
                self.assertEqual(host_text_capacity.run(Path('/bin/sh'),os.defpath,record),1)
            metadata=json.loads(record.with_suffix('.capacity.json').read_text())
            self.assertFalse(metadata['detached'])
            self.assertFalse(metadata['fixture_removed'])
            self.assertTrue(Path(metadata['image']).exists())
            self.assertIn('attachment_query_error',metadata)

    def test_effect_failure_is_not_a_pass(self):
        with tempfile.TemporaryDirectory() as root:
            tool=Path(root)/'fake'
            tool.write_text('#!/bin/sh\nexit 0\n')
            tool.chmod(0o700)
            row=run_case(Path('/bin/sh'),os.defpath,{'split':{'path':str(tool)}},
                         case('split','effect',files={'xaa':b'expected'}),'direct',Path(root))
            self.assertEqual(row['verdict'],'FAIL')
            self.assertTrue(row['fixture_removed'])

    def test_signal_cleanup_and_inherited_ignore(self):
        old=signal.signal(signal.SIGINT,signal.SIG_IGN)
        try:
            with tempfile.TemporaryDirectory() as root:
                # A selected fake provider that exits before opening the FIFO
                # must fail rendezvous and still be reaped, never PASS.
                row=signal_case(Path('/bin/sh'),os.defpath,'/usr/bin/true',
                                'cat','read-termination','direct',Path(root))
                self.assertEqual(row['verdict'],'FAIL')
                self.assertTrue(row['leader_reaped'])
                self.assertTrue(row['fixture_removed'])
                from host_text_boundaries import launch, finish
                import subprocess
                child=launch(Path('/bin/sh'),os.defpath,sys.executable,
                    ['-c','import signal; print(signal.getsignal(signal.SIGINT) != signal.SIG_IGN)'],
                    'direct',Path(root),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE)
                try:
                    out,err=child.communicate(timeout=2)
                    self.assertEqual((out,err,child.returncode),(b'True\n',b'',0))
                finally:
                    self.assertTrue(finish(child))
        finally:
            signal.signal(signal.SIGINT,old)

    def test_boundary_capture_has_a_byte_limit(self):
        import subprocess
        import time
        from host_text_boundaries import collect, launch, finish
        with tempfile.TemporaryDirectory() as root:
            child=launch(Path('/bin/sh'),os.defpath,sys.executable,
                ['-c','import os; os.write(2, b"x" * 100000)'],
                'direct',Path(root),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE)
            try:
                with self.assertRaisesRegex(RuntimeError,'65536'):
                    collect(child,time.monotonic()+2)
            finally:
                self.assertTrue(finish(child))

    def test_timeout_kills_and_reaps_owned_provider(self):
        with tempfile.TemporaryDirectory() as root:
            # exec preserves the owned PID; no grandchild or unrelated process.
            tool=Path(root)/'stalled'
            tool.write_text('#!/bin/sh\nexec '+sys.executable+" -c 'import time; time.sleep(30)'\n")
            tool.chmod(0o700)
            row=signal_case(Path('/bin/sh'),os.defpath,str(tool),
                            'cat','read-termination','direct',Path(root))
            self.assertEqual(row['verdict'],'FAIL')
            self.assertIn('never opened',row['error'])
            self.assertTrue(row['leader_reaped'])
            self.assertTrue(row['fixture_removed'])

    def test_large_file_oracle_rejects_corruption_truncation_and_trailing_data(self):
        from host_text_data import check_recipe, write_recipe, MAX_FILE
        from host_text_extended import repeat
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'result'
            recipe=[repeat(b'ab', 65536), repeat(b'end', 1)]
            metadata=write_recipe(path,recipe)
            self.assertEqual(metadata['bytes'],131075)
            self.assertTrue(check_recipe(path,recipe)['matches'])
            with path.open('r+b') as stream:
                stream.seek(65537)
                stream.write(b'X')
            self.assertEqual(check_recipe(path,recipe)['first_mismatch_offset'],65537)
            write_recipe(path,recipe)
            with path.open('r+b') as stream:
                stream.truncate(100)
            self.assertEqual(check_recipe(path,recipe)['first_mismatch_offset'],100)
            write_recipe(path,recipe)
            with path.open('ab') as stream:
                stream.write(b'extra')
            self.assertEqual(check_recipe(path,recipe)['first_mismatch_offset'],131075)
            with self.assertRaises(ValueError):
                write_recipe(path,repeat(b'x',MAX_FILE+1))

    def test_direct_large_output_cannot_pass_with_wrong_data(self):
        from host_text_extended import repeat
        with tempfile.TemporaryDirectory() as root:
            tool=Path(root)/'fake'
            tool.write_text('#!/bin/sh\nprintf wrong\n')
            tool.chmod(0o700)
            row=run_case(Path('/bin/sh'),os.defpath,{'cat':{'path':str(tool)}},
                case('cat','generated',stdout_file='result',
                     generated_inputs={'input':repeat(b'x',131072)},
                     generated_files={'result':repeat(b'x',131072)}),'direct',Path(root))
            self.assertEqual(row['verdict'],'FAIL')
            self.assertEqual(row['actual']['generated_files']['result']['first_mismatch_offset'],0)
            self.assertTrue(row['fixture_removed'])

    def test_file_adapter_preserves_default_sigpipe(self):
        import subprocess
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'input'
            path.write_bytes(b'x'*(2*1024*1024))
            adapter=Path(__file__).with_name('host_text_io.py')
            child=subprocess.Popen([sys.executable,str(adapter),str(path),'-','/bin/cat'],
                                   stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            child.stdout.close()
            try:
                self.assertEqual(child.wait(timeout=3),-signal.SIGPIPE)
                self.assertEqual(child.stderr.read(),b'')
            finally:
                if child.poll() is None:
                    child.kill()
                child.wait()
                child.stderr.close()

    def test_ignored_signal_probe_cannot_accept_default_termination(self):
        from host_text_interruptions import run_case as signal_run
        with tempfile.TemporaryDirectory() as root:
            tool=Path(root)/'false-ignore'
            # This executable copies the ready marker to both sinks but never
            # ignores SIGINT; an argument called -i is not proof of the policy.
            tool.write_text('#!'+sys.executable+'\nimport os,signal\n'
                'signal.signal(signal.SIGINT,signal.SIG_DFL)\n'
                'data=os.read(0,6)\nopen("copy","wb").write(data)\n'
                'os.write(1,data)\nos.read(0,1)\n')
            tool.chmod(0o700)
            row=signal_run(Path('/bin/sh'),os.defpath,str(tool),'tee',
                           'int-ignore','direct',Path(root))
            self.assertEqual(row['verdict'],'FAIL')
            self.assertTrue(row['leader_reaped'])
            self.assertTrue(row['fixture_removed'])

    def test_contract_map_rejects_missing_sections_and_dangling_cases(self):
        from host_text_contracts import load, validate
        data=load()
        self.assertEqual(validate(data),[])
        missing=copy.deepcopy(data)
        del missing['utilities'][0]['sections']['OPTIONS']
        self.assertTrue(any('sections' in error for error in validate(missing)))
        group=copy.deepcopy(data)
        group['coverage_groups']['offsets'].pop()
        self.assertTrue(any('coverage group' in error for error in validate(group)))
        dangling=copy.deepcopy(data)
        dangling['utilities'][0]['cases'].append('cat/invented')
        self.assertTrue(any('unknown case' in error for error in validate(dangling)))


class DarwinWriteObserverTests(unittest.TestCase):
    SAMPLE = ('Process: cat [123]\nCall graph:\n'
              '  20 write  (in libsystem_kernel.dylib) + 8\nTotal number in stack\n')

    def observe_transition(self, report):
        import subprocess
        import time
        from unittest.mock import Mock, patch
        import host_text_observer as observer
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            launcher, provider = directory/'launcher', directory/'provider'
            launcher.write_bytes(b'launcher')
            provider.write_bytes(b'provider')
            process = Mock(pid=123)
            process.poll.return_value = None
            original_exists, original_read = Path.exists, Path.read_bytes

            def exists(path):
                if str(path) == '/proc/self/wchan':
                    return False
                return str(path) == '/usr/bin/sample' or original_exists(path)

            def read_bytes(path):
                return b'controlled sampler' if str(path) == '/usr/bin/sample' else original_read(path)

            def sample(argv, **kwargs):
                # Attaching while proc_pidpath still names the launcher is the
                # actual race: image identity alone cannot satisfy the oracle.
                self.assertEqual(image.call_count, 2)
                self.assertGreater(kwargs['timeout'], 0)
                self.assertLessEqual(kwargs['timeout'], 4)
                if report is not None:
                    Path(argv[-1]).write_text(report)
                return subprocess.CompletedProcess(argv, 0, b'', b'controlled sampler diagnostic')

            with patch.object(Path, 'exists', exists), patch.object(Path, 'read_bytes', read_bytes), \
                 patch.object(observer, 'darwin_process_path',
                              side_effect=[str(launcher), str(provider), str(provider)]) as image, \
                 patch.object(observer.subprocess, 'run', side_effect=sample), \
                 patch.object(observer.time, 'sleep'):
                return observer.observe_write(process, directory, time.monotonic()+5, provider)

    def test_exec_rendezvous_precedes_sampling_and_preserves_write_attestation(self):
        observation = self.observe_transition(self.SAMPLE)
        self.assertEqual(observation['sample'], self.SAMPLE)
        self.assertEqual(observation['sampler']['status'], 0)
        for invalid in (self.SAMPLE.replace('[123]', '[124]'),
                        self.SAMPLE.replace('20 write', '20 read'),
                        self.SAMPLE.replace('20 write', '1 write'),
                        self.SAMPLE.replace('Call graph:', 'Summary:')):
            with self.subTest(report=invalid), self.assertRaisesRegex(RuntimeError, 'blocked in write'):
                self.observe_transition(invalid)

    def test_zero_sampler_status_without_report_is_failure_with_diagnostics(self):
        with self.assertRaisesRegex(RuntimeError, 'no report.*controlled sampler diagnostic'):
            self.observe_transition(None)

    def test_wrong_image_cannot_extend_deadline_or_accept_exited_provider(self):
        from unittest.mock import Mock, patch
        import host_text_observer as observer
        process = Mock(pid=123)
        process.poll.return_value = None
        with tempfile.TemporaryDirectory() as temporary:
            launcher, provider = Path(temporary)/'launcher', Path(temporary)/'provider'
            launcher.touch()
            provider.touch()
            with patch.object(observer, 'darwin_process_path', return_value=str(launcher)), \
                 patch.object(observer.time, 'monotonic', side_effect=[0, 0, 1]), \
                 patch.object(observer.time, 'sleep'):
                with self.assertRaisesRegex(TimeoutError, 'image deadline'):
                    observer.wait_for_selected_image(process, provider, .5)
            process.poll.return_value = 0
            with self.assertRaisesRegex(RuntimeError, 'exited before image rendezvous'):
                observer.wait_for_selected_image(process, provider, 0)


class TextProviderIntegrityTests(unittest.TestCase):
    @staticmethod
    def load_script(relative):
        import importlib.util
        path=Path(__file__).resolve().parents[1]/relative
        spec=importlib.util.spec_from_file_location('provider_test_module',path)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_corrupt_cached_archive_is_rejected_before_extraction(self):
        from unittest.mock import patch
        builder=self.load_script('tools/host-profile/text/build.py')
        with tempfile.TemporaryDirectory() as root:
            destination=Path(root)
            (destination/'downloads').mkdir()
            (destination/'downloads/coreutils.tar.xz').write_bytes(b'not a verified archive')
            with patch.object(builder.subprocess,'check_output',return_value='test compiler'), \
                 patch.object(builder.subprocess,'run') as command:
                with self.assertRaisesRegex(ValueError,'Cached archive checksum mismatch'):
                    builder.build(destination,1)
                command.assert_not_called()
            self.assertFalse((destination/'bin').exists())

    def test_modified_or_wrong_host_provider_cannot_enter_profile(self):
        import hashlib,json
        provision=self.load_script('tools/host-profile/provision.py')
        with tempfile.TemporaryDirectory() as root:
            bindir=Path(root)/'bin'; bindir.mkdir()
            metadata={'recipe':{'system':'Linux'},'executables':{}}
            for name in ('cat','head','cut','tsort','paste','sed','ed','cmp','tail','expand','unexpand','fold','uniq','wc'):
                (bindir/name).write_bytes(b'original provider')
                metadata['executables'][name]={'sha256':hashlib.sha256(b'original provider').hexdigest()}
            (Path(root)/'manifest.json').write_text(json.dumps(metadata))
            self.assertEqual(set(provision.text_overrides(bindir,'Linux')),set(metadata['executables']))
            with self.assertRaisesRegex(ValueError,'does not match this host'):
                provision.text_overrides(bindir,'Darwin')
            (bindir/'cut').write_bytes(b'changed provider')
            with self.assertRaisesRegex(ValueError,'checksum mismatch: cut'):
                provision.text_overrides(bindir,'Linux')


if __name__=='__main__':
    unittest.main()
