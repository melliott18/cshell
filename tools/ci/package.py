#!/usr/bin/env python3
"""Package the tested Linux executable with its exact source and binary identity."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import tarfile


def package(commit, output):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("commit must be a full lowercase Git SHA")
    if platform.system() != "Linux":
        raise ValueError("this development package supports Linux only")
    head = subprocess.check_output(
        ["git", "-c", f"safe.directory={Path.cwd()}", "rev-parse", "HEAD"],
        text=True).strip()
    if head != commit:
        raise ValueError("requested commit does not match the checkout")
    binary = Path("cshell")
    if not binary.is_file() or not binary.stat().st_mode & 0o111:
        raise ValueError("build the executable before packaging")
    output.mkdir(parents=True, exist_ok=False)
    identity = {
        "commit": commit,
        "system": platform.system(),
        "architecture": platform.machine(),
        "sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "scope": "Development build; requires compatible Linux/glibc and host utilities.",
    }
    manifest = output / "manifest.json"
    manifest.write_text(json.dumps(identity, indent=2) + "\n")
    archive = output / f"cshell-linux-{platform.machine()}-{commit[:12]}.tar.gz"
    with tarfile.open(archive, "w:gz") as bundle:
        bundle.add(binary, arcname="cshell", recursive=False)
        bundle.add(manifest, arcname="manifest.json", recursive=False)
    print(f"Packaged {archive}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package(args.commit, args.output)
