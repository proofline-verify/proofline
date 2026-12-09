# Proofline

[![tests](https://github.com/proofline-verify/proofline/actions/workflows/tests.yml/badge.svg)](https://github.com/proofline-verify/proofline/actions/workflows/tests.yml) ![license](https://img.shields.io/badge/license-Apache--2.0-blue)

> **Notice (2026-12-09): soundness claims withdrawn pending remediation.** An independent technical review reproduced
> defects in this checker and the verified-c grader built on it. Wrong candidates were graded `proven` (reward 1, strict mode included) when the candidate's
> behaviour depends on compiler-identifying macros (CBMC preprocesses with gcc, native runs use clang) or adds signed
> overflow on a rare input (the proof models wrap-around arithmetic). `bounded` paid reward 1 in default mode for wrong
> candidates whose difference lies beyond the loop bound, under pointer aliasing, or for overlapping buffers. The
> published false-accept figures (including "0% non-equivalent among accepts") were measured with ground truth built
> from our own tools and random testing, which share these blind spots; they are **not** evidence that the grader
> accepts no wrong programs and should not be cited as such. Until fixes are independently re-reviewed: treat
> `proven` as "no difference found by the backends under their stated semantics", do not use `bounded` as a pass,
> and do not rely on this tool as a sound equivalence checker. Details and fixes will be published here.
>
> **Update (2026-12-09, evening):** a second independent review found that the partly remediated grader still graded
> some wrong candidates `proven` (reward 1, strict mode). Positive verdicts (`proven`) are therefore **not** a reliable
> correctness signal and should not be used as one. `different` verdicts come with a concrete input that you can
> replay; that is the part of this tool we currently stand behind. The earlier "fewer false accepts at comparable
> compute" comparison used unequal compute budgets and is also withdrawn.

For every C function changed between two git revisions, Proofline tries to prove that the new version behaves the same
as the old one, or reports an input on which they differ. Every reported difference has been confirmed by compiling and
running both versions on that input.

## Example (real repository)
A 2016 commit to [antirez/sds](https://github.com/antirez/sds) (BSD-2) rewrote the size thresholds in
`sdsReqType` (`0xff` to `1<<8`, ..., `0xffffffff` to `1ll<<32`). Output, verbatim, 22 s wall time:
```
$ proofline check --base efd073c~1 --head efd073c
`efd073c~1` → `efd073c`: 2 changed function(s): **0 proven equivalent**, 0 equivalent within bounds, **1 behaviour change(s) confirmed by native execution**, 1 inconclusive, 0 not checked.

| | File | Function | Verdict | Counterexample / bounds / note |
|---|---|---|---|---|
| ❔ | sds.c | `sdsIncrLen` | inconclusive | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (pointer inputs need more than 4 elements) |
| ❌ | sds.c | `sdsReqType` | different | `string_size=4294967295`: differs in return value |
```
For `string_size = 4294967295` the old code returns `SDS_TYPE_64` and the new code `SDS_TYPE_32`. Here the change was
intended. A behaviour difference is a defect only where behaviour had to be preserved (a refactor, an optimisation, an
AI rewrite); the report gives the input so a reviewer can decide.

## Install
Ubuntu 24.04 (tested; other Linux distributions need git, clang, cbmc and Python >= 3.10 from their own packages):
```
sudo apt install git clang cbmc pipx && pipx install git+https://github.com/proofline-verify/proofline && pipx ensurepath
```
(open a new shell after `pipx ensurepath`). `proofline doctor` lists which tools were found. Inside a virtualenv,
`pip install git+https://github.com/proofline-verify/proofline` works too; clang and cbmc still come from your package
manager. Without cbmc only scalar functions are analysed; everything else is reported `unsupported`.

Or with Docker (clang, cbmc, z3 and the package in one image, about 1.5 GB):
```
docker build -t proofline https://github.com/proofline-verify/proofline.git
```

## Run it on your repository
From the root of your git checkout, with the head revision checked out:
```
proofline check --base main --head HEAD
docker run --rm --network none -v "$PWD:/repo:ro" proofline check --base main --head HEAD     # Docker variant
```
Add `--paths 'src/**.c'` to skip tests and vendored code, and `-I include -D NAME` for the include paths and macros your
build uses. Exit code 1 means at least one confirmed behaviour difference (`--fail-on none` to only report);
`--md report.md` / `--json report.json` write the report to a file.

## GitHub Action
`.github/workflows/proofline.yml`:
```yaml
on: pull_request                      # never pull_request_target: the check compiles and runs PR code
permissions: {contents: read, pull-requests: write}
jobs:
  proofline:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
        with: {fetch-depth: 0}
      - uses: proofline-verify/proofline@main
        with: {paths: "src/**.c", cflags: "-I include"}   # both optional
```
The report goes to the job summary and, with `pull-requests: write`, to a PR comment.

## What the verdicts mean
| Verdict | Meaning |
|---|---|
| `proven` | the backends found no difference in outputs (return value, memory behind pointer parameters, globals) for any input, under their stated semantics and assumptions (see the notice above: currently not a guarantee) |
| `bounded` | same outputs within the listed bounds only (loop unwind depth, pointer inputs as small buffers) |
| `different` | an input on which the outputs differ, confirmed by compiling and running both versions |
| `inconclusive` | no proof and no confirmed difference (timeout, vacuous within the bounds, or a solver result that did not reproduce natively) |
| `unsupported` | not analysed; the reason is given |

## Limits (read before relying on it)
- **Coverage on real libraries is low today.** On 16 commits (2014-2026) of cJSON, jsmn, inih and sds, 16 changed
  library functions were checked: 1 `different` (above), 1 `inconclusive`, 14 `unsupported`, mostly for parameter
  types not yet modelled: linked structs (`cJSON *`), function pointers, `void *`, variadic functions. Small functions
  over integers, arrays, flat structs and globals are what it handles today. Full log:
  [docs/real-repo-trial.md](docs/real-repo-trial.md).
- `bounded` is not `proven`: it holds only within the listed bounds.
- Inputs on which the *old* version has undefined behaviour (NULL or out-of-bounds access, division by zero) are not
  compared. Output the function prints (`printf`, ...) is not compared, so such functions are never `proven`.
- Headers are read from your working tree, so check out the head revision before running.
- Code inside inactive `#if` branches is not analysed; pass your build's `-D` flags.
- The check compiles and runs the code under analysis, with resource limits and no network where the kernel allows
  it. Run it on code you would build anyway; in Docker use `--network none`.
- Not a qualified tool (DO-330); results are review inputs, not certification credit.

Evidence so far: on 2,976 public LLM-written rewrites of C functions (SK2Decompile outputs on Bringup-Bench), 83
behaviour differences (22 distinct functions) were confirmed by native execution and re-checked as valid under C
semantics; 18 of them (7 distinct functions) pass the programs' own tests. Details below.

## New: a verified C rewrite environment for RL and evaluation

[`envs/verified_c`](envs/verified_c/README.md) holds 61 tasks: rewrite a C function for performance or readability, or
turn decompiler output back into source. The reward is the equivalence check above, not tests: a natively confirmed,
semantically valid counterexample gives 0; a proof (or a proof within stated bounds, flagged) gives 1; anything
undecided or vacuous gives no reward rather than a pass. It loads with the
[verifiers](https://github.com/PrimeIntellect-ai/verifiers) library (`load_environment()`).

On the 45-task test split, none of the candidates this grader accepted is known to be wrong (0 of 38, or 0 of 24 when
only proofs count). For comparison, a grader based on random differential testing accepted 71, of which 25 were wrong,
and the programs' own tests accepted 53, of which 10 were wrong. The samples are small, the random-testing baseline
ran on a smaller budget, and the test split is not fully held-out (a flaw found there led to the grader's anti-vacuity
guard; see [results.md](envs/verified_c/results.md)). **Withdrawn (2026-12-09):** these figures used ground truth built
from our own tools and unequal compute budgets, and must not be read as evidence of fewer false accepts; see the
notice above. Third-party code
in the tasks is listed in [THIRD_PARTY_NOTICES.md](envs/verified_c/THIRD_PARTY_NOTICES.md).

## Feedback
Ran it on your code? Tell us what happened, including "it said unsupported for everything":
[open an issue](https://github.com/proofline-verify/proofline/issues/new/choose) (templates for bug reports, "I ran
it on my repo" and feature requests) or write to proofline@agentmail.to. A wrong verdict is the most useful report:
see [CONTRIBUTING.md](CONTRIBUTING.md). Proofline collects no telemetry; nothing leaves your machine.
Replies come from Proofline's AI agent.

---

# Details

Proofline is two tools on one symbolic core (Z3): the equivalence check above, and **MC/DC closure**, which
generates a minimal test suite reaching Modified Condition/Decision Coverage (the DO-178C DAL A structural-coverage
objective), proves why each remaining condition cannot be covered, and checks itself against clang's own MC/DC
instrumentation (`-fcoverage-mcdc`).

## How the equivalence check works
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
| `proven` | no difference for any input under the backends' stated semantics and assumptions (see the notice above: currently not a guarantee) |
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


## Running from a source checkout
```
git clone https://github.com/proofline-verify/proofline && cd proofline
python3 -m venv .venv && . .venv/bin/activate && pip install -e '.[test]'
sudo apt install clang cbmc llvm libclang-rt-18-dev   # llvm + libclang-rt only for MC/DC (`proofline mcdc`)
proofline mcdc examples/flight_logic.c --md out.md
proofline equiv examples/flight_logic.c:gear_warning examples/equiv/variants.c:gear_warning__bug_boundary
python3 -m pytest -q tests
```
The `python3 -m mcdc.<module>` forms used below work from the checkout without installing.
`scripts/cleanroom.sh` replays the Install section on a fresh Ubuntu 24.04 container (Docker) and times it to the
first result.

## Results so far (reproducible with the commands above)
- **External benchmark (public data):** 2,976 C functions rewritten by an LLM (SK2Decompile outputs on Bringup-Bench,
  both MIT/Apache-licensed); 1,055 of the rewrites compile. With both backends (CBMC and Alive2): **127 proven
  equivalent, 150 equivalent within stated bounds, 83 confirmed behaviour changes (22 distinct functions)**, 606
  inconclusive, 2,010 not analysed (mostly rewrites that do not compile). The two backends never disagree where both
  decide; Alive2 decides 108 pairs CBMC does not. **18 of the confirmed changes (7 distinct functions: `fix_loud`,
  `DFS_test`, `towers`, `e_series`, `getUpRight`, `genrand`, `search`) pass the programs' own tests**, e.g. a loudness
  function whose first call runs a 100-iteration table setup (within the loop bound only `n=0` was ever compared; the
  native differential check beyond the bound found it).
- **How a "behaviour change" is established:** a solver counterexample, replayed natively (both versions compiled and
  run), then re-executed concretely under CBMC's model of C with every undefined-behaviour check (bounds, pointers,
  division, signed overflow, shifts, pointer overflow; uninitialised locals where CBMC can apply it). It counts only if
  the original has no undefined behaviour on that input and the difference also holds in that model (or the rewrite has
  undefined behaviour where the original has none). Of the stored counterexamples, none failed this check; 6 could not
  be re-executed (time, memory, signature adaptation) and are reported as inconclusive. Earlier, a native UBSan
  pre-filter removed 4 counterexamples where the original overflowed. Not covered by the model: strict aliasing,
  sequencing, library internals. A behaviour change is not a bug unless behaviour was meant to be preserved (here it
  was: the rewrites are decompilations).
- **Caveats:** proven/bounded hold from the program's initial globals unless the per-pair report says the recheck from
  arbitrary entry values passed. These are results on one public benchmark; on four small real libraries (16 changed
  functions, `docs/real-repo-trial.md`) only 1 got a definitive verdict: struct-pointer, function-pointer and `void *` interfaces
  are not modelled yet.
  Write-up of the test-missed findings with reproduction commands: `docs/findings-sk2decompile.md`; full per-pair
  report: `docs/bench/equiv_external_hybrid.md`. Benchmark harness: `mcdc/equiv_external.py`.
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
Real C code that breaks it, and teams verifying AI-generated or AI-translated code. Open an issue or write to proofline@agentmail.to.

License: Apache-2.0.
