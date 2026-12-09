# verified-c: results on the test split (v0.2 with the anti-vacuity guard, 2026-12-08)

> **Notice (2026-12-09): soundness claims withdrawn pending remediation.** An independent technical review reproduced
> defects in this grader. Wrong candidates were graded `proven` (reward 1, strict mode included) when the candidate's
> behaviour depends on compiler-identifying macros (CBMC preprocesses with gcc, native runs use clang) or adds signed
> overflow on a rare input (the proof models wrap-around arithmetic). `bounded` paid reward 1 in default mode for wrong
> candidates whose difference lies beyond the loop bound, under pointer aliasing, or for overlapping buffers. The
> published false-accept figures (including "0% non-equivalent among accepts") were measured with ground truth built
> from our own tools and random testing, which share these blind spots; they are **not** evidence that the grader
> accepts no wrong programs and should not be cited as such. Until fixes are independently re-reviewed: treat
> `proven` as "no difference found by the backends under their stated semantics", do not use `bounded` as a pass,
> and do not rely on this tool as a sound equivalence checker. Details and fixes will be published here.

All numbers [VERIFIED]: produced by the commands at the end. v0.1 rows: `eval_test.jsonl` (summary `summary_test.json`);
v0.2 rows (guard on): `eval_test_guarded.jsonl` (summary `summary_test_guarded.json`), built by `regrade_guard.py`
from the v0.1 rows: every v0.1 accept re-graded with the guard (the guard only acts on accepts, so no other verdict can
change), and the native random test re-run with 256-element pointer buffers. Grader as specified in README.md (D-020
order: native differential first, then Alive2 30 s, then CBMC 60 s; then the guard on any accept). Machine shared with
another job, 2 workers.

**The test split is no longer fully held-out for vacuous accepts.** The guard (v0.2) was designed because the v0.1
test evaluation exposed degenerate tasks; its threshold was fixed on DEV only, but the decision to build it, and its
regression tests, come from test-split findings. The v0.2 accept-side numbers on this class are therefore not a
held-out estimate; a fresh held-out split is needed for that.

## Headline: accept side (share of ACCEPTED candidates that are not equivalent)

Population: the 161 seeded mutants and SK2Decompile outputs of the 45 test tasks that compile in the task context
(trivial rewrites excluded: equivalent by construction). "Non-equivalent" = a semantically valid, natively confirmed
difference from any tool (our differential stage, Alive2, CBMC), or a difference from a 10,000-input native random test
(`mcdc.cbmc_equiv --random --elems 256`, sandboxed); the right column also counts a failing Bringup-Bench program test.
Candidates with none of these are assumed equivalent (unproven where no backend proved them) [ASSUMPTION].

