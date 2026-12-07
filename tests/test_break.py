"""Regression: statements after `break` inside a block must not run (found by the H8 external benchmark)."""
import os
import tempfile

from mcdc.equiv import check

SRC = """
int a(int n){ int d = 1; while ((n = n/10) != 0) d++; return d; }
int b(int n){ int digits = 1; while (1) { n /= 10; if (n == 0) break; digits++; } return digits; }
int c(int n){ int k = 0; while (1) { if (n > 3) break; k = 7; break; } return k; }
int d(int n){ return n > 3 ? 0 : 7; }
"""


def test_break_skips_rest_of_block():
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, "b.c")
        open(f, "w").write(SRC)
        assert check(f, "a", f, "b").verdict.startswith("equivalent")
        assert check(f, "c", f, "d").verdict.startswith("equivalent")
