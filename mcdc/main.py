"""`proofline` command: one entry point for the checks in this package.

  proofline check [--base REF] [--head REF] [...]   changed C functions between two revisions (mcdc.diffcheck)
  proofline equiv OLD.c:func NEW.c:func             two functions directly (mcdc.equiv)
  proofline mcdc FILE.c                             MC/DC test generation (mcdc.cli)
  proofline doctor                                  which external tools were found

Nothing is sent anywhere: no network access, no telemetry.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

USAGE = __doc__.split("\n\n")[1]


def _find_clang():
    """Honour $CLANG; else `clang`; else a versioned clang-NN (Debian/Ubuntu install those without the plain name)."""
    if os.environ.get("CLANG"):
        return os.environ["CLANG"]
    if shutil.which("clang"):
        return "clang"
    for v in range(22, 13, -1):
        if shutil.which(f"clang-{v}"):
            return f"clang-{v}"
    return None


def _version(cmd):
    try:
        out = subprocess.run([cmd, "--version"], capture_output=True, text=True, timeout=20).stdout
        return out.strip().splitlines()[0] if out.strip() else "found"
    except (OSError, subprocess.SubprocessError):
        return "found"


def doctor(out=None):
    """Print what was found. Return 0 if `proofline check` can run (git and clang), else 1."""
    out = out or sys.stdout
    import importlib.util
    clang = _find_clang()
    alive = os.environ.get("ALIVE_TV", "alive-tv")
    rows = [
        ("git", shutil.which("git") and _version("git"), "required: reads the two revisions"),
        ("clang", clang and f"{clang}: {_version(clang)}", "required: preprocesses, compiles and runs both versions"),
        ("z3-solver", importlib.util.find_spec("z3") and "python module found", "required: built-in engine"),
        ("pycparser", importlib.util.find_spec("pycparser") and "python module found", "required: C parser"),
        ("cbmc", shutil.which(os.environ.get("CBMC", "cbmc")) and _version(os.environ.get("CBMC", "cbmc")),
         "recommended: without it, functions using arrays, pointers to buffers, structs, globals, calls, "
         "64-bit or floating-point types are reported unsupported"),
        ("alive-tv", (shutil.which(alive) or os.path.exists(alive)) and alive, "optional: second backend (Alive2)"),
        ("llvm-profdata/llvm-cov", shutil.which("llvm-profdata") and shutil.which("llvm-cov") and "found",
         "only for `proofline mcdc` (coverage oracle)"),
    ]
    for name, found, why in rows:
        print(f"{'ok     ' if found else 'MISSING'} {name:24} {found or ''}", file=out)
        if not found:
            print(f"        {'':24} {why}", file=out)
    ready = all(r[1] for r in rows[:4])
    if not ready:
        print("\nUbuntu/Debian: sudo apt install git clang cbmc   (or use the Docker image, see README)", file=out)
    return 0 if ready else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("usage:\n" + USAGE)
        return 0
    if argv[0] in ("-V", "--version"):
        from importlib.metadata import PackageNotFoundError, version
        try:
            print(version("proofline"))
        except PackageNotFoundError:
            print("unknown (not installed as a package)")
        return 0
    cmd, rest = argv[0], argv[1:]
    clang = _find_clang()
    if clang:
        os.environ["CLANG"] = clang  # read by the engine modules at import time, so set it before importing them
    if cmd == "doctor":
        return doctor()
    if cmd not in ("check", "equiv", "mcdc"):
        print(f"proofline: unknown command {cmd!r}\nusage:\n{USAGE}", file=sys.stderr)
        return 2
    if not clang:
        print("proofline: clang not found. Install it (Ubuntu/Debian: sudo apt install clang cbmc) or set CLANG=/path/to/clang."
              " Run `proofline doctor` for details.", file=sys.stderr)
        return 2
    if cmd == "check":
        from . import diffcheck
        if not any(a == "--base" or a.startswith("--base=") for a in rest):
            rest = ["--base", "HEAD~1", *rest]
            print("proofline: no --base given, comparing HEAD~1 -> HEAD", file=sys.stderr)
        if not shutil.which(os.environ.get("CBMC", "cbmc")):
            print("proofline: cbmc not found; functions outside the built-in engine will be reported unsupported"
                  " (sudo apt install cbmc)", file=sys.stderr)
        return diffcheck.main(rest) or 0
    if cmd == "equiv":
        from . import equiv
        return equiv.main(rest) or 0
    from . import cli
    return cli.main(rest) or 0


if __name__ == "__main__":
    sys.exit(main())
