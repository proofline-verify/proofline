"""Run code compiled from untrusted sources (pull requests, corpora) with containment.

Every native execution of analysed code goes through run():
  - resource limits: CPU seconds, address space, file size, open files, process count (no fork bombs);
  - minimal environment (no tokens or CI secrets inherited from the parent), private temp working directory;
  - no network: inside a fresh network namespace when the kernel allows it (`unshare -rn`), checked once;
  - wall-clock timeout.
This is defence in depth, not a security boundary on its own: the PR workflow must also run with a read-only token
and no secrets (GitHub does this for pull requests from forks; never use pull_request_target with this Action).
"""
from __future__ import annotations

import functools
import os
import resource
import shutil
import subprocess
import tempfile

LIMITS = {
    resource.RLIMIT_CPU: 20,
    resource.RLIMIT_AS: 1 << 30,
    resource.RLIMIT_FSIZE: 16 << 20,
    resource.RLIMIT_NOFILE: 64,
}


def _limit():
    for k, v in LIMITS.items():
        resource.setrlimit(k, (v, v))
    try:  # per-user process cap: harmless when already lower; skip as root (would count every root process)
        if os.getuid() != 0:
            resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))
    except (ValueError, OSError):
        pass
    os.setsid()


@functools.lru_cache(maxsize=1)
def _netns_prefix():
    u = shutil.which("unshare")
    if not u:
        return ()
    try:
        if subprocess.run([u, "-rn", "true"], capture_output=True, timeout=5).returncode == 0:
            return (u, "-rn")
    except (OSError, subprocess.SubprocessError):
        pass
    return ()


def isolated_network() -> bool:
    return bool(_netns_prefix())


def run(cmd, timeout=10, env=None, cwd=None, **kw):
    """subprocess.run for untrusted binaries; same return value. Raises subprocess.TimeoutExpired on timeout."""
    base_env = {"PATH": "/usr/bin:/bin", "LANG": "C"}
    base_env.update(env or {})
    with tempfile.TemporaryDirectory(prefix="pl_run_") as td:
        return subprocess.run([*_netns_prefix(), *cmd], env=base_env, cwd=cwd or td, timeout=timeout,
                              preexec_fn=_limit, **kw)
