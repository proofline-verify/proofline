"""Signature adaptation, output-writing functions, and replay of counterexamples in files that include <stdio.h>."""
import shutil

import pytest

from mcdc import cbmc_equiv as C

pytestmark = pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")

OLD = r"""#include <stdio.h>
unsigned int cb(unsigned int x){unsigned int c=0;while(x){x&=x-1;c++;}return c;}
int fm(const char *restrict a, const char *restrict b){return a&&b&&*a==*b;}
long lw(int x){return x;}
int main(){printf("%u\n",cb(7));return 0;}
"""
SAME = r"""#include <stdio.h>
int cb(unsigned int x){int c=0;while(x){x&=x-1;c++;}return c;}
int fm(const char * a, const char * b){return a&&b&&*a==*b;}
int lw(int x){return x;}
int main(int argc, char **argv){printf("%u\n",cb(7));return 0;}
"""
BUG = SAME.replace("*a==*b", "*a!=*b")


def _pair(tmp_path, new):
    a, b = tmp_path / "a.c", tmp_path / "b.c"
    a.write_text(OLD)
    b.write_text(new)
    return str(a), str(b)


def test_signedness_only_return_is_compared_with_assumption(tmp_path):
    r = C.check(*_pair(tmp_path, SAME), "cb", timeout=120)
    assert r.verdict == "proven"
    assert any("signedness" in a for a in r.assumptions)


def test_restrict_is_ignored(tmp_path):
    assert C.check(*_pair(tmp_path, SAME), "fm", timeout=120).verdict == "bounded"


def test_counterexample_replays_with_stdio_included(tmp_path):
    r = C.check(*_pair(tmp_path, BUG), "fm", timeout=120)
    assert r.verdict == "different", r.note


def test_width_change_is_unsupported(tmp_path):
    r = C.check(*_pair(tmp_path, SAME), "lw", timeout=120)
    assert r.verdict == "unsupported" and "return" in r.note


def test_output_writing_function_is_never_proven(tmp_path):
    r = C.check(*_pair(tmp_path, SAME.replace("cb(7)", "argc")), "main", timeout=120)
    assert r.verdict == "inconclusive" and "printf" in r.note
