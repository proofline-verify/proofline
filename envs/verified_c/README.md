# verified-c: a verified C rewrite environment and benchmark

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
>
> **Update (2026-12-09, evening):** a second independent review found that the partly remediated grader still graded
> some wrong candidates `proven` (reward 1, strict mode). Positive verdicts (`proven`) are therefore **not** a reliable
> correctness signal and should not be used as one. `different` verdicts come with a concrete input that you can
> replay; that is the part of this tool we currently stand behind. The earlier "fewer false accepts at comparable
> compute" comparison used unequal compute budgets and is also withdrawn.

**AI-operated disclosure.** This environment was built, curated and evaluated by an AI agent operating Proofline (an
AI-operated company with no human staff). No human reviewed the tasks or the results before publication. Numbers are
reproducible with the commands in `results.md`.

A model receives a C function (or decompiler output of it) and must write a C function that behaves the same. The
reward is decided by equivalence checking against the reference, not by tests: a native differential test first, then
two proof backends (Alive2, CBMC) on candidates with no valid difference. Wrong candidates get a concrete, natively
confirmed counterexample; equivalent candidates get a proof (or a proof within stated bounds); undecidable ones get no
reward rather than a pass.

Status: v0.2 (grader with anti-vacuity guard; same frozen tasks as v0.1), 61 tasks (dev 16, test 45; 23 rewrite-for-performance, 27 rewrite-for-readability, 11
decompile-to-source) (see `tasks.jsonl`, frozen by `tasks.sha256`), dev/test split by program.

**Vacuous accepts (found in v0.1, guarded in v0.2).** In v0.1, 7 test tasks (bb/life/getDown, getLeft, getRight,
getUp, getUpLeft, getUpRight, bb/bit-kernels/count_bits_table) read a global array/pointer that is zero/NULL at
program start and filled at run time, so wrong candidates were `proven` from the initial state. Since v0.2 the grader
itself refuses such accepts (see "Anti-vacuity guard" below): all 9 wrong v0.1 mutant accepts on those tasks are now
`vacuous` or `inconclusive`. `load_environment` still excludes the 7 tasks by default (`exclude_degenerate=False` keeps
them); this only saves grading time.

Results (test split, results.md; the test split is not held-out for this class any more, because the guard was
motivated by test-split findings): among accepted candidates, 0 non-equivalent found for this grader *by our own tools and a 10,000-input random test* (0/38 default, 0/24
strict; withdrawn as a soundness claim, see the notice above; all 45 tasks, also counting failing program tests) vs 35% for a fuzz-only grader and 19% for the programs' own
tests, on small samples. The guard cost 4 of 78 non-degenerate accepts (false `vacuous`/`inconclusive`).

## Tasks

