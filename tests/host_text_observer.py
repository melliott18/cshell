"""Observe an owned blocked writer without changing its signal/I/O behavior."""
import hashlib
import ctypes
import errno
import os
from pathlib import Path
import re
import subprocess
import time


def darwin_process_path(pid):
    """Read the executable path for this owned PID using libproc."""
    from darwin_processes import library
    lib = library()
    lib.proc_pidpath.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
    lib.proc_pidpath.restype = ctypes.c_int
    # PROC_PIDPATHINFO_MAXSIZE from Darwin sys/proc_info.h.
    buffer = ctypes.create_string_buffer(4096)
    ctypes.set_errno(0)
    length = lib.proc_pidpath(pid, buffer, len(buffer))
    if length <= 0 or length >= len(buffer):
        raise OSError(ctypes.get_errno() or errno.EIO,
                      f'cannot read executable path for owned PID {pid}')
    return os.fsdecode(buffer.value)


def wait_for_selected_image(process, selected, deadline):
    """Rendezvous after exec, before sample attaches to the process task."""
    observed = None
    while True:
        if process.poll() is not None:
            raise RuntimeError('selected provider exited before image rendezvous')
        if time.monotonic() >= deadline:
            raise TimeoutError('selected provider image deadline; observed='+repr(observed))
        observed = darwin_process_path(process.pid)
        if os.path.samefile(observed, selected):
            return observed
        time.sleep(min(.005, max(0, deadline-time.monotonic())))


def sampled_write(report, pid):
    """Require the owned PID and repeated syscall frames in the call graph."""
    if not re.search(r'^Process:.*\['+str(pid)+r'\]$', report, re.M):
        return False
    graph = report.partition('Call graph:')[2].partition('Total number in stack')[0]
    return any(int(count) >= 2 for count in re.findall(
        r'^\s+(\d+) (?:__)?write(?:v)?(?:_nocancel)?\s+\(in libsystem_kernel\.dylib\)',
        graph, re.M))


def observe_write(process, directory, deadline, selected):
    wchan = Path('/proc/'+str(process.pid)+'/wchan')
    if Path('/proc/self/wchan').exists():
        observed = ''
        while 'pipe_write' not in observed:
            if process.poll() is not None or time.monotonic() >= deadline:
                raise TimeoutError('selected provider did not reach blocked pipe_write: '+observed)
            observed = wchan.read_text().strip()
            time.sleep(.005)
        return dict(observer='Linux /proc/PID/wchan', state=observed)
    sampler = Path('/usr/bin/sample')
    if not sampler.exists():
        raise NotImplementedError('No Linux wchan or Darwin sample observer supplied')
    # Attaching to cshell before its exec can leave sample observing the old
    # task: it may return zero with no report or a cshell startup graph. Image
    # identity is only the attachment rendezvous; the write graph below remains
    # the required proof that the selected provider is blocked on the full pipe.
    selected_image = wait_for_selected_image(process, selected, deadline)
    output = directory/'blocked-write.sample'
    remaining = deadline-time.monotonic()
    if remaining <= 0:
        raise TimeoutError('blocked write observation deadline after image rendezvous')
    attempt = subprocess.run([str(sampler), str(process.pid), '1', '-file', str(output)],
        capture_output=True, timeout=min(4,remaining))
    diagnostics = dict(status=attempt.returncode,
                       stdout=attempt.stdout[:8192].decode(errors='replace'),
                       stderr=attempt.stderr[:8192].decode(errors='replace'))
    if attempt.returncode:
        raise RuntimeError('Darwin sample failed: '+repr(diagnostics))
    if not output.is_file():
        raise RuntimeError('Darwin sample produced no report: '+repr(diagnostics))
    with output.open('rb') as stream:
        data = stream.read(262145)
    if len(data) > 262144:
        raise RuntimeError('Darwin sample exceeds 262144-byte capture ceiling')
    report = data.decode('utf-8',errors='replace')
    if (process.poll() is not None
            or not os.path.samefile(darwin_process_path(process.pid), selected)
            or not sampled_write(report,process.pid)):
        raise RuntimeError('Darwin sample did not observe the owned process blocked in write')
    return dict(observer=str(sampler), observer_sha256=hashlib.sha256(sampler.read_bytes()).hexdigest(),
                selected_image=selected_image, sampler=diagnostics,
                state='sampled write in libsystem_kernel; private pipe held full with no drains',
                sample=report, sample_sha256=hashlib.sha256(data).hexdigest())
