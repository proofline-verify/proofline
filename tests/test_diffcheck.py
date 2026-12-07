"""Pull-request check: changed functions between two git revisions are proved equivalent or shown to differ."""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc.diffcheck import run, to_md  # noqa: E402

OLD = """#include <stdint.h>
#define LIMIT 750
static int clamp(int v) { return v > 100 ? 100 : (v < -100 ? -100 : v); }
int gear_warning(int gear_down, int alt_ft, int ias_kt, int throttle_idle)
{
    if (!gear_down && alt_ft < LIMIT && ias_kt < 170 && throttle_idle) return 1;
    return 0;
}
int16_t avg(int16_t a, int16_t b) { return (int16_t)((a + b) / 2); }
int unchanged(int x) { return x + 1; }
"""
NEW = """#include <stdint.h>
#define LIMIT 750
static int clamp(int v) { if (v > 100) return 100; if (v < -100) return -100; return v; }
int gear_warning(int gear_down, int alt_ft, int ias_kt, int throttle_idle)
{
    if (gear_down) return 0;
    if (alt_ft <= LIMIT && ias_kt < 170 && throttle_idle) return 1;
    return 0;
}
int16_t avg(int16_t a, int16_t b) { return (int16_t)((a + b) >> 1); }
int unchanged(int x) { return x + 1; }
int added(int x) { return x; }
"""


def _git(d, *a):
    subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)


def test_diffcheck_end_to_end():
    with tempfile.TemporaryDirectory() as d:
        _git(d, "init", "-q")
        os.makedirs(os.path.join(d, "src"))
        open(os.path.join(d, "src", "logic.c"), "w").write(OLD)
        _git(d, "add", ".")
        _git(d, "commit", "-qm", "base")
        open(os.path.join(d, "src", "logic.c"), "w").write(NEW)
        _git(d, "commit", "-qam", "ai refactor")
        rows = run(d, "HEAD~1", "HEAD")
    v = {r["function"]: r for r in rows}
    assert v["clamp"]["verdict"] == "equivalent"                       # static helper, restructured
    assert v["gear_warning"]["verdict"] == "different" and v["gear_warning"]["native_confirmed"]
    assert v["gear_warning"]["counterexample"]["alt_ft"] == 750        # boundary slip through a macro
    assert v["avg"]["verdict"] == "different" and v["avg"]["native_confirmed"]
    assert v["added"]["verdict"] == "skipped" and "unchanged" not in v
    md = to_md(rows, "a" * 40, "b" * 40)
    assert "2 behaviour change(s)" in md and "1 proved equivalent" in md