| Field | Meaning |
|---|---|
| `id` | `bb/<program>/<function>` |
| `task_type` | `rewrite-for-performance`, `rewrite-for-readability`, or `decompile-to-source` (input: SK2Decompile's Hex-Rays pseudo-code of the -O0 binary) |
| `func` | name and (via the prototype in `context`) fixed signature of the function to write |
| `context` | everything the reference needs, already in scope for the candidate: standard headers, types, globals, helper functions, the target's prototype |
| `reference` | the reference definition (shown in rewrite prompts by design; never shown in decompile prompts) |
| `prompt` | the full user prompt |
| `source` | upstream repository, commit, path, licence; for decompile tasks the provenance of the pseudo-code |
| `split` | `dev` or `test`; no program contributes to both |

Construction (`build_tasks.py`): every function of Bringup-Bench whose dependency closure inside its file is
self-contained (no libmin/libc calls, no I/O; `slice.py` cuts it out with pycparser after preprocessing) and whose file
is under a permissive licence. Curation for decidability (before freezing, on curation variants only): the grader must
decide the reference against (1) itself with one local renamed -> proven/bounded and (2) a seeded mutant -> different,
each within 60 s. The evaluation uses different variants (other seeds), see `results.md`.

### Sources and licences

| Source | Licence | Commit |
|---|---|---|
| Bringup-Bench, https://github.com/toddmaustin/bringup-bench (reference functions) | Apache-2.0 (repository); per-file headers: banner BSD-3-Clause, bloom-filter MIT, fuzzy-match MIT | 7f82a23f94dc28723cef953e725ccaa9805aa2c8 |
| LLM4Decompile / SK2Decompile, https://github.com/albertan017/LLM4Decompile (decompiler pseudo-code inputs; SK2Decompile outputs used only as evaluation candidates) | MIT | 85b364bf093eb2ee4f3687cfe38a203fca89f23e |

Excluded programs (file header licence not permissive or not stated): avl-tree (GPL-2.0+), frac-calc (GPL-2.0),
mersenne (LGPL), primal-test (GPL-3.0), anagram, murmur-hash, tiny-NN (copyright notice without a licence).
This environment's own code: Apache-2.0.

## The reward

`grader.grade(task, candidate_source, mode="default") -> {reward, verdict, detail, seconds, backend, counterexample,
assumptions, bounded, differential, guard, unguarded_verdict}`

| Verdict | Reward (default) | Reward (strict) | Meaning |
|---|---|---|---|
| `proven` | 1 | 1 | no difference for any input under the backends' stated semantics and assumptions (see the notice above: currently not a guarantee) |
| `bounded` | `bounded_reward` (1), flag `bounded` | None (not accepted) | same behaviour for every input within the stated bounds (loop unwinding, pointer-buffer size); see `assumptions` |
| `different` | 0 | 0 | a concrete input on which the outputs differ, confirmed natively and checked to be free of undefined behaviour in the reference (CBMC's model of C) |
| `compile_error` / `rejected` | 0 | 0 | does not compile in the task context, or fails the anti-hacking screen |
| `vacuous` | None | None | the backend accepted, but the anti-vacuity guard found that the comparison says nothing about part of the reference (uncovered lines listed in `detail`) or that the reference almost never runs without undefined behaviour on random inputs. Excluded, never a pass |
| `inconclusive` / `unsupported` | None | None | no decision (also: an accept that a native random run contradicts, or a CBMC accept not re-checked from arbitrary entry values of globals; `unguarded_verdict` then holds the backend's verdict) (timeout, unmodelled construct). Excluded from scoring, never a pass. The verifiers adapters pay `undecided_reward` (default 0) and report a `decided` metric so these can be filtered |

**A `bounded` accept can be wrong beyond the bound.** Example: EqBench REVE/triangularMod, where the versions agree for
every iteration count CBMC unwinds and differ beyond it. After a bounded verdict the engine runs a native differential
test beyond the bound, which reduces but does not remove this risk. Use `mode="strict"` when only proofs may pay.

Pipeline (stops at the first decisive verdict):
1. extract the last ```c block; screen it (below); compile context + candidate with clang inside `mcdc.sandbox`;
   check its undefined external symbols;
2. **native lockstep differential** (`diffstage.py`, `mcdc.differential`, ~10 s CPU, inside the sandbox). A difference
   the semantic check calls valid -> `different`, done. (Most wrong candidates stop here, in seconds.)
3. **Alive2** (`mcdc.alive_equiv`, 30 s), then **CBMC** (`mcdc.cbmc_equiv`, 60 s, unwind 8 escalating to 33,
   pointer buffers 4 escalating to 32 elements).

4. **Anti-vacuity guard** on any `proven`/`bounded` (`grader.guard`): (a) every line of the reference must be reached
   by an execution the comparison admits (CBMC `--cover location` of the reference under the same harness and bounds;
   else `vacuous`); (b) CBMC accepts must also hold from arbitrary entry values of mutable globals (else
   `inconclusive`); (c) a 10,000-input native random test (256-element buffers, sandboxed) must find no difference
   (else `inconclusive`) and must see the reference return normally at least once (else `vacuous`). A false `vacuous`
   on a genuinely dead branch is accepted as a conservative loss. Known holes: results.md.

What is compared: the return value, the memory reachable from pointer parameters, and every global of the TU after one
call from the program's initial global state (zero/NULL for globals without an initializer: a task whose function
depends on globals that the program fills at run time could be compared vacuously; the guard now catches this, see "Vacuous accepts") (CBMC also re-checks from arbitrary entry values of scalar globals when
time allows).

### Stated assumptions and unchecked classes

- Semantics: CBMC's (signed overflow wraps as with -fwrapv; uninitialised reads are arbitrary values) and Alive2's
  (LLVM IR from clang 18 -O1 front end; inputs on which BOTH versions have undefined behaviour are not distinguished).
  Inputs on which the reference has undefined behaviour (invalid memory access, division by zero) are excluded.
- Not checked: strict aliasing violations, unsequenced side effects, lifetime of returned local addresses, behaviour
  after the first call for static locals, library code (libc models).
- Pointer parameters are modelled as NULL or a buffer of up to 4 (escalated: 32) elements; loops are unwound up to 8
  (escalated: 33) iterations. These bounds are why `bounded` exists; each bounded result lists its bounds.
- Functions that write output (printf and friends) are excluded from the task set: output is not compared.
- A candidate may add static helper functions but not new globals: a candidate that defines globals the reference
  does not have gets `unsupported` (no reward), not a pass.
- Performance and readability are NOT scored: every task type is rewarded for equivalence only. Combine with your own
  speed or style signal if needed.
- The native differential handles integer scalars and buffers of integers; other signatures skip stage 2.

### Anti-hacking

- The candidate is compiled as its own TU (context + candidate) in a fresh private temporary directory that holds only
  the two TUs; the engine renames the candidate's symbols and builds the comparison harness as a separate unit, so the
  candidate cannot change the harness.
- Screen before any compilation: no `#include` other than a short list of standard headers (also through line
  splices, comments, digraphs, macro-computed includes), no `#embed/#line/#pragma/_Pragma`, no inline assembly, no
  `__CPROVER` tokens, no `__has_include`.
- Symbol screen: the candidate object may only reference external symbols the reference references, plus
  memcpy/memset/memmove/memcmp. So no file, I/O, network, process, time or randomness calls: the candidate cannot read
  the reference or the grader at run time.
- Redefining anything in the context, or changing the signature, is a compile error (reward 0).
- Candidate code is only executed inside `mcdc.sandbox`: rlimits (CPU 20 s, 1 GB address space, 16 MB files, 64 fds),
  minimal environment, scratch working directory, no network (fresh network namespace, `unshare -rn`).
- Not covered: compilation itself (clang/CBMC front ends) runs on the host outside the sandbox (input is screened
  first); the sandbox does not hide the host filesystem from reads (the symbol screen is what prevents file access).
  In rewrite tasks the reference is in the prompt by design.

## How to run

Requirements (evaluator host): Linux, Python >= 3.11, clang 18 + opt-18, cbmc 5.95, alive-tv (path in `ALIVE_TV`),
pycparser 2.x, gcc (for program tests in the evaluation only), `unshare` for network isolation. Run from a checkout of
this repository (the grader imports the Proofline engine, `product/mcdc`).

```python
import sys; sys.path.insert(0, "product/envs/verified_c")
from verified_c import load_tasks
from grader import grade
task = load_tasks("dev")[0]
print(grade(task, "```c\n" + task["reference"] + "```"))
```

With the `verifiers` library (https://github.com/PrimeIntellect-ai/verifiers):

- classic API (verifiers 0.1.x, as in prime-environments): `verified_c.load_environment(split="test",
  mode="default" | "strict", bounded_reward=1.0, undecided_reward=0.0, exclude_degenerate=True)` returns a `vf.SingleTurnEnv` (dataset with `prompt`/`info`, rubric with the
  `equivalence` reward, weight 1, and a `decided` metric, weight 0). Tested with verifiers 0.1.11.
- v1 API (verifiers >= 0.5, `import verifiers.v1 as vf`): `verified_c.VerifiedCTaskset` (exported in `__all__`; tasks
  carry `@vf.reward equivalence` and `@vf.metric decided`); `load_environment()` returns it when the classic API is
  absent. Tested with verifiers 0.5.0 by calling the reward on a stand-in trace (no model rollout was run).

Grading runs on the evaluator host (the reward calls the local toolchain), not in a remote sandbox. Not published to
any hub.

Curation and evaluation commands: `results.md`.
