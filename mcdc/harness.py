"""Independent oracle: compile generated vectors with clang -fcoverage-mcdc and
measure MC/DC with llvm-cov. Our solver's claims are never trusted on their own."""
from __future__ import annotations

import json
import os
import random
import re
import subprocess
import tempfile

CLANG = os.environ.get("CLANG", "clang")
PROFDATA = os.environ.get("LLVM_PROFDATA", "llvm-profdata")
COV = os.environ.get("LLVM_COV", "llvm-cov")


def _harness_src(src_path: str, calls: list[tuple], prelude: str = "") -> str:
    # declare printf instead of #include <stdio.h>: the source may be a flattened TU that already
    # contains stdio's struct definitions (re-including would redefine them).
    lines = [f'#include "{os.path.abspath(src_path)}"', "int printf(const char *, ...);", prelude, "int main(void){"]
    for c in calls:
        fn, ret, args = c[:3]
        setup = (list(c[3]) if len(c) > 3 else []) + [st for x in args if isinstance(x, dict) for st in x["setup"]]
        a = ", ".join(x["expr"] if isinstance(x, dict) else (str(x) if x >= 0 else f"({x})") for x in args)
        if ret == "void":
            body = f'{fn}({a}); printf("{fn}\\tvoid\\n");'
        else:
            body = f'printf("{fn}\\t%lld\\n", (long long){fn}({a}));'
        lines.append("  { " + " ".join(setup) + (" " if setup else "") + body + " }")
    lines += ["  return 0;", "}"]
    return "\n".join(lines)


def measure(src_path: str, calls: list[tuple], link_unresolved: bool = False,
            run_timeout: float | None = None, prelude: str = "") -> dict:
    """Run calls; return llvm-cov MC/DC + branch summary for src_path and observed outputs."""
    with tempfile.TemporaryDirectory() as td:
        h = os.path.join(td, "harness.c")
        with open(h, "w") as f:
            f.write(_harness_src(src_path, calls, prelude))
        exe = os.path.join(td, "h")
        subprocess.run([CLANG, "-O0", "-w", "-fprofile-instr-generate", "-fcoverage-mapping", "-fcoverage-mcdc", h, "-o", exe]
                       + (["-no-pie", "-Wl,--unresolved-symbols=ignore-all"] if link_unresolved else []),
                       check=True, capture_output=True, text=True)
        raw = os.path.join(td, "p.profraw")
        run = subprocess.run([exe], env={**os.environ, "LLVM_PROFILE_FILE": raw}, capture_output=True, text=True, check=True,
                             timeout=run_timeout)
        prof = os.path.join(td, "p.profdata")
        subprocess.run([PROFDATA, "merge", raw, "-o", prof], check=True, capture_output=True)
        show = subprocess.run([COV, "show", exe, f"-instr-profile={prof}", "--show-mcdc", "--sources", os.path.abspath(src_path)],
                              capture_output=True, text=True, check=True).stdout
        gaps = parse_mcdc_gaps(show)
        exp = subprocess.run([COV, "export", exe, f"-instr-profile={prof}", "-summary-only"], capture_output=True, text=True, check=True)
        data = json.loads(exp.stdout)
        summ = None
        for fobj in data["data"][0]["files"]:
            if os.path.abspath(fobj["filename"]) == os.path.abspath(src_path):
                summ = fobj["summary"]
        outputs = [ln.split("\t") for ln in run.stdout.strip().splitlines()]
        return {"summary": summ, "outputs": outputs, "gaps": gaps}


def parse_mcdc_gaps(show: str) -> list[dict]:
    """Uncovered MC/DC conditions from `llvm-cov show --show-mcdc` text: [{line, col, cond}] (cond is 0-based)."""
    gaps = []
    for blk in show.split("MC/DC Decision Region")[1:]:
        m = re.match(r"\s*\((\d+):(\d+)\)", blk)
        if not m:
            continue
        for c in re.findall(r"C(\d+)-Pair: not covered", blk):
            gaps.append({"line": int(m.group(1)), "col": int(m.group(2)), "cond": int(c) - 1})
    return gaps


def pct(summary: dict, key: str):
    s = summary.get(key) if summary else None
    if not s or not s.get("count"):
        return None
    return round(100.0 * s["covered"] / s["count"], 1)


def random_vectors(params: list[tuple[str, str]], n: int, seed: int = 0) -> list[list[int]]:
    from .symexec import TYPE_INFO
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        row = []
        for _, ct in params:
            bits, signed = TYPE_INFO.get(ct, (32, True))
            if bits == 1:
                row.append(rnd.randint(0, 1))
                continue
            lo, hi = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if signed else (0, (1 << bits) - 1)
            # mixture: half full-range, half "engineer-plausible" small values
            row.append(rnd.randint(lo, hi) if rnd.random() < 0.5 else max(lo, min(hi, rnd.randint(-200, 200))))
        out.append(row)
    return out
