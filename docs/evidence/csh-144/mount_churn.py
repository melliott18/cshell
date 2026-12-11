"""Controlled negative experiment. Run only in the disposable VM via unshare -m.

Mount changes are confined to a private mount namespace, but affect the VM's
kernel-wide mount sequence lock. Never run on a shared host or during qualification.
"""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

if os.geteuid() != 0 or os.readlink('/proc/self/ns/mnt') == os.readlink('/proc/1/ns/mnt'):
    raise SystemExit('requires root in a new mount namespace inside the disposable VM')
libc = ctypes.CDLL(None, use_errno=True)
libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
                       ctypes.c_ulong, ctypes.c_char_p]
libc.umount.argtypes = [ctypes.c_char_p]


def require(result):
    if result:
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number))


# Block propagation before changing this namespace's mounts.
require(libc.mount(None, b'/', None, (1 << 18) | (1 << 14), None))
with tempfile.TemporaryDirectory(prefix='csh144-mount-') as temporary:
    path = os.fsencode(temporary)
    child = subprocess.Popen(['setpriv', '--reuid=10001', '--regid=10001', '--clear-groups',
                              sys.executable, str(Path(__file__).with_name('compare_graphs.py')), '100000'])
    start = time.monotonic()
    count = 0
    mounted = False
    try:
        while child.poll() is None:
            if time.monotonic() - start > 60:
                raise TimeoutError('bounded diagnostic exceeded 60 seconds')
            require(libc.mount(b'tmpfs', path, b'tmpfs', 0, b'size=1m'))
            mounted = True
            require(libc.umount(path))
            mounted = False
            count += 1
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        if mounted:
            require(libc.umount(path))
    print(json.dumps(dict(mount_cycles=count, probe_status=child.returncode,
                          seconds=time.monotonic() - start, cleanup=True)), flush=True)
raise SystemExit(child.returncode)
