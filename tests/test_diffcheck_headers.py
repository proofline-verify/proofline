"""Pull-request check on code shaped like real libraries: system headers, a project header, `static inline`.
Reduced from sds (antirez/sds, BSD-2) commit efd073c, which changed `0xffffffff` to `1ll<<32` in sdsReqType."""
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc.cbmc_equiv import _unstatic_text  # noqa: E402
from mcdc.diffcheck import run  # noqa: E402

HDR = "#include <stddef.h>\n#define T_8 1\n#define T_16 2\n#define T_32 3\n#define T_64 4\n"
SRC = """#include <stdlib.h>
#include <string.h>
#include "lib.h"
static inline char req_type(size_t n) {
    if (n < %s) return T_8;
    if (n < %s) return T_16;
    if (n < %s) return T_32;
    return T_64;
}
"""
OLD = SRC % ("0xff", "0xffff", "0xffffffff")
NEW = SRC % ("1<<8", "1<<16", "1ll<<32")


def _git(d, *a):
    subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)


def test_unstatic_text_drops_inline():
    out = _unstatic_text("static inline char req_type(size_t n) { return 0; }", "req_type")
    assert "static" not in out and "inline" not in out and out.endswith("char req_type(size_t n) { return 0; }")


@pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")
def test_system_headers_and_static_inline():
    with tempfile.TemporaryDirectory() as d:
        _git(d, "init", "-q")
        open(os.path.join(d, "lib.h"), "w").write(HDR)
        open(os.path.join(d, "lib.c"), "w").write(OLD)
        _git(d, "add", ".")
        _git(d, "commit", "-qm", "base")
        open(os.path.join(d, "lib.c"), "w").write(NEW)
        _git(d, "commit", "-qam", "change")
        rows = run(d, "HEAD~1", "HEAD", cbmc_timeout=120)
    (r,) = rows
    assert r["function"] == "req_type" and r["verdict"] == "different", r
    n = int(r["counterexample"].split("=")[1])
    assert n in (255, 65535, 4294967295)  # the three boundaries the change moved
