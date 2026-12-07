"""C vs AI-translated Rust (H10): typical translation pitfalls. Needs alive-tv (ALIVE_TV) and a rustc toolchain on LLVM 18."""
import os
import shutil
import subprocess

import pytest

from mcdc import xlang

HERE = os.path.join(os.path.dirname(__file__), "..", "examples", "xlang")


def _ready():
    alive = os.environ.get("ALIVE_TV", "alive-tv")
    if not (shutil.which(alive) or os.path.exists(alive)):
        return False
    return subprocess.run(["rustc", f"+{xlang.RUST_TOOLCHAIN}", "--version"], capture_output=True).returncode == 0


pytestmark = pytest.mark.skipif(not _ready(), reason="alive-tv or rust toolchain missing")


def test_translation_pitfalls():
    c, rs = os.path.join(HERE, "ops.c"), os.path.join(HERE, "ops_ai.rs")
    v = {f: xlang.check(c, rs, f) for f in ("my_abs", "wrap_idx", "shr", "popcnt", "avg")}
    assert v["my_abs"].verdict == "proven"            # INT_MIN: UB in C, so excluded; wrapping_abs refines it
    assert v["avg"].verdict == "proven"
    assert v["popcnt"].verdict == "bounded"           # C loop vs count_ones: loop unrolled, so bounded only
    assert v["wrap_idx"].verdict == "different" and v["wrap_idx"].c_value != v["wrap_idx"].rust_value  # % vs rem_euclid
    assert v["shr"].verdict == "different"            # logical (C, via unsigned) vs arithmetic (Rust i32) shift


def test_tractor_public_functions():
    """Public DARPA TRACTOR test-corpus functions (MIT licence, headers kept) vs one-shot agent-written Rust translations."""
    c = lambda n: os.path.join(HERE, n)  # noqa: E731
    assert xlang.check(c("tractor_rev16.c"), c("tractor_rev16.rs"), "rev16").verdict == "proven"
    ok = xlang.check(c("tractor_div_euclid.c"), c("tractor_div_euclid.rs"), "div_euclid")
    # 32-bit division defeats the solver within the time limit: no proof, only stated native evidence
    assert ok.verdict in ("proven", "inconclusive")
    if ok.verdict == "inconclusive":
        assert "evidence, not proof" in ok.note
    bad = xlang.check(c("tractor_div_euclid.c"), c("tractor_div_euclid_trunc.rs"), "div_euclid")
    assert bad.verdict == "different" and bad.c_value != bad.rust_value