| Grader | Accepts | Non-equivalent among accepts | + program test fails |
|---|---|---|---|
| (a) test-only: the program's own test passes (132 candidates have a test) | 53 | 10 (18.9%) | 10 (18.9%) |
| (b) fuzz-only: our differential stage (~10 s CPU) and the 10,000-input random test both find nothing | 71 | 18 (25.4%) | 25 (35.2%) |
| (c) **ours v0.2, default (proven or bounded, guard on)** | 38 | 0 (0%) | **0 (0%)** |
| (c') **ours v0.2, strict (proven only, guard on)** | 24 | 0 (0%) | **0 (0%)** |
| (c) ours v0.1, default (no guard) | 50 | 0 (0%) | 6 (12.0%) |
| (c') ours v0.1, strict (no guard) | 33 | 0 (0%) | 6 (18.2%) |

All 45 test tasks are included in the v0.2 rows (no degenerate-task exclusion needed). Excluding the 7 degenerate tasks
(134 candidates): test-only 53 / 10 non-equivalent, fuzz-only 50 / 6 (7 with program tests), ours v0.2 38 / 0 (strict
24 / 0): no mutant or SK2 accept on the degenerate tasks survives the guard, so both views agree.

Budget: our grader v0.2 median 3.3 s, p90 33 s per compiling candidate (v0.1: 1.8 s / 32 s; the guard adds coverage,
cached per reference, and a 10,000-input random run to each accept); the fuzz-only baseline used the same differential
stage plus a random test of median 2.6 s. libFuzzer was not run here (the budget-matched comparison with libFuzzer is
E-g, product/bench/differentiation). The 18 fuzz-only false accepts were all shown different by Alive2 (13) or CBMC
(5) with natively confirmed counterexamples. Sample sizes are small (no confidence intervals claimed). Claim allowed by
these numbers: **fewer false accepts at comparable compute on this benchmark**; not "finds more bugs".

## v0.2 anti-vacuity guard (grader.guard)

Before any `proven`/`bounded` verdict pays, the grader checks that the comparison actually exercised the reference:

1. **Coverage of the reference under the harness assumptions** (`mcdc.cbmc_equiv.coverage`, new): the CBMC harness of
   the accept's own bounds (unwind, pointer-buffer size; Alive2 accepts use 33/32) with the reference as both versions,
   `cbmc --cover location`, counting only the goals of the second copy, which runs after the first returned, so every
   input excluded by the reference's undefined behaviour is already excluded. A reference line that no admitted
   execution reaches -> verdict `vacuous`, reward None, lines listed in `detail`. Output comparisons are removed from
   the coverage harness (otherwise proving their "difference" goals unreachable is the whole equivalence problem: 5 min
   for `fix_mpy`, < 1 s without), and a line counts as covered if any of its goals is (goto conversion leaves dead
   jumps after `return`). Cached per reference and bounds.
2. **Entry state** (CBMC accepts): the engine re-checks a result from arbitrary entry values of mutable globals; if
   that re-check found a difference, did not finish, or was not run, verdict `inconclusive`, reward None. (Alive2 does
   not use the initial values of globals, so its proofs already hold for every entry state.)
3. **Native random test** (10,000 inputs, 256-element pointer buffers, sandboxed, 120 s): any difference -> verdict
   `inconclusive` (an accept contradicted by a native run never pays); share of inputs on which the reference returns
   normally < `UB_FREE_MIN` -> `vacuous`.

`UB_FREE_MIN` fixed on DEV only (`dev_guard_calibration.jsonl`, reference vs itself): dev shares range over 1.0 ...
0.56 (minspan/minVal), 0.0015 (weekday/dayOfWeek, valid dates only) and 0 (graph-tests/addEdge_DFS: in-range indices,
which random 32-bit values almost never are). Neither of the last two is vacuous (full coverage), so the share does not
separate narrow input domains from vacuity; the threshold was set to 1/10,000 (the native cross-check must have run the
reference at least once) and coverage is the actual anti-vacuity check. On dev, coverage was complete for all 16
references at (33, 32); at (8, 4) two (minVal, aggregate_height) are not covered, which is why bounds come from the
accept itself.

### Regression: the 7 degenerate test tasks

| Task | v0.1 accepts (mutants) | v0.2 verdict | Why |
|---|---|---|---|
| life/getLeft, getRight, getUp (2), getUpLeft, getUpRight | 6 mutants proven | 6 `vacuous` | coverage: `char retval = grid[x - 1][y];` (etc.) reached by no admitted execution (`grid` rows are NULL at entry) |
| life/getDown, getLeft, getRight, getUp, getUpLeft, getUpRight | 6 trivial rewrites proven | 6 `vacuous` | same |
| bit-kernels/count_bits_table | 3 mutants proven (CBMC) | 3 `inconclusive` | entry re-check did not finish (table is zero at entry); coverage alone does not catch this one (1/1 covered) |
| bit-kernels/count_bits_table | trivial rewrite proven (Alive2) | still `proven` | Alive2 proof holds for any table contents: a valid accept |

All 9 wrong mutant accepts and all 6 program-test contradictions of v0.1 are withheld. Tests:
`tests/test_env_verified_c.py::test_degenerate_tasks_accepted_mutants_are_no_longer_accepted` (getLeft m0,
count_bits_table m0), `test_guard_*`, and engine tests in `tests/test_cbmc_coverage.py`.

### Cost: decisions lost outside the degenerate class

Of 78 v0.1 accepts on the 38 non-degenerate test tasks (trivial + mutants + SK2), **4 (5.1%) are no longer accepted**:

- audio-codec/decode m2 (an equivalent mutant), decode SK2 O0/model2, encode SK2 O0/model1 -> `vacuous` by the random
  share: the reference has a `len` parameter and returns normally only when `len` fits the 256-element buffers, i.e.
  on 0-1 of 10,000 random inputs (0 for these three candidates, 1 for the other decode/encode candidates, which stay
  accepted: the count depends on memory layout after out-of-bounds writes, so this rule is noisy at the threshold).
  Coverage was complete: these are false `vacuous` verdicts (conservative).
- congrad/cg_checksum trivial rewrite -> `inconclusive`: the entry re-check of `x[1024]` (doubles) timed out.

Decided share of compiling candidates: 97.1% (v0.1) -> 87.9% (v0.2); of the 25 undecided, 15 are `vacuous` and 10
`inconclusive`; trivial rewrites decided 37/45 (6 vacuous are the life tasks).

### The aes random-test artefact (v0.1 "potential grader errors")

Harness, not engine: with 4-element pointer buffers the random test reports 5,568 differences between `add_round_key`
and ITSELF; with 256 elements 0 differences (5,597 runs complete, 4,403 skipped by the reference's own UB) [VERIFIED].
The functions access 16 bytes through pointer parameters; the extra 12 bytes go into the other version's buffer, which
`-fsanitize=bounds` does not trap for pointers. The random test now takes `--elems` (grader and evaluation use 256), and
all 124 v0.1 random runs were repeated with 256: the 3 trivial "differences" disappear, no other result changes.  On this split no
accept that reached the guard's random step was contradicted by a 256-element native run (0 of 78).

### Remaining known holes

- Pointer-valued globals are still fixed at their initial values (no nondeterministic valid pointees at entry; the
  optional engine fix was not done). The guard turns these into `vacuous` when a branch becomes unreachable, but a
  global pointer that is NULL at entry and only read on a path that also has other effects can still hide behaviour
  if every line is reached by some admitted execution (location coverage, not path or MC/DC coverage).
- Location coverage is per line: a line reached on SOME admitted input counts, even if the interesting values of that
  line are excluded (e.g. an index expression whose only admitted value is 0).
- The UB-free-share rule is noisy near its threshold and penalises narrow-domain functions (false `vacuous`).
- Bounded accepts remain bounded (see README); strict mode is unaffected by these holes only for Alive2 proofs.
- The guard relies on the same CBMC model as the proof (shared-mode failure is possible).

## v0.1 critical issue: degenerate tasks reward wrong candidates (found by the program tests; fixed by the v0.2 guard)

6 seeded mutants of bb/life/{getLeft, getRight, getUp, getUpLeft, getUpRight} were graded **proven** (CBMC) although
the program's own test fails with them. Cause: these functions read `grid[x - 1][y]` where `char **grid = gridRoots`
and `gridRoots[70]` is filled at run time by `main`. The grader compares one call from the program's initial global
state (documented assumption), where every row pointer is NULL; inputs on which the reference has undefined behaviour
are excluded, so only the boundary path (`return DEAD`) is compared and any change to the indexing is "proven". The
same class: bb/bit-kernels/count_bits_table (reads `popcount_table[256]`, zero until `init_popcount_table` runs; 3
mutants proven; no program test available for them). The verdicts are correct under the stated semantics, but as a
reward they are false accepts: **7 of 45 test tasks (bb/life/getDown, getLeft, getRight, getUp, getUpLeft, getUpRight,
bb/bit-kernels/count_bits_table) should not be used for training**. They passed curation because one curation mutant
changed the boundary path. Not a grader crash or an invalid counterexample: no proven/bounded verdict was contradicted
by the native random test on mutants or SK2 outputs (13/13 accepted mutants checked, 0 differences).

Fix proposed in v0.1 (superseded by the grader-side guard above, which does not depend on curation):
1. curation rule: drop tasks where the reference has undefined behaviour from the initial state on most inputs
   (the native random test skips them: e.g. 9,999/10,000 skipped), or whose reference reads a global array/pointer
   that is zero/NULL at program start and written elsewhere;
2. engine change (product/mcdc, not modified here): for globals of pointer/array type, an entry-state check with
   nondeterministic valid pointees, as already done for scalar globals; or report "vacuous on all non-boundary paths".

## v0.1 decidedness and latency (test split, 45 tasks, no guard)

| Candidates | Graded | Compile errors | Decided of compiling | Median s | p90 s |
|---|---|---|---|---|---|
| (a) trivial rewrite (all locals/params renamed, dead local) | 45 | 0 | 44/45 (97.8%): 27 proven, 17 bounded, 0 different | 2.0 | 26.6 |
| (b) seeded mutants (eval seed, curation mutants excluded) | 110 | 0 | 105/110 (95.5%): 92 different, 9 proven, 4 bounded | 2.5 | 38.8 |
| (c) SK2Decompile outputs (O0-O3, model1+model2) | 166 | 115 | 51/51 (100%): 24 proven, 13 bounded, 14 different | 1.2 | 25.7 |
| all | 321 | 115 | 200/206 (97.1%) | 1.8 | 32.1 |

- Decided verdicts by backend: differential stage 82, Alive2 68, CBMC 50. Max 66 s.
- Undecided: bb/rsa-cipher/mod_inverse (trivial + 4 mutants; both backends time out; it was decided within 60 s at
  curation, so it sits at the time limit) and one rho-factor mutant.
- Trivial rewrites: 0 reported different (no false rejection).
- Mutants: 13 accepted (9 proven, 4 bounded): 9 are the degenerate tasks above; the other 4 (audio-codec/decode x2,
  rho-factor/multiplication_modulo x2) are `0 -> 1` changes of a dead initial value or of a value-less ternary arm,
  i.e. equivalent mutants by inspection; the native random test agrees (0 differences).
- Mutants per task: 21 tasks have 4, 2 have 3, 7 have 2, 6 have 1, 9 have 0 (small functions: after excluding the
  curation mutants no mutation site is left). The ">= 3 mutants per task" target is met for 23/45 tasks only.
- SK2Decompile compile errors (115/166; 36 of them pass the program's test in their original file): undeclared
  identifiers 53 (macro names that the task context has expanded), conflicting types with the fixed prototype 46,
  `static` target after the non-static prototype 12, unknown type names 4. This is the environment's rule (fixed
  signature, expanded context), not a grader error; a linkage normalisation (`static`/`inline` on the target) is a
  v0.2 candidate to be evaluated on dev only.

## The benchmark's own tests vs the grader

Among decided candidates whose Bringup-Bench program test passes (51): 10 are behaviour changes with a valid
counterexample (19.6%), all seeded mutants (10 of 14 test-passing decided mutants); 0 of 37 test-passing SK2 outputs.
Examples: bb/aes/inv_mix_columns m2, bb/aes/inv_sub_bytes m0, bb/aes/mix_columns m3, bb/audio-codec/encode m1,
bb/checkers/movable_checker m1/m3.

## Potential grader errors checked

- Native random test vs accepted mutants/SK2 outputs: 0 contradictions.
- Program test vs accepted candidates: 6 contradictions, all the degenerate-task class above (critical, see fix).
- The random test reported differences on 3 TRIVIAL rewrites graded bounded (bb/aes/add_round_key, inv_mix_columns,
  mix_columns: 5,568-7,478 of 10,000 inputs, exit status 26112). These candidates are the reference with renamed
  variables, so the differences are an artefact of the random harness, not a grader error [ASSUMPTION about the cause:
  not investigated; likely out-of-bounds reads on buffers shorter than the 16 bytes these functions access, which
  `-fsanitize=bounds` does not trap for pointer parameters]. v0.2: confirmed, see "The aes random-test artefact".
- Engine false positive seen during curation (conservative direction, loses decisions, never accepts): the semantic
  check rejects a valid native difference of bb/aes/inv_shift_rows mutants as "use of uninitialized local variable
  res", although `res[16]` is fully written before it is read (CBMC `--uninitialized-check` on arrays).

## Curation (before freezing)

Pool: 190 self-contained functions of permissively licensed Bringup-Bench programs (125 that SK2Decompile evaluated +
65 others; static inline functions of the shared libmin.h header excluded after a first pass put 80 copies of
`__fpclassify` into the pool). Kept 61 (decided the curation rename -> proven/bounded and one of two curation mutants
-> different, each within 60 s). Main drop reasons: a curation mutant not decidable (Alive2 replay supports integer
parameters only; CBMC does not model 2-D array or struct-by-value parameters), timeouts, no mutation site. Frozen as
tasks.jsonl, sha256 f83e23d79b50b4f655f60ca417a1b39221a2be81ef1d387dd961689322346556 (commit b01c5ec) before any
evaluation; split by program: dev 16 (6 perf, 5 readability, 5 decompile), test 45 (17 perf, 22 readability, 6
decompile). Only 11 decompile-to-source tasks: most SK2Decompile functions are not self-contained.

## Packaging

`verified_c.py`: `load_environment()` for verifiers 0.1.x (SingleTurnEnv + Rubric; checked with verifiers 0.1.11: 16
dev rows, `equivalence` = 1.0 and `decided` = 1.0 on the reference) and `VerifiedCTaskset` for verifiers 0.5.0 v1
API (checked by calling the reward on a stand-in trace; no model rollout run, no hub, no account).

## Commands

```
S=${WORK:?set WORK to a scratch directory holding the clones}; BB=$S/h8data/bringup-bench
SK2=$S/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results
export ALIVE_TV=$S/ext/a2-build/alive-tv
cd product
python3 envs/verified_c/build_tasks.py pool --extra --bench-root $BB --infer-dir $SK2 --work $S/vc --out $S/vc/pool4.jsonl
python3 envs/verified_c/build_tasks.py curate --pool $S/vc/pool4.jsonl --out $S/vc/curation.jsonl --jobs 2
python3 envs/verified_c/build_tasks.py freeze --pool $S/vc/pool4.jsonl --curation $S/vc/curation.jsonl
python3 envs/verified_c/evaluate.py --bench-root $BB --infer-dir $SK2 --out $S/vc/eval_test.jsonl --jobs 2
python3 envs/verified_c/evaluate.py --summarise envs/verified_c/eval_test.jsonl
# v0.2 guard
python3 envs/verified_c/regrade_guard.py calib dev envs/verified_c/dev_guard_calibration.jsonl   # fixes UB_FREE_MIN
python3 envs/verified_c/regrade_guard.py regrade $S/guard/regress_all.jsonl --infer-dir $SK2
python3 envs/verified_c/regrade_guard.py rerandom $S/guard/rerandom.jsonl --infer-dir $SK2
python3 envs/verified_c/regrade_guard.py merge $S/guard/regress_all.jsonl $S/guard/rerandom.jsonl
python3 envs/verified_c/evaluate.py --summarise envs/verified_c/eval_test_guarded.jsonl
```
(The dev calibration file in the repository was produced by an earlier inline version of `calib` with the same
measurements and field names `share`/`cov8`/`cov33`; the regrade ran before the guard's random run got its own 120 s
timeout, which no run reached.)
(Curation ran incrementally over pools 2-4 of growing size; curation is resumable by task id and each row depends only
on its task. The "+ program test fails" and "excluding degenerate" columns are the `with_program_test_fails/*` entries
of the summary, added after the run; the summary is saved as `summary_test.json`.)
