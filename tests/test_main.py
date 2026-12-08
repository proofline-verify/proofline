"""The `proofline` command documented in the README: check (default base), doctor, usage."""
import os
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc import main as M  # noqa: E402

OLD = "int lim(int a) { return a < 750 ? 1 : 0; }\nint same(int x) { return x + 1; }\n"
NEW = "int lim(int a) { return a <= 750 ? 1 : 0; }\nint same(int x) { return 1 + x; }\n"


def _git(d, *a):
    subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)


def test_check_defaults_to_previous_commit(capsys):
    with tempfile.TemporaryDirectory() as d:
        _git(d, "init", "-q")
        open(os.path.join(d, "a.c"), "w").write(OLD)
        _git(d, "add", ".")
        _git(d, "commit", "-qm", "base")
        open(os.path.join(d, "a.c"), "w").write(NEW)
        _git(d, "commit", "-qam", "change")
        with pytest.raises(SystemExit) as e:
            M.main(["check", "--repo", d])
    assert e.value.code == 1  # a confirmed difference fails the check
    out = capsys.readouterr()
    assert "comparing HEAD~1" in out.err
    assert "`lim` | different | `a=750`" in out.out and "`same` | proven" in out.out


def test_doctor_and_usage(capsys):
    assert M.main(["doctor"]) in (0, 1)
    assert "clang" in capsys.readouterr().out
    assert M.main([]) == 0 and "proofline check" in capsys.readouterr().out
    assert M.main(["nonsense"]) == 2
