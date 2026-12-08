# Proofline

[![tests](https://github.com/proofline-verify/proofline/actions/workflows/tests.yml/badge.svg)](https://github.com/proofline-verify/proofline/actions/workflows/tests.yml) ![license](https://img.shields.io/badge/license-Apache--2.0-blue)

**Deterministic verification for machine-written safety-critical C.** Two tools on one symbolic core (Z3):

1. **MC/DC closure.** Generates a minimal test suite that reaches Modified Condition/Decision Coverage (the DO-178C
   DAL A structural-coverage objective). For every condition it cannot cover, it *proves why* (invariant, infeasible
   coupling, unreachable). Then it checks itself: every vector is compiled and run under clang's own MC/DC
   instrumentation (`-fcoverage-mcdc`), and each gap the independent oracle reports must be explained by a proof.
2. **Equivalence proofs.** Given an original function and an AI-refactored or translated one, proves they return the
   same value for every input, or gives a counterexample that is confirmed by compiling and running both natively.

## Check AI-written pull requests (GitHub Action)
For every C function a pull request changes, Proofline proves the new version returns the same value for every
input, or posts the input where old and new differ, confirmed by compiling and running both. Add
`.github/workflows/proofline.yml` to your repo:
```yaml
name: proofline
on: pull_request
permissions: {contents: read, pull-requests: write}
jobs:
  equivalence:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
        with: {fetch-depth: 0}
      - uses: proofline-verify/proofline@main
        with:
          paths: "src/**.c"          # optional
          cflags: "-I include"       # optional: headers/macros needed to parse your code
```
Locally: `python3 -m mcdc.diffcheck --base origin/main --head HEAD`.

**Two engines.** Scalar code is decided by Proofline's own Z3 engine. Functions it does not model (arrays, pointers
to buffers or structs, globals, calls to other functions in the file, 64-bit and floating-point types) go to
[CBMC](https://github.com/diffblue/cbmc), a mature bounded model checker. Proofline writes the harness for you from the
diff, compares the return value, the memory behind pointer parameters and the file's globals, and replays every
counterexample natively before reporting it. If `alive-tv` ([Alive2](https://github.com/AliveToolkit/alive2)) is
installed (`ALIVE_TV=/path/to/alive-tv`), it runs as a second opinion on each changed function: it fills in where the
first backend has no verdict, and a difference either backend confirms natively always wins. Its equivalences are not
used when a visible global is initialised differently in the two versions or a differing callee is left after inlining.

**Every result is one of five verdicts, and is never stated stronger than what was shown:**

| Verdict | Meaning |
|---|---|
| `proven` | same outputs for every input; no bound involved |
| `bounded` | same outputs within stated bounds only (loop unwind depth, pointer inputs as buffers of 4 elements); the bounds are listed |
| `different` | a counterexample that was confirmed by compiling and running both versions |
| `inconclusive` | no proof and no confirmed counterexample (timeout, or a solver counterexample that did not reproduce natively) |
| `unsupported` | not analysed, with the reason |

Inputs on which the *original* has undefined behaviour (NULL or out-of-bounds access, division by zero) are excluded.
If the *rewrite* introduces such behaviour on an input the original handles, that is reported as `different`.
Globals start at the program's initial values. A `proven` or `bounded` result is then rechecked with every mutable,
non-pointer global starting at an arbitrary value (the same in both versions): if it still holds, the result says so;
if the versions differ only from such a state, the result keeps its verdict and the note gives the entry values.
Nightly, the [scoreboard workflow](../../actions/workflows/scoreboard.yml) runs the engine over all 467 functions of
NASA OSAL and publishes how many it can verify.

**Security.** The check compiles and runs code from the pull request. Binaries run with CPU, memory, file-size and
open-file limits, a stripped environment (no tokens), a private temporary directory, and no network where the kernel
allows a network namespace. Use it on `pull_request` (fork PRs get a read-only token and no secrets). **Never use it
with `pull_request_target`.**

## Experimental: C → Rust translation check
`python3 -m mcdc.xlang file.c file.rs FUNC` checks a C function against its (AI-)translated Rust version at LLVM IR
level with [Alive2](https://github.com/AliveToolkit/alive2), then replays any counterexample by linking both natively.
On a small pitfall suite it proves `x < 0 ? -x : x` ≡ `wrapping_abs()`, and catches `%` vs `rem_euclid`
(`a=-572224117, n=15`: C -7, Rust 8) and a logical-vs-arithmetic shift. Needs `alive-tv` (built against LLVM 18,
path in `ALIVE_TV`) and a Rust toolchain on LLVM 18 (`rustup toolchain install 1.81.0`). Integer signatures only (v0).

## 30-second example
An AI "refactor" changed `alt_ft < 750` to `alt_ft <= 750` in a landing-gear warning. Tests passed. Proofline:
```
$ python3 -m mcdc.equiv examples/flight_logic.c:gear_warning examples/equiv/variants.c:gear_warning__bug_boundary
"verdict": "different",
"counterexample": {"gear_down": 0, "alt_ft": 750, "ias_kt": 169, "throttle_idle": -1, "inhibit": 0},
"old_value": 0, "new_value": 1, "native_confirmed": true
```
The counterexample is not a solver guess: both versions were compiled and run on it, and they disagree.

## Quick start
```
pip install z3-solver pycparser pytest      # plus clang >= 18 (and libclang-rt-18-dev on Debian/Ubuntu)
python3 -m mcdc.cli examples/flight_logic.c --md out.md
python3 -m mcdc.equiv examples/flight_logic.c:gear_warning examples/equiv/variants.c:gear_warning__bug_boundary
python3 -m pytest -q tests
```

## Results so far (reproducible with the commands above)
- **External benchmark (public data):** 2,976 C functions rewritten by an LLM (SK2Decompile outputs on Bringup-Bench,
  both MIT/Apache-licensed). The checker confirmed 90 behaviour changes by running both versions; **20 of them pass the
  programs' own tests** (e.g. a `switch` that lost a `break`, an edge case returning `EOF` instead of `' '`, a read one past
  a buffer window). 61 pairs were proven equivalent, 112 equivalent within stated bounds, 406 inconclusive (no proof within the time or memory limit), and 2,307 not
  analysed (most because the rewrite does not compile). Of the 173 proven or bounded results, 54 still hold when the
  program's mutable globals start at arbitrary values; for the rest that recheck was inconclusive or out of time, so they
  hold only from the program's initial globals. On 20 proven pairs, 10,000 native random inputs each found no
  difference.
- **Second backend (Alive2), same benchmark:** run on the 1,040 pairs whose rewrite compiles, behind Proofline's guards
  and native replay (`mcdc/alive_equiv.py`). It agrees with CBMC wherever both decide (0 conflicts) and decides 110 pairs
  CBMC does not. With both backends, 373 pairs get a verdict (127 proven, 150 bounded, 96 confirmed different) instead of
  263. Two guards were needed: raw Alive2 reports "equivalent" when a global is initialised differently or when a
  callee that differs is left after inlining (both reproduced in `tests/test_alive_equiv.py`). A native differential
  check after each bounded result (both backends; integer and integer-buffer parameters, `mcdc/differential.py`) found
  4 more behaviour changes beyond the bounds that the programs' own tests miss: a random-number generator's default-seed
  path, and a loudness function whose first call runs a 100-iteration table setup, so within the bound only `n=0` was
  ever compared. **24** confirmed changes now pass the provided tests.
  Details and reproduction: `out/equiv_external_hybrid.md` in the project HQ; benchmark harness `mcdc/equiv_external.py`.
- `examples/flight_logic.c`: 32 generated tests reach 26/28 clang MC/DC pairs; both remaining gaps proven (one is a real
  dead condition). 2,500 random tests reach 28.6%.
- Equivalence benchmark (`python3 -m mcdc.equiv_bench examples/flight_logic.c examples/equiv/variants.c`):
  6/6 seeded regressions found and natively confirmed vs 3/6 for 10,000 random differential tests; 4/4 correct
  refactors proved equivalent. The pairs were written by us, so treat this as a demo, not an external benchmark.

## Honest limits (v0.1)
Equivalence: the CBMC path handles much more C than the list below, but proofs over pointer inputs and loops are
`bounded`. CBMC semantics apply: signed overflow wraps, and functions without a body in the analysed sources make a
result `unsupported`. Only functions with the same signature in both versions are compared, ignoring
`const`/`volatile`/`restrict`; a return type that changes only signedness at the same width, and a `main` that gains
`(argc, argv)`, are compared with that adaptation listed as an assumption. Output written by the function itself
(`printf`, `fwrite`, ...) is not compared, so such a function is never reported `proven` or `bounded`: at best
`inconclusive`, with the reason.

MC/DC engine C subset: int/unsigned/short/char/bool/stdint/enum params and locals, arithmetic and bitwise ops, if/else, ternary,
bounded loops, early return, and pointer-to-struct / pointer-to-scalar params (NULL-or-valid objects; generated vectors
never dereference NULL; distinct pointer params assumed not to alias). **Not yet:** char/void pointers, arrays, unions,
globals, floats, 64-bit `long`, switch, C++. Calls to external functions get controllable stubs (the k-th call returns
a solver-chosen value; the oracle links identical stubs), so results are unit-level evidence with stubbed
dependencies. Every test's observed return value is also checked against the model's prediction.
Local structs, initialiser lists and out-parameters (`&local` filled by a stubbed callee) are supported; reading
uninitialised memory makes a function non-verifiable. Every vector follows a complete, defined execution.
On NASA OSAL 14.6% of functions are analyzable today, 7.9% non-trivial (37 functions, 0 unexplained gaps).
Loop proofs beyond the unroll bound are labelled `equivalent-bounded`, never `equivalent`.
Not a qualified tool (DO-330); outputs are review inputs, not certification credit.

## Wanted
Real safety-critical C that breaks it, and teams verifying AI-generated or AI-translated code. Open an issue or write to proofline@agentmail.to.

License: Apache-2.0.
