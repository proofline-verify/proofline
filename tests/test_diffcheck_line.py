"""A function whose only change is a shifted __LINE__ (lines added above it) is not reported as changed."""
import subprocess

from mcdc import diffcheck


def _git(d, *a):
    subprocess.run(["git", "-C", str(d), *a], check=True, capture_output=True)


def test_line_shift_only_is_not_a_change(tmp_path):
    _git(tmp_path, "init", "-q")
    src = '#include <assert.h>\nint f(int x) { assert(x > 0); return x; }\n'
    (tmp_path / "a.c").write_text(src)
    _git(tmp_path, "add", "a.c")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "a")
    (tmp_path / "a.c").write_text("/* new comment */\n\n\n" + src + "int g(void) { return 1; }\n")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "b")
    rows = diffcheck.run(str(tmp_path), "HEAD~1", "HEAD")
    assert [r["function"] for r in rows] == ["g"], rows
