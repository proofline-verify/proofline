# H8 external benchmark, hybrid backend: CBMC reasoning + Proofline harness on public LLM-written C rewrites

Generated 2026-12-07. Reproduction: `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --offset 0 --limit 186 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/model2.0.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --offset 1116 --limit 186 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/model2.1116.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --offset 1302 --limit 186 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/model2.1302.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --offset 186 --limit 186 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/model2.186.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --offset 372 --limit 186 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/model2.372.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --offset 558 --limit 186 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/model2.558.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --offset 744 --limit 186 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/model2.744.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --offset 930 --limit 186 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/model2.930.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --offset 0 --limit 186 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/model1.0.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --offset 1116 --limit 186 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/model1.1116.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --offset 1302 --limit 186 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/model1.1302.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --offset 186 --limit 186 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/model1.186.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --offset 372 --limit 186 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/model1.372.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --offset 558 --limit 186 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/model1.558.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --offset 744 --limit 186 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/model1.744.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --offset 930 --limit 186 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/model1.930.json.tmp` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model2 --backend both --jobs 4 --ids O2/model2/7 O2/model2/11 O2/model2/86 O2/model2/94 O2/model2/118 O2/model2/129 O2/model2/135 O2/model2/137 O1/model2/6 O1/model2/10 O1/model2/99 O1/model2/123 O1/model2/134 O1/model2/140 O1/model2/142 O1/model2/167 O2/model2/246 O2/model2/250 O2/model2/291 O2/model2/330 O2/model2/332 O2/model2/342 O1/model2/227 O1/model2/252 O1/model2/256 O1/model2/290 O1/model2/338 O1/model2/340 O1/model2/350 O1/model2/351 O0/model2/5 O0/model2/9 O0/model2/10 O0/model2/23 O0/model2/24 O0/model2/86 O0/model2/99 O0/model2/123 O0/model2/134 O0/model2/141 O0/model2/143 O0/model2/169 O3/model2/238 O3/model2/242 O3/model2/273 O3/model2/321 O3/model2/323 O3/model2/333 O3/model2/2 O3/model2/8 O3/model2/83 O3/model2/123 O3/model2/129 O3/model2/131 O0/model2/229 O0/model2/254 O0/model2/287 O0/model2/339 O0/model2/341 --work $WORK/hy/full/work_model2 --json $WORK/hy/full/rerun_bounded.model2.json` + `python3 -m mcdc.equiv_external --infer-dir $WORK/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/infer_results --bench-root $WORK/h8data/bringup-bench --models model1 --backend both --jobs 4 --ids O2/model1/11 O2/model1/86 O2/model1/94 O2/model1/118 O2/model1/129 O2/model1/135 O2/model1/137 O2/model1/246 O2/model1/250 O2/model1/291 O2/model1/330 O2/model1/332 O2/model1/342 O1/model1/227 O1/model1/252 O1/model1/256 O1/model1/290 O1/model1/338 O1/model1/340 O1/model1/350 O1/model1/351 O0/model1/5 O0/model1/9 O0/model1/10 O0/model1/23 O0/model1/24 O0/model1/86 O0/model1/99 O0/model1/123 O0/model1/134 O0/model1/141 O0/model1/143 O0/model1/169 O3/model1/2 O3/model1/83 O3/model1/123 O3/model1/129 O3/model1/131 O3/model1/238 O3/model1/242 O3/model1/273 O3/model1/321 O3/model1/323 O3/model1/333 O0/model1/229 O0/model1/254 O0/model1/258 O0/model1/287 O0/model1/339 O0/model1/341 O1/model1/10 O1/model1/99 O1/model1/123 O1/model1/134 O1/model1/140 O1/model1/142 O1/model1/167 --work $WORK/hy/full/work_model1 --json $WORK/hy/full/rerun_bounded.model1.json` (chunks merged with `--rerender model2.0.json model2.1116.json model2.1302.json model2.186.json model2.372.json model2.558.json model2.744.json model2.930.json model1.0.json model1.1116.json model1.1302.json model1.186.json model1.372.json model1.558.json model1.744.json model1.930.json rerun_bounded.model2.json rerun_bounded.model1.json`) + (2026-12-07 L1) CBMC rerun of the 324 'signatures differ' pairs and all 163 CBMC proven/bounded pairs after the signature/output/stdio fixes: `--backend cbmc --ids ...`; cbmc fields of those rows replaced | 2026-12-07 verified rerun (thread-safe checker) of the 487 pairs that were 'signatures differ' or proven/bounded: cbmc fields replaced, entry-state recheck included; replaces the earlier rerun, which ran with a thread race. 61 pairs whose CBMC run reported 'Out of memory' are recorded as inconclusive, matching the checker fix in the same commit. | 2026-12-08 Alive2 second backend (mcdc/alive_equiv.py) run on the 1,040 pairs whose rewrite compiles for CBMC: python3 -m mcdc.equiv_external ... --backend alive2 --no-tests --timeout 60 --ids <those ids>; the 97 Alive2-bounded pairs rerun after adding the native differential check beyond the loop bound; 16 Alive2 'Out of memory' results recorded as inconclusive, matching the checker fix in the same commit. Pairs not run with Alive2 have no alive2 field. | 2026-12-08 L1 03:26: native lockstep differential beyond the bounds (mcdc/differential.py, integer and integer-buffer parameters) applied to the stored CBMC-bounded and Alive2-bounded results with the same files and flags the checker uses (the code now runs it after every bounded verdict): CBMC 2 bounded -> different, 88 bounded with evidence; Alive2 49 with evidence.`

Rerun 2026-12-08: the 92 pairs CBMC had reported "different" were re-checked with (a) the native UBSan pre-filter for signed overflow / shift in the original and (b) the static-inline linkage fix (the rerun spans that fix). 4 became inconclusive (the original overflows on the counterexample input), 3 timed out under load. Then every stored "different" counterexample (both backends) was re-executed concretely under CBMC's model of C with all undefined-behaviour checks (mcdc/semcheck.py; bench/semcheck/revalidate.py, apply.py; results bench/semcheck/sem_pass*.json): a "different" is kept only if the original is UB-free on that input and the difference also holds in CBMC's model (or the rewrite has UB where the original has none). 0 counterexamples were invalid; 6 could not be re-executed (timeout / out of memory / signature adaptation) and are now inconclusive. Not checked by that model: strict aliasing, sequencing, library internals.

## Data

- Rewrites: SK2Decompile inference results on BringUpBench, https://github.com/albertan017/LLM4Decompile `sk2decompile/evaluation/bringupbench/data/infer_results/` (MIT), commit `85b364bf093e`.
- Originals + provided tests: Bringup-Bench, https://github.com/toddmaustin/bringup-bench (Apache-2.0), commit `7f82a23f94dc`. Provided test = build the program with the rewrite swapped in (gcc), run it, diff stdout against the shipped `.out`.
- Levels: O0, O1, O2, O3; models: model2, model1 (model2 = final SK2Decompile output; model1 = skeleton phase).

## What the verdicts mean

- **proven**: same return value, pointer-parameter memory, globals (including the program's stdout buffer and libmin state) for every input, all loops fully unwound; entry state = the program's initial globals; inputs on which the original has an invalid memory access / division by zero are excluded.
- **bounded**: the same, but only for pointer inputs of at most 4 elements (or NULL) and/or executions within the unwind bound (8); executions where the original exits are not compared.
- **different**: counterexample found by the backend AND reproduced by compiling and running both versions natively (sandboxed).
- **inconclusive**: timeout, or a counterexample that did not reproduce natively.
- **unsupported**: the backend cannot model the pair (reason buckets below).
- Proofline engine verdicts are mapped: equivalent -> proven, equivalent-bounded -> bounded, different + native_confirmed -> different, unknown / unconfirmed different -> inconclusive.
- **union**: different if any backend has a natively confirmed difference, else the strongest equivalence verdict of any backend.
- **alive2** (where run): Alive2 `alive-tv --bidirectional` on the same full-program files, behind Proofline's guards (equivalence not used when a differing callee is left after inlining or a visible global is defined differently) and native replay of every counterexample (mcdc/alive_equiv.py). Semantics: LLVM (clang 18).

## Numbers

| Backend | proven | bounded | different (confirmed) | inconclusive | unsupported | s/pair median | s/pair p95 | s/pair median (supported) | s/pair p95 (supported) |
|---|---|---|---|---|---|---|---|---|---|
| proofline | 28 | 16 | 0 | 6 | 2926 | 0.2 | 0.6 | 0.2 | 1.3 |
| cbmc | 61 | 110 | 81 | 417 | 2307 | 0.4 | 109.8 | 13.5 | 120.6 |
| alive2 | 92 | 95 | 2 | 554 | 297 | 0.3 | 60.3 | 0.5 | 60.3 |
| union | 127 | 150 | 83 | 606 | 2010 |  |  |  |  |

Pairs: 2976. Provided tests over pairs whose unmodified program passes: {"build-fail": 1921, "pass": 667, "fail": 388}. Program baselines: {"pass": 90}. Seconds = wall time of the backend per pair (4 pairs in parallel; CBMC: SAT then Z3 within a 120 s budget, plus native replay).

- proofline: different -> provided tests {}; proven/bounded -> provided tests {"pass": 44}
- cbmc: different -> provided tests {"fail": 65, "pass": 16}; proven/bounded -> provided tests {"pass": 167, "fail": 4}
- alive2: different -> provided tests {"pass": 2}; proven/bounded -> provided tests {"pass": 187}
- union: different -> provided tests {"fail": 65, "pass": 18}; proven/bounded -> provided tests {"pass": 273, "fail": 4}

Backend conflicts (one backend proves/bounds equivalence, the other has a confirmed difference): 0 

Pairs only Alive2 decides (proven, bounded or confirmed different; no verdict from the other backends): 108

## Unsupported, top reasons (proofline)

| Reason | Pairs |
|---|---|
| rewrite not parseable C (syntax or undeclared type names) | 803 |
| arrays / writes through non-variables | 736 |
| function calls | 418 |
| char*/buffer parameter | 230 |
| 64-bit / 128-bit integer type | 166 |
| other pointer use (pointer return, pointer-to-pointer) | 162 |
| floating point | 156 |
| globals / unknown identifiers | 140 |
| other non-scalar type name (typedef'd struct/array/pointer) | 97 |
| string literal (engine parse/eval error, see note) | 18 |

## Unsupported, top reasons (cbmc)

| Reason | Pairs |
|---|---|
| rewrite does not compile in its program (undeclared names, syntax) | 1911 |
| signature differs from the original (parameter or return types) | 204 |
| pointer-to-pointer / array-pointer parameter | 113 |
| pointer (or pointer-containing) return type | 36 |
| rewrite does not preprocess | 25 |
| rewrite adds or removes globals | 10 |
| other parameter type (struct with pointers, function pointer, by-value struct) | 8 |

## Unsupported, top reasons (alive2)

| Reason | Pairs |
|---|---|
| other: Alive2: ERROR: Signature mismatch between src and tgt | 114 |
| rewrite does not compile in its program (undeclared names, syntax) | 72 |
| other: function not defined in both versions | 38 |
| other: Alive2: ERROR: Unsupported interprocedural transformation: non-constant global v | 24 |
| other: Alive2: ERROR: Unsupported interprocedural transformation: global variable @.str | 20 |
| other: Alive2: ERROR: Unsupported instruction:   %2 = load volatile i32, ptr @pl_stdout | 12 |
| other: Alive2: ERROR: Unsupported attribute: noalias | 10 |
| other: Alive2: ERROR: Unsupported instruction:   %3 = load volatile i32, ptr @pl_stdout | 4 |
| other: Alive2: ERROR: SMT Error: smt tactic failed to show goal to be sat/unsat memout | 2 |
| other: Alive2: ERROR: Unsupported interprocedural transformation: global variable @key_ | 1 |

## Divergences the provided tests missed (confirmed different, provided test PASSES)

| Pair | Function | Level | Model | Backend(s) | Counterexample | Checker note |
|---|---|---|---|---|---|---|
| O3/model2/156 | `graph-tests/graph-tests.c:towers` | O3 | model2 | cbmc | num=6, frompeg=0, topeg=0, auxpeg=0 | differs in return value |
| O3/model2/208 | `life/life.c:getUpRight` | O3 | model2 | cbmc | x=2147483647, y=0 | differs in return value |
| O3/model2/227 | `mersenne/mersenne.c:genrand` | O3 | model2 | alive2 | {} (2867219139 -> 1362492181) | Alive2: equivalent within 8 loop iterations; native differential testing found a difference beyond that bound, on the fi |
| O3/model2/283 | `rabinkarp-search/rabinkarp-search.c:search` | O3 | model2 | cbmc | txt=NULL, n=-2146369536, pat={-128, -64, 127, -127}, m=-2146369536, ret={0, 0, 0, 4} | the rewrite crashes natively on an input the original handles (pl_n_search.pointer_dereference.19) |
| O0/model2/224 | `life/life.c:getUpRight` | O0 | model2 | cbmc | x=2147483647, y=0 | differs in return value |
| O1/model2/149 | `graph-tests/graph-tests.c:DFS_test` | O1 | model2 | cbmc |  | differs in globals |
| O1/model2/202 | `kepler/kepler.c:e_series` | O1 | model2 | cbmc | bytes[0:]=00000000000000000000000000000000000000000000100000000000 | differs in return value |
| O1/model2/222 | `life/life.c:getUpRight` | O1 | model2 | cbmc | x=2147483647, y=0 | differs in return value |
| O2/model2/118 | `fft-int/fft-int.c:fix_loud` | O2 | model2 | cbmc | loud={176,155,208,229,178,61,113,183,142,113,133,212,67,187,158,77,115,103,11,91,249,218,177,130,217,76,174,107,135,212,123,105,183,210,103,85,251,148,123,65,137,254,99,81,121,239,76,142,55,71,1,221,14,190,107,223,168,153,48,116,66,158,157,196,77,187,24,148,241,42,220,19,201,92,202,93,137,114,50,72,26,128,253,194,43,245,166,23,197,78,118,62,120,72,68,86,192,153,112,240,93,9,247,168,215,86,22,232,177,138,209,246,197,20,0,56,96,90,52,0,62,176,221,190,147,146,89,165,158,249,194,237,154,25,241,130,195,2,124,144,59,239,26,28,118,38,218,69,39,117,29,139,42,248,87,243,10,112,202,135,0,52,102,72,198,171,38,116,8,38,208,55,83,69,255,22,130,101,79,25,213,236,91,23,93,73,31,143,228,83,187,226,119,19,149,212,61,161,32,56,10,154,121,57,221,218,153,144,167,94,32,166,199,178,103,205,198,129,22,222,229,170,103,97,155,178,75,189,94,84,230,169,204,135,12,54,234,127,19,129,130,113,199,150,97,9,13,11,239,40,96,172,59,207,46,104}, fr={28,168,127,177,248,57,79,15,127,163,200,5,27,219,174,149,254,27,23,177,138,41,197,96,212,91,239,166,31,247,240,209,120,16,154,143,118,204,57,41,71,39,5,223,240,9,41,133,128,31,15,17,107,125,103,139,88,96,246,5,83,3,109,9,185,226,247,78,2,208,47,23,3,7,211,226,59,101,9,185,78,206,83,215,56,84,18,84,136,103,111,27,123,201,70,198,151,130,191,244,227,46,96,6,236,227,104,62,192,173,106,34,48,208,59,69,121,19,175,48,38,20,198,129,244,215,150,13,219,164,9,201,220,121,63,63,21,39,59,79,195,166,229,180,195,190,19,171,6,26,138,133,146,253,226,31,163,176,233,212,155,44,10,176,37,193,40,248,17,81,179,42,156,209,86,200,171,60,186,213,200,45,201,108,184,203,102,54,222,109,215,174,189,34,12,198,225,128,175,36,244,75,175,228,139,48,158,43,225,140,179,202,65,199,128,15,71,15,115,217,156,225,90,156,41,183,108,4,110,2,190,175,160,181,224,125,95,111,123,117,197,92,234,213,160,81,33,53,95,119,123,45,111,231,240,149}, fi={178,49,119,81,157,16,60,254,39,161,194,11,87,67,47,71,19,7,167,252,27,43,91,109,95,39,139,160,203,146,77,87,237,90,98,80,244,29,239,36,232,161,160,231,186,167,180,3,249,220,197,124,134,245,104,26,138,63,209,96,88,12,246,67,251,250,205,178,199,104,130,69,101,95,1,21,143,122,110,54,0,192,51,243,190,95,203,20,166,119,51,215,82,208,31,65,71,73,27,9,39,163,84,252,83,197,170,179,34,168,119,71,39,91,123,37,141,80,228,151,32,110,66,110,66,238,181,98,112,50,76,48,124,210,91,23,233,154,151,228,3,153,248,191,234,45,159,68,54,150,237,60,54,82,14,102,242,61,87,251,152,249,180,217,166,129,132,131,130,141,182,89,65,157,248,81,237,124,250,149,100,138,49,151,146,163,160,39,141,30,12,210,1,93,11,185,138,17,29,109,237,92,226,159,242,225,130,191,204,153,86,44,166,45,27,241,72,52,2,154,53,205,220,145,92,122,214,27,65,87,63,179,14,8,246,5,39,91,121,235,136,41,225,248,105,129,56,226,81,55,239,36,222,201,8,32}, n=4, scale_shift=0 | equivalent within the bounds (pointer parameter 0 is NULL or points to a buffer of 32 elements; pointer parameter 1 is N |
| O2/model2/197 | `kepler/kepler.c:e_series` | O2 | model2 | cbmc | bytes[0:]=00000000000000000000000000000000000000000000100000000000 | differs in return value |
| O2/model2/217 | `life/life.c:getUpRight` | O2 | model2 | cbmc | x=2147483647, y=0 | differs in return value |
| O2/model2/236 | `mersenne/mersenne.c:genrand` | O2 | model2 | alive2 | {} (2867219139 -> 1362492181) | Alive2: equivalent within 8 loop iterations; native differential testing found a difference beyond that bound, on the fi |
| O3/model1/156 | `graph-tests/graph-tests.c:towers` | O3 | model1 | cbmc | num=6, frompeg=0, topeg=0, auxpeg=0 | differs in return value |
| O3/model1/283 | `rabinkarp-search/rabinkarp-search.c:search` | O3 | model1 | cbmc | txt=NULL, n=0, pat={-16, 0, 0, 64}, m=0, ret={0, 0, -687279872, -1430838488} | the rewrite crashes natively on an input the original handles (pl_n_search.pointer_dereference.19) |
| O1/model1/202 | `kepler/kepler.c:e_series` | O1 | model1 | cbmc | bytes[0:]=00000000000000000000000000000000000000000000100000000000 | differs in return value |
| O1/model1/297 | `rabinkarp-search/rabinkarp-search.c:search` | O1 | model1 | cbmc | txt={0, 0, 0, 32}, n=4, pat={-128, 0, 0, 33}, m=4, ret={0, 0, 0, 1} | differs in pointer outputs |
| O2/model1/118 | `fft-int/fft-int.c:fix_loud` | O2 | model1 | cbmc | loud={176,155,208,229,178,61,113,183,142,113,133,212,67,187,158,77,115,103,11,91,249,218,177,130,217,76,174,107,135,212,123,105,183,210,103,85,251,148,123,65,137,254,99,81,121,239,76,142,55,71,1,221,14,190,107,223,168,153,48,116,66,158,157,196,77,187,24,148,241,42,220,19,201,92,202,93,137,114,50,72,26,128,253,194,43,245,166,23,197,78,118,62,120,72,68,86,192,153,112,240,93,9,247,168,215,86,22,232,177,138,209,246,197,20,0,56,96,90,52,0,62,176,221,190,147,146,89,165,158,249,194,237,154,25,241,130,195,2,124,144,59,239,26,28,118,38,218,69,39,117,29,139,42,248,87,243,10,112,202,135,0,52,102,72,198,171,38,116,8,38,208,55,83,69,255,22,130,101,79,25,213,236,91,23,93,73,31,143,228,83,187,226,119,19,149,212,61,161,32,56,10,154,121,57,221,218,153,144,167,94,32,166,199,178,103,205,198,129,22,222,229,170,103,97,155,178,75,189,94,84,230,169,204,135,12,54,234,127,19,129,130,113,199,150,97,9,13,11,239,40,96,172,59,207,46,104}, fr={28,168,127,177,248,57,79,15,127,163,200,5,27,219,174,149,254,27,23,177,138,41,197,96,212,91,239,166,31,247,240,209,120,16,154,143,118,204,57,41,71,39,5,223,240,9,41,133,128,31,15,17,107,125,103,139,88,96,246,5,83,3,109,9,185,226,247,78,2,208,47,23,3,7,211,226,59,101,9,185,78,206,83,215,56,84,18,84,136,103,111,27,123,201,70,198,151,130,191,244,227,46,96,6,236,227,104,62,192,173,106,34,48,208,59,69,121,19,175,48,38,20,198,129,244,215,150,13,219,164,9,201,220,121,63,63,21,39,59,79,195,166,229,180,195,190,19,171,6,26,138,133,146,253,226,31,163,176,233,212,155,44,10,176,37,193,40,248,17,81,179,42,156,209,86,200,171,60,186,213,200,45,201,108,184,203,102,54,222,109,215,174,189,34,12,198,225,128,175,36,244,75,175,228,139,48,158,43,225,140,179,202,65,199,128,15,71,15,115,217,156,225,90,156,41,183,108,4,110,2,190,175,160,181,224,125,95,111,123,117,197,92,234,213,160,81,33,53,95,119,123,45,111,231,240,149}, fi={178,49,119,81,157,16,60,254,39,161,194,11,87,67,47,71,19,7,167,252,27,43,91,109,95,39,139,160,203,146,77,87,237,90,98,80,244,29,239,36,232,161,160,231,186,167,180,3,249,220,197,124,134,245,104,26,138,63,209,96,88,12,246,67,251,250,205,178,199,104,130,69,101,95,1,21,143,122,110,54,0,192,51,243,190,95,203,20,166,119,51,215,82,208,31,65,71,73,27,9,39,163,84,252,83,197,170,179,34,168,119,71,39,91,123,37,141,80,228,151,32,110,66,110,66,238,181,98,112,50,76,48,124,210,91,23,233,154,151,228,3,153,248,191,234,45,159,68,54,150,237,60,54,82,14,102,242,61,87,251,152,249,180,217,166,129,132,131,130,141,182,89,65,157,248,81,237,124,250,149,100,138,49,151,146,163,160,39,141,30,12,210,1,93,11,185,138,17,29,109,237,92,226,159,242,225,130,191,204,153,86,44,166,45,27,241,72,52,2,154,53,205,220,145,92,122,214,27,65,87,63,179,14,8,246,5,39,91,121,235,136,41,225,248,105,129,56,226,81,55,239,36,222,201,8,32}, n=4, scale_shift=0 | equivalent within the bounds (pointer parameter 0 is NULL or points to a buffer of 32 elements; pointer parameter 1 is N |
| O2/model1/197 | `kepler/kepler.c:e_series` | O2 | model1 | cbmc | bytes[0:]=00000000000000000000000000000000000000000000100000000000 | differs in return value |

## Proven/bounded equivalent but the provided test FAILS

| Pair | Function | Backend verdicts | Assumptions (cbmc) |
|---|---|---|---|
| O1/model2/140 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | {"proofline": "unsupported", "cbmc": "bounded", "alive2": "inconclusive"} | pointer parameter 0 is NULL or points to a buffer of 32 elements; globals start at their initial values; their final values are compared; pointer-valued globals must be left unchanged by both versions: _pctype; inputs on which the original performs an invalid memory access or division by zero are ex |
| O2/model2/135 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | {"proofline": "unsupported", "cbmc": "bounded", "alive2": "inconclusive"} | pointer parameter 0 is NULL or points to a buffer of 32 elements; globals start at their initial values; their final values are compared; pointer-valued globals must be left unchanged by both versions: _pctype; inputs on which the original performs an invalid memory access or division by zero are ex |
| O1/model1/140 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | {"proofline": "unsupported", "cbmc": "bounded", "alive2": "inconclusive"} | pointer parameter 0 is NULL or points to a buffer of 32 elements; globals start at their initial values; their final values are compared; pointer-valued globals must be left unchanged by both versions: _pctype; inputs on which the original performs an invalid memory access or division by zero are ex |
| O2/model1/135 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | {"proofline": "unsupported", "cbmc": "bounded", "alive2": "inconclusive"} | pointer parameter 0 is NULL or points to a buffer of 32 elements; globals start at their initial values; their final values are compared; pointer-valued globals must be left unchanged by both versions: _pctype; inputs on which the original performs an invalid memory access or division by zero are ex |

## Soundness spot-check: native random differential test on random `proven` pairs (cbmc)

20 pairs drawn with random.Random(0) from the 51 CBMC-proven pairs; 10000 biased random inputs each (25% zero bytes, 10% 0xff, 15% small, 50% uniform), each input in a forked child of one sandboxed process (fresh globals), built with -fwrapv -fsanitize=bounds; inputs on which the original does not return normally are skipped.

| Pair | Function | runs | ok | diff | ptr-global modified | skipped (original did not return) | rewrite failed after original returned | error |
|---|---|---|---|---|---|---|---|---|
| O2/model2/163 | `graph-tests/graph-tests.c:towers_test` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O2/model1/83 | `checkers/functions.c:movable_checker` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O2/model2/317 | `sat-solver/sat-solver.c:solveSAT` | 10000 | 6515 | 0 | 0 | 3485 | 0 |  |
| O0/model2/165 | `graph-tests/graph-tests.c:link_list` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O1/model2/88 | `checkers/functions.c:outside_of_board` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O3/model1/80 | `checkers/functions.c:min` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O3/model1/45 | `bit-kernels/bit-kernels.c:count_bits_parallel` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O2/model2/263 | `pascal/pascal.c:num_digits` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O1/model2/325 | `sat-solver/sat-solver.c:solveSAT` | 10000 | 6515 | 0 | 0 | 3485 | 0 |  |
| O3/model1/5 | `aes/aes.c:gf256_mul2` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O2/model2/82 | `checkers/functions.c:min` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O0/model1/205 | `kepler/kepler.c:j_series` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O1/model2/47 | `bit-kernels/bit-kernels.c:count_bits_parallel` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O2/model1/4 | `aes/aes.c:gf256_mul2` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O3/model2/255 | `pascal/pascal.c:num_digits` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O1/model2/269 | `pascal/pascal.c:num_digits` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O0/model1/204 | `kepler/kepler.c:e_series` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O3/model2/81 | `checkers/functions.c:movable_checker` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O2/model1/44 | `bit-kernels/bit-kernels.c:count_bits_parallel` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |
| O0/model2/204 | `kepler/kepler.c:e_series` | 10000 | 10000 | 0 | 0 | 0 | 0 |  |

## All pairs with a verdict other than unsupported

| Pair | Function | proofline | cbmc | tests | cbmc note / counterexample |
|---|---|---|---|---|---|
| O0/model2/2 | `aes/aes.c:aes_decrypt` | unsupported | inconclusive | pass | timeout  |
| O0/model2/3 | `aes/aes.c:aes_encrypt` | unsupported | inconclusive | pass | timeout  |
| O0/model2/4 | `aes/aes.c:gf256_mul2` | proven | proven | pass |   |
| O0/model2/5 | `aes/aes.c:inv_mix_columns` | unsupported | bounded | pass |   |
| O0/model2/6 | `aes/aes.c:inv_shift_rows` | unsupported | different | fail | differs in pointer outputs s={7, 0, 11, 1, 7, 127, 15, 0, 43, 1, 199, 0, 7, 128, 135, 1, 103, 183, 151, 7, 39, 31, 159, 63, 39, 63, 15, 23, 255, 47, 159, 119} |
| O0/model2/7 | `aes/aes.c:key_expansion` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/8 | `aes/aes.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/9 | `aes/aes.c:mix_columns` | unsupported | bounded | pass |   |
| O0/model2/10 | `aes/aes.c:shift_rows` | unsupported | bounded | pass |   |
| O0/model2/23 | `audio-codec/audio-codec.c:decode` | unsupported | bounded | pass |   |
| O0/model2/24 | `audio-codec/audio-codec.c:encode` | unsupported | bounded | pass |   |
| O0/model2/42 | `bit-kernels/bit-kernels.c:count_bits_kernighan` | bounded | proven | pass |   |
| O0/model2/43 | `bit-kernels/bit-kernels.c:count_bits_naive` | bounded | proven | pass |   |
| O0/model2/44 | `bit-kernels/bit-kernels.c:count_bits_parallel` | proven | proven | pass |   |
| O0/model2/45 | `bit-kernels/bit-kernels.c:init_popcount_table` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/46 | `bit-kernels/bit-kernels.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/49 | `blake2b/blake2b.c:G` | unsupported | different | fail | differs in pointer outputs v={14063360754743680542, 18264092924854915569, 283674016808960, 9251254873216963041}, a=0, b=3, c=1, d=0, x=8390677358504780943, y=11345094683866565120 |
| O0/model2/52 | `blake2b/blake2b.c:test` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/58 | `boyer-moore-search/boyer-moore-search.c:search` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/60 | `bubble-sort/bubble-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/68 | `c-interp/c-interp.c:match` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/76 | `checkers/functions.c:check_move_error_1_to_5` | unsupported | unsupported | pass | parameter type not modelled: unsigned char (*)[8]  |
| O0/model2/83 | `checkers/functions.c:min` | proven | proven | pass |   |
| O0/model2/86 | `checkers/functions.c:print_error_message` | unsupported | bounded | pass |   |
| O0/model2/88 | `cipher/cipher.c:decipher` | unsupported | different | fail | differs in pointer outputs in={1192537587, 231198608, 3204908927, 1600063239, 4148627239, 401018799, 128915327, 130483999, 386336519, 131012359, 2145877839, 934760439, 4280780783, 122621847, 254799623, 665827207, 3078031151, 386336655, 118466311, 2542231303, 3475441471, 3339126599, 3344912191, 3880242991, 117901095, 122672903, 2936473519, 2538542863, 663176983, 1732708231, 1191646983, 120031111}, out={0, 0, 2808555271, 1191651079, 3753363207, 1475301263, 118958071, 1191651263, 2802272007, 531103679, 1339526959, 4289664935, 395792271, 1194266383, 1191663583, 3757047631, 127893439, 2938625799, 925345703, 2807498551, 1460141831, 258445071, 117901103, 3214345991, 4015478687, 133105415, 2265392903, 117942215, 128411399, 2265386967, 1728513887, 118980359}, key={16906497, 16857345, 1094224173, 553738525, 2414845863, 121046791, 659003231, 126338911, 117901071, 127373063, 524773207, 654772055, 264195863, 117937927, 122111783, 1470584583, 2534874911, 1326389207, 120540943, 2134314823, 117907319, 117948231, 1192173543, 3352291215, 2399604551, 129457927, 3473344439, 1334282215, 4152868863, 3339145151, 252118791, 118960119} |
| O0/model2/93 | `congrad/congrad.c:cg_dot` | unsupported | inconclusive | pass | timeout  |
| O0/model2/96 | `congrad/congrad.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/97 | `connect4-minimax/connect4-minimax.c:board_full` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model2/98 | `connect4-minimax/connect4-minimax.c:check_win` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/99 | `connect4-minimax/connect4-minimax.c:evaluate_window` | unsupported | bounded | pass |   |
| O0/model2/100 | `connect4-minimax/connect4-minimax.c:get_next_open_row` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/102 | `connect4-minimax/connect4-minimax.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/103 | `connect4-minimax/connect4-minimax.c:make_move` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O0/model2/104 | `connect4-minimax/connect4-minimax.c:minimax` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O0/model2/105 | `connect4-minimax/connect4-minimax.c:play_game` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/106 | `connect4-minimax/connect4-minimax.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/107 | `connect4-minimax/connect4-minimax.c:score_position` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/108 | `connect4-minimax/connect4-minimax.c:terminal_score` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O0/model2/109 | `connect4-minimax/connect4-minimax.c:undo_move` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/110 | `convex-hull/convex-hull.c:comparePoints` | unsupported | unsupported | pass | parameter type not modelled: Point  |
| O0/model2/112 | `convex-hull/convex-hull.c:orientation` | unsupported | unsupported | fail | parameter type not modelled: Point  |
| O0/model2/113 | `convex-hull/convex-hull.c:sortPoints` | unsupported | inconclusive | pass | timeout  |
| O0/model2/119 | `distinctness/distinctness.c:isDistinct` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/120 | `distinctness/distinctness.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/123 | `fft-int/fft-int.c:fix_loud` | unsupported | bounded | pass |   |
| O0/model2/126 | `flood-fill/flood-fill.c:printMatrix` | unsupported | unsupported | pass | parameter type not modelled: char (*)[10]  |
| O0/model2/127 | `frac-calc/frac-calc.c:avaliatokens` | unsupported | unsupported | pass | parameter type not modelled: char **  |
| O0/model2/128 | `frac-calc/frac-calc.c:calcula` | unsupported | inconclusive | pass | timeout  |
| O0/model2/130 | `frac-calc/frac-calc.c:divtokens` | unsupported | inconclusive | pass | timeout  |
| O0/model2/132 | `frac-calc/frac-calc.c:help` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/134 | `frac-calc/frac-calc.c:misto` | unsupported | bounded | pass |   |
| O0/model2/135 | `frac-calc/frac-calc.c:print` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/136 | `frac-calc/frac-calc.c:simplifica` | unsupported | inconclusive | pass | timeout  |
| O0/model2/138 | `fuzzy-match/fuzzy-match.c:fuzzy_match` | unsupported | inconclusive | pass | timeout  |
| O0/model2/139 | `fuzzy-match/fuzzy-match.c:fuzzy_match_recurse` | unsupported | inconclusive | pass | timeout  |
| O0/model2/141 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | unsupported | bounded | pass |   |
| O0/model2/143 | `fy-shuffle/fy-shuffle.c:print` | unsupported | bounded | pass |   |
| O0/model2/146 | `gcd-list/gcd-list.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/150 | `grad-descent/grad-descent.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/151 | `graph-tests/graph-tests.c:DFS_test` | unsupported | inconclusive | pass | a pointer-valued global is modified (not comparable across versions)  |
| O0/model2/155 | `graph-tests/graph-tests.c:bfs_test` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model2/165 | `graph-tests/graph-tests.c:link_list` | unsupported | proven | pass |   |
| O0/model2/166 | `graph-tests/graph-tests.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/169 | `graph-tests/graph-tests.c:towers` | unsupported | bounded | pass |   |
| O0/model2/180 | `huff-encode/huff-encode.c:encodeString` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/184 | `huff-encode/huff-encode.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/356 | `uniquify/uniquify.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/367 | `weekday/weekday.c:main` | unsupported | unsupported | pass | parameter type not modelled: char **  |
| O3/model2/2 | `aes/aes.c:add_round_key` | unsupported | bounded | pass |   |
| O3/model2/3 | `aes/aes.c:aes_decrypt` | unsupported | different | fail | differs in pointer outputs data={104, 160, 25, 159, 60, 114, 174, 216, 61, 216, 190, 125, 109, 130, 107, 98, 95, 95, 127, 103, 55, 15, 7, 119, 71, 7, 207, 7, 135, 135, 7, 71}, key={218, 199, 89, 118, 116, 70, 119, 219, 145, 78, 235, 108, 94, 252, 188, 12, 167, 55, 39, 71, 135, 23, 191, 71, 7, 71, 135, 39, 135, 7, 15, 7} |
| O3/model2/4 | `aes/aes.c:aes_encrypt` | unsupported | different | fail | differs in pointer outputs data={171, 242, 3, 19, 112, 214, 177, 71, 36, 115, 188, 219, 141, 47, 180, 187, 239, 255, 103, 7, 143, 71, 7, 15, 255, 31, 7, 15, 215, 31, 207, 55}, key={116, 37, 49, 216, 53, 96, 98, 22, 126, 217, 85, 203, 37, 225, 196, 206, 95, 7, 223, 175, 7, 159, 255, 15, 79, 255, 7, 23, 255, 47, 31, 79} |
| O3/model2/5 | `aes/aes.c:gf256_mul2` | proven | proven | pass |   |
| O3/model2/6 | `aes/aes.c:inv_mix_columns` | unsupported | different | fail | differs in pointer outputs s={181, 201, 149, 241, 183, 9, 201, 93, 27, 91, 91, 19, 224, 181, 192, 214, 119, 15, 39, 127, 7, 127, 31, 31, 15, 63, 55, 143, 79, 15, 7, 7} |
| O3/model2/7 | `aes/aes.c:inv_shift_rows` | unsupported | different | fail | differs in pointer outputs s={15, 0, 0, 1, 7, 129, 1, 2, 111, 128, 0, 253, 159, 0, 0, 0, 15, 31, 215, 71, 7, 7, 7, 143, 175, 15, 167, 7, 231, 119, 183, 71} |
| O3/model2/8 | `aes/aes.c:inv_sub_bytes` | unsupported | bounded | pass |   |
| O3/model2/9 | `aes/aes.c:key_expansion` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/10 | `aes/aes.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/11 | `aes/aes.c:mix_columns` | unsupported | different | fail | differs in pointer outputs s={20, 245, 190, 60, 214, 155, 1, 66, 142, 133, 81, 88, 38, 191, 0, 106, 7, 135, 7, 23, 7, 79, 175, 7, 15, 167, 39, 175, 39, 15, 111, 39} |
| O3/model2/12 | `aes/aes.c:shift_rows` | unsupported | different | fail | differs in pointer outputs s={127, 1, 1, 3, 143, 2, 1, 2, 15, 254, 0, 1, 47, 0, 0, 0, 183, 199, 151, 159, 159, 15, 143, 7, 23, 15, 167, 23, 255, 7, 7, 55} |
| O3/model2/26 | `audio-codec/audio-codec.c:decode` | unsupported | different | fail | differs in pointer outputs out={0, 0, 0, 22226}, in={64, 164, 1, 1}, len=3 |
| O3/model2/45 | `bit-kernels/bit-kernels.c:count_bits_parallel` | proven | proven | pass |   |
| O3/model2/46 | `bit-kernels/bit-kernels.c:init_popcount_table` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/49 | `blake2b/blake2b.c:blake2b` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/57 | `boyer-moore-search/boyer-moore-search.c:search` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/59 | `bubble-sort/bubble-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/60 | `bubble-sort/bubble-sort.c:print_data` | unsupported | inconclusive | pass | timeout  |
| O3/model2/68 | `c-interp/c-interp.c:match` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/74 | `checkers/functions.c:check_move_error_1_to_5` | unsupported | unsupported | pass | parameter type not modelled: unsigned char (*)[8]  |
| O3/model2/80 | `checkers/functions.c:min` | proven | proven | pass |   |
| O3/model2/81 | `checkers/functions.c:movable_checker` | proven | proven | pass |   |
| O3/model2/83 | `checkers/functions.c:print_error_message` | unsupported | bounded | pass |   |
| O3/model2/85 | `cipher/cipher.c:decipher` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/89 | `connect4-minimax/connect4-minimax.c:board_full` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O3/model2/90 | `connect4-minimax/connect4-minimax.c:evaluate_window` | unsupported | different | fail | differs in return value window={1, 1, 1, -486419520}, player=16842752 |
| O3/model2/91 | `connect4-minimax/connect4-minimax.c:get_next_open_row` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/93 | `connect4-minimax/connect4-minimax.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/94 | `connect4-minimax/connect4-minimax.c:make_move` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/95 | `connect4-minimax/connect4-minimax.c:minimax` | unsupported | unsupported | fail | parameter type not modelled: int (*)[7]  |
| O3/model2/96 | `connect4-minimax/connect4-minimax.c:play_game` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/97 | `connect4-minimax/connect4-minimax.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/98 | `connect4-minimax/connect4-minimax.c:terminal_score` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O3/model2/99 | `connect4-minimax/connect4-minimax.c:undo_move` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O3/model2/100 | `convex-hull/convex-hull.c:comparePoints` | unsupported | unsupported | fail | parameter type not modelled: Point  |
| O3/model2/102 | `convex-hull/convex-hull.c:orientation` | unsupported | unsupported | fail | parameter type not modelled: Point  |
| O3/model2/109 | `distinctness/distinctness.c:isDistinct` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/110 | `distinctness/distinctness.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/116 | `flood-fill/flood-fill.c:printMatrix` | unsupported | unsupported | pass | parameter type not modelled: char (*)[10]  |
| O3/model2/117 | `frac-calc/frac-calc.c:avaliatokens` | unsupported | unsupported | fail | parameter type not modelled: char **  |
| O3/model2/119 | `frac-calc/frac-calc.c:divtokens` | unsupported | inconclusive | fail | timeout  |
| O3/model2/121 | `frac-calc/frac-calc.c:help` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/123 | `frac-calc/frac-calc.c:misto` | unsupported | different | fail | equivalent within the bounds (pointer parameter 1 is NULL or points to a buffer of 4 elements; globa mist=0, frac={176,155,208,229,178,61,113,183,142,113,133,212,67,187,158,77,115,103,11,91,249,218,177,130,217,76,174,107,135,212,123,105,183,210,103,85,251,148,123,65,137,254,99,81,121,239,76,142,55,71,1,221,14,190,107,223,168,153,48,116,66,158,157,196,77,187,24,148,241,42,220,19,201,92,202,93,137,114,50,72,26,128,253,194,43,245,166,23,197,78,118,62,120,72,68,86,192,153,112,240,93,9,247,168,215,86,22,232,177,138,209,246,197,20,0,56,96,90,52,0,62,176,221,190,147,146,89,165,158,249,194,237,154,25,241,130,195,2,124,144,59,239,26,28,118,38,218,69,39,117,29,139,42,248,87,243,10,112,202,135,0,52,102,72,198,171,38,116,8,38,208,55,83,69,255,22,130,101,79,25,213,236,91,23,93,73,31,143,228,83,187,226,119,19,149,212,61,161,32,56,10,154,121,57,221,218,153,144,167,94,32,166,199,178,103,205,198,129,22,222,229,170,103,97,155,178,75,189,94,84,230,169,204,135,12,54,234,127,19,129,130,113,199,150,97,9,13,11,239,40,96,172,59,207,46,104}, i=3 |
| O3/model2/124 | `frac-calc/frac-calc.c:print` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/125 | `frac-calc/frac-calc.c:simplifica` | unsupported | different | fail | differs in pointer outputs r={1106051114, 251671553, 1074528545, 0, -1962934272, 252649327, -1616065, 791611215, 253187919, 803149599, 118451975, 117913423, 923740015, -1885397081, 2133266223, -949491937, 252131183, -1357969657, -1761114337, 1326386959, -947972121, 119478039, 654776071, 1873741615, 121595663, 118433543, -1486356721, -945879281, 1603254151, -1089007849, 1328492295, 117903111} |
| O3/model2/126 | `fuzzy-match/fuzzy-match.c:fuzzy_match` | unsupported | inconclusive | fail | timeout  |
| O3/model2/129 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | unsupported | bounded | pass |   |
| O3/model2/131 | `fy-shuffle/fy-shuffle.c:print` | unsupported | bounded | pass |   |
| O3/model2/133 | `gcd-list/gcd-list.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/137 | `grad-descent/grad-descent.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/153 | `graph-tests/graph-tests.c:main` | unsupported | inconclusive | build-fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/156 | `graph-tests/graph-tests.c:towers` | unsupported | different | pass | differs in return value num=6, frompeg=0, topeg=0, auxpeg=0 |
| O3/model2/167 | `huff-encode/huff-encode.c:encodeString` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/170 | `huff-encode/huff-encode.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/173 | `idct-alg/idct-alg.c:idct_2d` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/174 | `idct-alg/idct-alg.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O3/model2/175 | `idct-alg/idct-alg.c:print_matrix` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/177 | `indirect-test/indirect-test.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/184 | `kadane/kadane.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/185 | `kepler/kepler.c:J` | unsupported | inconclusive | pass | timeout  |
| O3/model2/187 | `kepler/kepler.c:binary` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O3/model2/189 | `kepler/kepler.c:j_series` | unsupported | proven | pass |   |
| O3/model2/192 | `knapsack/knapsack.c:knapSack` | unsupported | unsupported | pass | parameter type not modelled: int (*)[251]  |
| O3/model2/193 | `knapsack/knapsack.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/195 | `knights-tour/knights-tour.c:printSolution` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/196 | `knights-tour/knights-tour.c:solveKT` | unsupported | inconclusive | build-fail | timeout  |
| O3/model2/208 | `life/life.c:getUpRight` | unsupported | different | pass | differs in return value x=2147483647, y=0 |
| O3/model2/210 | `life/life.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/212 | `longdiv/longdiv.c:cut_off` | unsupported | unsupported | pass | return type not modelled: char *  |
| O3/model2/213 | `longdiv/longdiv.c:isgte` | unsupported | inconclusive | fail | native difference (differs in return value), but its validity under C semantics was not established: A={64, 54, -84, -85, 56, 0, -73, 38, 62, -89, -86, -10, -10, 8, -13, 48, -122, -90, 57, -74, 0, 0, 8, 116, 0, 0, 26, 1, -128, 26, -128, -128}, B={32, 56, 0, 1, -128, 0, 0, 2, 0, 1, 0, 52, 115, 0, -121, 16, 0, 39, 51, 115, 19, 8, -76, 1, 64, 66, 41, 16, -126, 64, -40, -62} |
| O3/model2/215 | `longdiv/longdiv.c:sbc` | unsupported | unsupported | fail | return type not modelled: char *  |
| O3/model2/216 | `longdiv/longdiv.c:splice` | unsupported | unsupported | pass | return type not modelled: char *  |
| O3/model2/218 | `longdiv/longdiv.c:times_digit` | unsupported | unsupported | pass | return type not modelled: char *  |
| O3/model2/219 | `lu-decomp/lu-decomp.c:lu_decomposition` | unsupported | unsupported | fail | parameter type not modelled: double (*)[5]  |
| O3/model2/220 | `lu-decomp/lu-decomp.c:main` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O3/model2/222 | `lz-compress/lz-compress.c:lz77_decompress` | unsupported | inconclusive | fail | timeout  |
| O3/model2/224 | `mandelbrot/mandelbrot.c:main` | unsupported | unsupported | fail | signatures differ (return int vs void)  |
| O3/model2/227 | `mersenne/mersenne.c:genrand` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/228 | `mersenne/mersenne.c:lsgenrand` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O3/model2/229 | `mersenne/mersenne.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/230 | `mersenne/mersenne.c:sgenrand` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/235 | `minspan/minspan.c:initializeData` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/236 | `minspan/minspan.c:main` | unsupported | inconclusive | pass | out of memory (3 GB limit)  |
| O3/model2/237 | `minspan/minspan.c:minSpanTree` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O3/model2/238 | `minspan/minspan.c:minVal` | unsupported | bounded | pass |   |
| O3/model2/240 | `murmur-hash/murmur-hash.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/241 | `murmur-hash/murmur-hash.c:murmurhash` | unsupported | different | fail | differs in return value key={9, 64, -121, -84}, len=4, seed=2051426227 |
| O3/model2/242 | `n-queens/n-queens.c:is_safe` | unsupported | bounded | pass |   |
| O3/model2/252 | `parrondo/parrondo.c:main` | unsupported | unsupported | fail | signatures differ (return int vs void)  |
| O3/model2/253 | `parrondo/parrondo.c:play_c` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/255 | `pascal/pascal.c:num_digits` | bounded | proven | pass |   |
| O3/model2/256 | `pascal/pascal.c:print_centered` | unsupported | inconclusive | pass | timeout  |
| O3/model2/259 | `primal-test/primal-test.c:miller_rabin_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O3/model2/260 | `primal-test/primal-test.c:split_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O3/model2/266 | `qsort-demo/qsort-demo.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O3/model2/270 | `qsort-demo/qsort-demo.c:sort_cstrings_example` | unsupported | inconclusive | fail | timeout  |
| O3/model2/273 | `qsort-test/qsort-test.c:is_sorted` | unsupported | bounded | pass |   |
| O3/model2/283 | `rabinkarp-search/rabinkarp-search.c:search` | unsupported | different | pass | the rewrite crashes natively on an input the original handles (pl_n_search.pointer_dereference.19) txt=NULL, n=-2146369536, pat={-128, -64, 127, -127}, m=-2146369536, ret={0, 0, 0, 4} |
| O3/model2/284 | `rand-test/rand-test.c:bad_rand` | inconclusive | different | fail | differs in return value  |
| O3/model2/285 | `rand-test/rand-test.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/297 | `rho-factor/rho-factor.c:factor_worker` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/303 | `rsa-cipher/rsa-cipher.c:print_hex_int128` | unsupported | different | fail | differs in globals bytes[0:]=00000000000000000000000000000000 |
| O3/model2/305 | `sat-solver/sat-solver.c:main` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O3/model2/306 | `sat-solver/sat-solver.c:printAssignment` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/309 | `shortest-path/shortest-path.c:floydWarshall` | unsupported | unsupported | fail | parameter type not modelled: int (*)[8]  |
| O3/model2/310 | `shortest-path/shortest-path.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/316 | `spirograph/spirograph.c:test` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/317 | `sudoku-solver/sudoku-solver.c:isSafe` | unsupported | inconclusive | pass | CBMC counterexample not reproduced natively row=0, col=-5, num=8 |
| O3/model2/318 | `sudoku-solver/sudoku-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O3/model2/319 | `sudoku-solver/sudoku-solver.c:printBoard` | unsupported | inconclusive | fail | timeout  |
| O3/model2/321 | `tetris-sim/tetris-sim.c:aggregate_height` | unsupported | bounded | pass |   |
| O3/model2/323 | `tetris-sim/tetris-sim.c:bumpiness` | unsupported | bounded | pass |   |
| O3/model2/325 | `tetris-sim/tetris-sim.c:clear_lines` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/326 | `tetris-sim/tetris-sim.c:count_holes` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/327 | `tetris-sim/tetris-sim.c:evaluate_board` | unsupported | unsupported | fail | parameter type not modelled: int (*)[10]  |
| O3/model2/328 | `tetris-sim/tetris-sim.c:get_column_heights` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O3/model2/331 | `tetris-sim/tetris-sim.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model2/333 | `tiny-NN/tiny-NN.c:fillArrayRand` | unsupported | bounded | pass |   |
| O3/model2/344 | `totient/totient.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/345 | `totient/totient.c:phi` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O3/model2/347 | `uniquify/uniquify.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model2/356 | `verlet/verlet.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/188 | `idct-alg/idct-alg.c:idct_2d` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/189 | `idct-alg/idct-alg.c:main` | unsupported | inconclusive | pass | timeout  |
| O0/model2/190 | `idct-alg/idct-alg.c:print_matrix` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/192 | `indirect-test/indirect-test.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/200 | `kadane/kadane.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/201 | `kepler/kepler.c:J` | unsupported | inconclusive | pass | the versions differ only on an input where the original has undefined behaviour (signed integer over n=-2147483648, bytes[4:]=0000004000400290 |
| O0/model2/203 | `kepler/kepler.c:binary` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model2/204 | `kepler/kepler.c:e_series` | unsupported | proven | pass |   |
| O0/model2/205 | `kepler/kepler.c:j_series` | unsupported | proven | pass |   |
| O0/model2/208 | `knapsack/knapsack.c:knapSack` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/209 | `knapsack/knapsack.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/211 | `knights-tour/knights-tour.c:printSolution` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/212 | `knights-tour/knights-tour.c:solveKT` | unsupported | inconclusive | pass | timeout  |
| O0/model2/213 | `knights-tour/knights-tour.c:solveKTUtil` | unsupported | unsupported | pass | parameter type not modelled: int (*)[5]  |
| O0/model2/224 | `life/life.c:getUpRight` | unsupported | different | pass | differs in return value x=2147483647, y=0 |
| O0/model2/226 | `life/life.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/228 | `longdiv/longdiv.c:cut_off` | unsupported | unsupported | pass | return type not modelled: char *  |
| O0/model2/229 | `longdiv/longdiv.c:isgte` | unsupported | bounded | pass |   |
| O0/model2/231 | `longdiv/longdiv.c:sbc` | unsupported | unsupported | pass | return type not modelled: char *  |
| O0/model2/232 | `longdiv/longdiv.c:splice` | unsupported | unsupported | pass | return type not modelled: char *  |
| O0/model2/235 | `lu-decomp/lu-decomp.c:lu_decomposition` | unsupported | unsupported | pass | parameter type not modelled: double (*)[5]  |
| O0/model2/236 | `lu-decomp/lu-decomp.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model2/238 | `lz-compress/lz-compress.c:lz77_decompress` | unsupported | inconclusive | pass | timeout  |
| O0/model2/240 | `mandelbrot/mandelbrot.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/244 | `mersenne/mersenne.c:genrand` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/245 | `mersenne/mersenne.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/246 | `mersenne/mersenne.c:sgenrand` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/251 | `minspan/minspan.c:initializeData` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model2/252 | `minspan/minspan.c:main` | unsupported | inconclusive | pass | out of memory (3 GB limit)  |
| O0/model2/253 | `minspan/minspan.c:minSpanTree` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model2/254 | `minspan/minspan.c:minVal` | unsupported | bounded | pass |   |
| O0/model2/256 | `murmur-hash/murmur-hash.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/258 | `n-queens/n-queens.c:is_safe` | unsupported | inconclusive | pass | timeout  |
| O0/model2/263 | `nr-solver/nr-solver.c:rn_solver` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model2/268 | `parrondo/parrondo.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/269 | `parrondo/parrondo.c:play_c` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/271 | `pascal/pascal.c:num_digits` | bounded | proven | pass |   |
| O0/model2/272 | `pascal/pascal.c:print_centered` | unsupported | inconclusive | pass | timeout  |
| O0/model2/275 | `primal-test/primal-test.c:miller_rabin_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O0/model2/277 | `priority-queue/priority-queue.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/281 | `priority-queue/priority-queue.c:push` | unsupported | unsupported | pass | parameter type not modelled: struct node **  |
| O0/model2/282 | `qsort-demo/qsort-demo.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model2/285 | `qsort-demo/qsort-demo.c:sort_integers_example` | unsupported | inconclusive | pass | timeout  |
| O0/model2/287 | `qsort-test/qsort-test.c:is_sorted` | unsupported | bounded | pass |   |
| O0/model2/288 | `qsort-test/qsort-test.c:is_sorted_string_array` | unsupported | unsupported | pass | parameter type not modelled: const char **  |
| O0/model2/295 | `rabinkarp-search/rabinkarp-search.c:search` | unsupported | different | fail | differs in pointer outputs txt={-128, 0, 0, 65}, n=4, pat={0, 65, 32, 73}, m=2, ret={1, 1, 1, -1599078399} |
| O0/model2/296 | `rand-test/rand-test.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/311 | `rho-factor/rho-factor.c:factor` | unsupported | unsupported | fail | return type not modelled: unsigned long *  |
| O0/model2/312 | `rho-factor/rho-factor.c:factor_worker` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/313 | `rho-factor/rho-factor.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/314 | `rho-factor/rho-factor.c:multiplication_modulo` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model2/316 | `rle-compress/rle-compress.c:test` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/317 | `rsa-cipher/rsa-cipher.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/318 | `rsa-cipher/rsa-cipher.c:mod_inverse` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/319 | `rsa-cipher/rsa-cipher.c:mod_pow` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/320 | `rsa-cipher/rsa-cipher.c:print_hex_int128` | unsupported | different | fail | differs in globals bytes[0:]=00000000000000000000000000000000 |
| O0/model2/322 | `sat-solver/sat-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model2/323 | `sat-solver/sat-solver.c:printAssignment` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/324 | `sat-solver/sat-solver.c:printFormula` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O0/model2/325 | `sat-solver/sat-solver.c:solveSAT` | unsupported | proven | pass |   |
| O0/model2/326 | `shortest-path/shortest-path.c:floydWarshall` | unsupported | unsupported | pass | parameter type not modelled: int (*)[8]  |
| O0/model2/327 | `shortest-path/shortest-path.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/328 | `shortest-path/shortest-path.c:printSolution` | unsupported | unsupported | pass | parameter type not modelled: int (*)[8]  |
| O0/model2/330 | `sieve/sieve.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/334 | `spirograph/spirograph.c:test` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/336 | `sudoku-solver/sudoku-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model2/337 | `sudoku-solver/sudoku-solver.c:printBoard` | unsupported | inconclusive | pass | timeout  |
| O0/model2/339 | `tetris-sim/tetris-sim.c:aggregate_height` | unsupported | bounded | pass |   |
| O0/model2/341 | `tetris-sim/tetris-sim.c:bumpiness` | unsupported | bounded | pass |   |
| O0/model2/343 | `tetris-sim/tetris-sim.c:clear_lines` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/344 | `tetris-sim/tetris-sim.c:count_holes` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/345 | `tetris-sim/tetris-sim.c:evaluate_board` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O0/model2/346 | `tetris-sim/tetris-sim.c:get_column_heights` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model2/349 | `tetris-sim/tetris-sim.c:print_board` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O0/model2/352 | `tiny-NN/tiny-NN.c:train` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/357 | `topo-sort/topo-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/360 | `totient/totient.c:main` | unsupported | unsupported | pass | signatures differ (return int vs void)  |
| O0/model2/362 | `totient/totient.c:phi` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model2/363 | `totient/totient.c:phiphi` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model2/367 | `uniquify/uniquify.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/368 | `vectors-3d/vectors-3d.c:get_angle` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model2/376 | `verlet/verlet.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model2/381 | `weekday/weekday.c:main` | unsupported | unsupported | pass | parameter type not modelled: char **  |
| O1/model2/2 | `aes/aes.c:aes_decrypt` | unsupported | inconclusive | pass | timeout  |
| O1/model2/3 | `aes/aes.c:aes_encrypt` | unsupported | inconclusive | fail | timeout  |
| O1/model2/4 | `aes/aes.c:inv_mix_columns` | unsupported | different | fail | differs in pointer outputs s={104, 228, 92, 20, 247, 251, 149, 246, 107, 20, 214, 225, 13, 160, 244, 193, 23, 223, 255, 7, 95, 31, 23, 23, 71, 143, 7, 15, 7, 31, 15, 31} |
| O1/model2/5 | `aes/aes.c:inv_shift_rows` | unsupported | different | fail | differs in pointer outputs s={7, 0, 11, 1, 7, 127, 15, 0, 43, 1, 199, 0, 7, 128, 135, 1, 103, 183, 151, 7, 39, 31, 159, 63, 39, 63, 15, 23, 255, 47, 159, 119} |
| O1/model2/6 | `aes/aes.c:inv_sub_bytes` | unsupported | bounded | pass |   |
| O1/model2/7 | `aes/aes.c:key_expansion` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/8 | `aes/aes.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/9 | `aes/aes.c:mix_columns` | unsupported | different | fail | differs in pointer outputs s={128, 40, 136, 1, 113, 40, 18, 20, 97, 80, 142, 254, 11, 40, 151, 248, 15, 15, 7, 7, 23, 31, 71, 7, 31, 7, 7, 39, 15, 15, 7, 79} |
| O1/model2/10 | `aes/aes.c:shift_rows` | unsupported | bounded | pass |   |
| O1/model2/24 | `audio-codec/audio-codec.c:decode` | unsupported | different | fail | differs in pointer outputs out={0, 2388, -32540, 16}, in={25, 2, 240, 188}, len=1 |
| O1/model2/45 | `bit-kernels/bit-kernels.c:count_bits_kernighan` | bounded | proven | pass |   |
| O1/model2/46 | `bit-kernels/bit-kernels.c:count_bits_naive` | bounded | proven | pass |   |
| O1/model2/47 | `bit-kernels/bit-kernels.c:count_bits_parallel` | proven | proven | pass |   |
| O1/model2/48 | `bit-kernels/bit-kernels.c:init_popcount_table` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/49 | `bit-kernels/bit-kernels.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/51 | `blake2b/blake2b.c:G` | unsupported | different | fail | differs in pointer outputs v={72348964619354113, 18380970785211748941, 5242035497545833293, 15463524639067402635}, a=2, b=1, c=2, d=3, x=5319982578884113627, y=1137269544107270143 |
| O1/model2/54 | `blake2b/blake2b.c:test` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/61 | `boyer-moore-search/boyer-moore-search.c:search` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/63 | `bubble-sort/bubble-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/64 | `bubble-sort/bubble-sort.c:print_data` | unsupported | inconclusive | pass | timeout  |
| O1/model2/72 | `c-interp/c-interp.c:match` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/77 | `checkers/functions.c:board_cost` | unsupported | unsupported | pass | parameter type not modelled: unsigned char (*)[8]  |
| O1/model2/85 | `checkers/functions.c:min` | proven | proven | pass |   |
| O1/model2/86 | `checkers/functions.c:movable_checker` | proven | proven | pass |   |
| O1/model2/88 | `checkers/functions.c:outside_of_board` | unsupported | proven | pass |   |
| O1/model2/90 | `checkers/functions.c:print_error_message` | unsupported | inconclusive | pass | native difference (differs in globals), but its validity under C semantics was not established: sema error_code=3 |
| O1/model2/92 | `cipher/cipher.c:decipher` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/97 | `connect4-minimax/connect4-minimax.c:board_full` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O1/model2/98 | `connect4-minimax/connect4-minimax.c:check_win` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O1/model2/99 | `connect4-minimax/connect4-minimax.c:evaluate_window` | unsupported | bounded | pass |   |
| O1/model2/100 | `connect4-minimax/connect4-minimax.c:get_next_open_row` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/102 | `connect4-minimax/connect4-minimax.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/103 | `connect4-minimax/connect4-minimax.c:make_move` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/104 | `connect4-minimax/connect4-minimax.c:minimax` | unsupported | unsupported | fail | parameter type not modelled: int (*)[7]  |
| O1/model2/105 | `connect4-minimax/connect4-minimax.c:play_game` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/107 | `connect4-minimax/connect4-minimax.c:score_position` | unsupported | unsupported | fail | parameter type not modelled: int (*)[7]  |
| O1/model2/108 | `connect4-minimax/connect4-minimax.c:terminal_score` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O1/model2/109 | `connect4-minimax/connect4-minimax.c:undo_move` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O1/model2/110 | `convex-hull/convex-hull.c:comparePoints` | unsupported | unsupported | pass | parameter type not modelled: Point  |
| O1/model2/112 | `convex-hull/convex-hull.c:orientation` | unsupported | unsupported | fail | parameter type not modelled: Point  |
| O1/model2/113 | `convex-hull/convex-hull.c:sortPoints` | unsupported | inconclusive | pass | timeout  |
| O1/model2/119 | `distinctness/distinctness.c:isDistinct` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/120 | `distinctness/distinctness.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/123 | `fft-int/fft-int.c:fix_loud` | unsupported | bounded | pass |   |
| O1/model2/126 | `flood-fill/flood-fill.c:printMatrix` | unsupported | unsupported | pass | parameter type not modelled: char (*)[10]  |
| O1/model2/127 | `frac-calc/frac-calc.c:avaliatokens` | unsupported | unsupported | fail | parameter type not modelled: char **  |
| O1/model2/128 | `frac-calc/frac-calc.c:calcula` | unsupported | inconclusive | pass | timeout  |
| O1/model2/130 | `frac-calc/frac-calc.c:divtokens` | unsupported | inconclusive | fail | timeout  |
| O1/model2/132 | `frac-calc/frac-calc.c:help` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/134 | `frac-calc/frac-calc.c:misto` | unsupported | bounded | pass |   |
| O1/model2/135 | `frac-calc/frac-calc.c:print` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/136 | `frac-calc/frac-calc.c:simplifica` | unsupported | inconclusive | pass | timeout  |
| O1/model2/137 | `fuzzy-match/fuzzy-match.c:fuzzy_match` | unsupported | inconclusive | fail | timeout  |
| O1/model2/140 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | unsupported | bounded | fail |   |
| O1/model2/142 | `fy-shuffle/fy-shuffle.c:print` | unsupported | bounded | pass |   |
| O1/model2/144 | `gcd-list/gcd-list.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/148 | `grad-descent/grad-descent.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/149 | `graph-tests/graph-tests.c:DFS_test` | unsupported | different | pass | differs in globals  |
| O1/model2/153 | `graph-tests/graph-tests.c:bfs_test` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/163 | `graph-tests/graph-tests.c:link_list` | unsupported | proven | pass |   |
| O1/model2/164 | `graph-tests/graph-tests.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/167 | `graph-tests/graph-tests.c:towers` | unsupported | bounded | pass |   |
| O1/model2/179 | `huff-encode/huff-encode.c:encodeString` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/186 | `idct-alg/idct-alg.c:idct_2d` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/187 | `idct-alg/idct-alg.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/188 | `idct-alg/idct-alg.c:print_matrix` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/190 | `indirect-test/indirect-test.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/198 | `kadane/kadane.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/199 | `kepler/kepler.c:J` | unsupported | inconclusive | pass | timeout  |
| O1/model2/201 | `kepler/kepler.c:binary` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O1/model2/202 | `kepler/kepler.c:e_series` | unsupported | different | pass | differs in return value bytes[0:]=00000000000000000000000000000000000000000000100000000000 |
| O1/model2/206 | `knapsack/knapsack.c:knapSack` | unsupported | unsupported | pass | parameter type not modelled: int (*)[251]  |
| O1/model2/207 | `knapsack/knapsack.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/209 | `knights-tour/knights-tour.c:printSolution` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/210 | `knights-tour/knights-tour.c:solveKT` | unsupported | inconclusive | pass | timeout  |
| O1/model2/211 | `knights-tour/knights-tour.c:solveKTUtil` | unsupported | unsupported | pass | parameter type not modelled: int (*)[5]  |
| O1/model2/222 | `life/life.c:getUpRight` | unsupported | different | pass | differs in return value x=2147483647, y=0 |
| O1/model2/224 | `life/life.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/226 | `longdiv/longdiv.c:cut_off` | unsupported | unsupported | pass | return type not modelled: char *  |
| O1/model2/227 | `longdiv/longdiv.c:isgte` | unsupported | bounded | pass |   |
| O1/model2/229 | `longdiv/longdiv.c:sbc` | unsupported | unsupported | fail | return type not modelled: char *  |
| O1/model2/230 | `longdiv/longdiv.c:splice` | unsupported | unsupported | pass | return type not modelled: char *  |
| O1/model2/232 | `longdiv/longdiv.c:times_digit` | unsupported | unsupported | pass | return type not modelled: char *  |
| O1/model2/233 | `lu-decomp/lu-decomp.c:lu_decomposition` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/234 | `lu-decomp/lu-decomp.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/236 | `lz-compress/lz-compress.c:lz77_decompress` | unsupported | inconclusive | fail | timeout  |
| O1/model2/238 | `mandelbrot/mandelbrot.c:main` | unsupported | unsupported | pass | signatures differ (return int vs void)  |
| O1/model2/242 | `mersenne/mersenne.c:genrand` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/243 | `mersenne/mersenne.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/244 | `mersenne/mersenne.c:sgenrand` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/249 | `minspan/minspan.c:initializeData` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/250 | `minspan/minspan.c:main` | unsupported | inconclusive | pass | out of memory (3 GB limit)  |
| O1/model2/251 | `minspan/minspan.c:minSpanTree` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/252 | `minspan/minspan.c:minVal` | unsupported | bounded | pass |   |
| O1/model2/254 | `murmur-hash/murmur-hash.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/255 | `murmur-hash/murmur-hash.c:murmurhash` | unsupported | different | fail | differs in return value key={-3, -20, -89, 23}, len=4, seed=2379650396 |
| O1/model2/256 | `n-queens/n-queens.c:is_safe` | unsupported | bounded | pass |   |
| O1/model2/266 | `parrondo/parrondo.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/267 | `parrondo/parrondo.c:play_c` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/269 | `pascal/pascal.c:num_digits` | bounded | proven | pass |   |
| O1/model2/270 | `pascal/pascal.c:print_centered` | unsupported | inconclusive | pass | timeout  |
| O1/model2/274 | `primal-test/primal-test.c:split_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O1/model2/275 | `priority-queue/priority-queue.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/279 | `priority-queue/priority-queue.c:push` | unsupported | unsupported | pass | parameter type not modelled: struct node **  |
| O1/model2/280 | `qsort-demo/qsort-demo.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/285 | `qsort-demo/qsort-demo.c:sort_integers_example` | unsupported | inconclusive | pass | timeout  |
| O1/model2/290 | `qsort-test/qsort-test.c:print_array` | unsupported | bounded | pass |   |
| O1/model2/297 | `rabinkarp-search/rabinkarp-search.c:search` | unsupported | inconclusive | pass | the versions differ only on an input where the original has undefined behaviour (signed integer over txt={0, 0, -1, 127}, n=4, pat={-128, 0, 0, -128}, m=4, ret={0, 0, 0, 0} |
| O1/model2/298 | `rand-test/rand-test.c:bad_rand` | inconclusive | different | fail | differs in return value  |
| O1/model2/299 | `rand-test/rand-test.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/313 | `rho-factor/rho-factor.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/314 | `rho-factor/rho-factor.c:multiplication_modulo` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/318 | `rsa-cipher/rsa-cipher.c:mod_inverse` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/319 | `rsa-cipher/rsa-cipher.c:mod_pow` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/320 | `rsa-cipher/rsa-cipher.c:print_hex_int128` | unsupported | different | fail | differs in globals bytes[0:]=00000000000000000000000000000000 |
| O1/model2/322 | `sat-solver/sat-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/323 | `sat-solver/sat-solver.c:printAssignment` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/325 | `sat-solver/sat-solver.c:solveSAT` | unsupported | proven | pass |   |
| O1/model2/326 | `shortest-path/shortest-path.c:floydWarshall` | unsupported | unsupported | pass | parameter type not modelled: int (*)[8]  |
| O1/model2/327 | `shortest-path/shortest-path.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/328 | `shortest-path/shortest-path.c:printSolution` | unsupported | unsupported | pass | parameter type not modelled: int (*)[8]  |
| O1/model2/333 | `spirograph/spirograph.c:test` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/335 | `sudoku-solver/sudoku-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/336 | `sudoku-solver/sudoku-solver.c:printBoard` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/338 | `tetris-sim/tetris-sim.c:aggregate_height` | unsupported | bounded | pass |   |
| O1/model2/340 | `tetris-sim/tetris-sim.c:bumpiness` | unsupported | bounded | pass |   |
| O1/model2/342 | `tetris-sim/tetris-sim.c:clear_lines` | unsupported | unsupported | fail | parameter type not modelled: int (*)[10]  |
| O1/model2/343 | `tetris-sim/tetris-sim.c:count_holes` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model2/344 | `tetris-sim/tetris-sim.c:evaluate_board` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O1/model2/345 | `tetris-sim/tetris-sim.c:get_column_heights` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O1/model2/348 | `tetris-sim/tetris-sim.c:print_board` | unsupported | unsupported | fail | parameter type not modelled: int (*)[10]  |
| O1/model2/350 | `tiny-NN/tiny-NN.c:fillArrayNull` | unsupported | bounded | pass |   |
| O1/model2/351 | `tiny-NN/tiny-NN.c:fillArrayRand` | unsupported | bounded | pass |   |
| O1/model2/352 | `tiny-NN/tiny-NN.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/359 | `topo-sort/topo-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/362 | `totient/totient.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/364 | `totient/totient.c:phi` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/365 | `totient/totient.c:phiphi` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model2/367 | `uniquify/uniquify.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model2/378 | `weekday/weekday.c:main` | unsupported | unsupported | pass | parameter type not modelled: char **  |
| O2/model2/2 | `aes/aes.c:aes_decrypt` | unsupported | inconclusive | fail | timeout  |
| O2/model2/3 | `aes/aes.c:aes_encrypt` | unsupported | inconclusive | pass | timeout  |
| O2/model2/4 | `aes/aes.c:gf256_mul2` | proven | proven | pass |   |
| O2/model2/5 | `aes/aes.c:inv_mix_columns` | unsupported | different | fail | differs in pointer outputs s={81, 236, 71, 46, 153, 119, 233, 19, 63, 190, 243, 86, 3, 113, 27, 8, 15, 15, 15, 7, 135, 7, 135, 31, 15, 7, 207, 247, 15, 7, 103, 79} |
| O2/model2/6 | `aes/aes.c:inv_shift_rows` | unsupported | different | fail | differs in pointer outputs s={7, 0, 11, 1, 7, 127, 15, 0, 43, 1, 199, 0, 7, 128, 135, 1, 103, 183, 151, 7, 39, 31, 159, 63, 39, 63, 15, 23, 255, 47, 159, 119} |
| O2/model2/7 | `aes/aes.c:inv_sub_bytes` | unsupported | bounded | pass |   |
| O2/model2/8 | `aes/aes.c:key_expansion` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/9 | `aes/aes.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/10 | `aes/aes.c:mix_columns` | unsupported | different | fail | differs in pointer outputs s={104, 128, 8, 224, 70, 214, 184, 80, 187, 211, 28, 76, 255, 1, 255, 255, 135, 23, 7, 79, 247, 135, 39, 71, 39, 15, 7, 231, 199, 23, 143, 7} |
| O2/model2/11 | `aes/aes.c:shift_rows` | unsupported | bounded | pass |   |
| O2/model2/44 | `bit-kernels/bit-kernels.c:count_bits_parallel` | proven | proven | pass |   |
| O2/model2/45 | `bit-kernels/bit-kernels.c:init_popcount_table` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/46 | `bit-kernels/bit-kernels.c:main` | unsupported | inconclusive | build-fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/47 | `blake2b/blake2b.c:F` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/48 | `blake2b/blake2b.c:G` | unsupported | different | fail | differs in pointer outputs v={10264615989358804974, 15685437064448396738, 731790803211246279, 6473585927144152224}, a=2, b=3, c=0, d=1, x=711687569052913878, y=10178908890801447440 |
| O2/model2/49 | `blake2b/blake2b.c:blake2b` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/57 | `boyer-moore-search/boyer-moore-search.c:search` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/59 | `bubble-sort/bubble-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/60 | `bubble-sort/bubble-sort.c:print_data` | unsupported | inconclusive | pass | timeout  |
| O2/model2/68 | `c-interp/c-interp.c:match` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/75 | `checkers/functions.c:check_move_error_1_to_5` | unsupported | unsupported | pass | parameter type not modelled: unsigned char (*)[8]  |
| O2/model2/82 | `checkers/functions.c:min` | proven | proven | pass |   |
| O2/model2/83 | `checkers/functions.c:movable_checker` | proven | proven | pass |   |
| O2/model2/86 | `checkers/functions.c:print_error_message` | unsupported | bounded | pass |   |
| O2/model2/88 | `cipher/cipher.c:decipher` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/92 | `connect4-minimax/connect4-minimax.c:board_full` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O2/model2/93 | `connect4-minimax/connect4-minimax.c:check_win` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/94 | `connect4-minimax/connect4-minimax.c:evaluate_window` | unsupported | bounded | pass |   |
| O2/model2/95 | `connect4-minimax/connect4-minimax.c:get_next_open_row` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/97 | `connect4-minimax/connect4-minimax.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/98 | `connect4-minimax/connect4-minimax.c:make_move` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/99 | `connect4-minimax/connect4-minimax.c:minimax` | unsupported | unsupported | fail | parameter type not modelled: int (*)[7]  |
| O2/model2/100 | `connect4-minimax/connect4-minimax.c:play_game` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/101 | `connect4-minimax/connect4-minimax.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/102 | `connect4-minimax/connect4-minimax.c:score_position` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/103 | `connect4-minimax/connect4-minimax.c:terminal_score` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O2/model2/104 | `connect4-minimax/connect4-minimax.c:undo_move` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O2/model2/105 | `convex-hull/convex-hull.c:comparePoints` | unsupported | unsupported | fail | parameter type not modelled: Point  |
| O2/model2/107 | `convex-hull/convex-hull.c:orientation` | unsupported | unsupported | fail | parameter type not modelled: Point  |
| O2/model2/114 | `distinctness/distinctness.c:isDistinct` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/115 | `distinctness/distinctness.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/118 | `fft-int/fft-int.c:fix_loud` | unsupported | different | pass | equivalent within the bounds (pointer parameter 0 is NULL or points to a buffer of 32 elements; poin loud={176,155,208,229,178,61,113,183,142,113,133,212,67,187,158,77,115,103,11,91,249,218,177,130,217,76,174,107,135,212,123,105,183,210,103,85,251,148,123,65,137,254,99,81,121,239,76,142,55,71,1,221,14,190,107,223,168,153,48,116,66,158,157,196,77,187,24,148,241,42,220,19,201,92,202,93,137,114,50,72,26,128,253,194,43,245,166,23,197,78,118,62,120,72,68,86,192,153,112,240,93,9,247,168,215,86,22,232,177,138,209,246,197,20,0,56,96,90,52,0,62,176,221,190,147,146,89,165,158,249,194,237,154,25,241,130,195,2,124,144,59,239,26,28,118,38,218,69,39,117,29,139,42,248,87,243,10,112,202,135,0,52,102,72,198,171,38,116,8,38,208,55,83,69,255,22,130,101,79,25,213,236,91,23,93,73,31,143,228,83,187,226,119,19,149,212,61,161,32,56,10,154,121,57,221,218,153,144,167,94,32,166,199,178,103,205,198,129,22,222,229,170,103,97,155,178,75,189,94,84,230,169,204,135,12,54,234,127,19,129,130,113,199,150,97,9,13,11,239,40,96,172,59,207,46,104}, fr={28,168,127,177,248,57,79,15,127,163,200,5,27,219,174,149,254,27,23,177,138,41,197,96,212,91,239,166,31,247,240,209,120,16,154,143,118,204,57,41,71,39,5,223,240,9,41,133,128,31,15,17,107,125,103,139,88,96,246,5,83,3,109,9,185,226,247,78,2,208,47,23,3,7,211,226,59,101,9,185,78,206,83,215,56,84,18,84,136,103,111,27,123,201,70,198,151,130,191,244,227,46,96,6,236,227,104,62,192,173,106,34,48,208,59,69,121,19,175,48,38,20,198,129,244,215,150,13,219,164,9,201,220,121,63,63,21,39,59,79,195,166,229,180,195,190,19,171,6,26,138,133,146,253,226,31,163,176,233,212,155,44,10,176,37,193,40,248,17,81,179,42,156,209,86,200,171,60,186,213,200,45,201,108,184,203,102,54,222,109,215,174,189,34,12,198,225,128,175,36,244,75,175,228,139,48,158,43,225,140,179,202,65,199,128,15,71,15,115,217,156,225,90,156,41,183,108,4,110,2,190,175,160,181,224,125,95,111,123,117,197,92,234,213,160,81,33,53,95,119,123,45,111,231,240,149}, fi={178,49,119,81,157,16,60,254,39,161,194,11,87,67,47,71,19,7,167,252,27,43,91,109,95,39,139,160,203,146,77,87,237,90,98,80,244,29,239,36,232,161,160,231,186,167,180,3,249,220,197,124,134,245,104,26,138,63,209,96,88,12,246,67,251,250,205,178,199,104,130,69,101,95,1,21,143,122,110,54,0,192,51,243,190,95,203,20,166,119,51,215,82,208,31,65,71,73,27,9,39,163,84,252,83,197,170,179,34,168,119,71,39,91,123,37,141,80,228,151,32,110,66,110,66,238,181,98,112,50,76,48,124,210,91,23,233,154,151,228,3,153,248,191,234,45,159,68,54,150,237,60,54,82,14,102,242,61,87,251,152,249,180,217,166,129,132,131,130,141,182,89,65,157,248,81,237,124,250,149,100,138,49,151,146,163,160,39,141,30,12,210,1,93,11,185,138,17,29,109,237,92,226,159,242,225,130,191,204,153,86,44,166,45,27,241,72,52,2,154,53,205,220,145,92,122,214,27,65,87,63,179,14,8,246,5,39,91,121,235,136,41,225,248,105,129,56,226,81,55,239,36,222,201,8,32}, n=4, scale_shift=0 |
| O2/model2/121 | `flood-fill/flood-fill.c:printMatrix` | unsupported | unsupported | pass | parameter type not modelled: char (*)[10]  |
| O2/model2/122 | `frac-calc/frac-calc.c:avaliatokens` | unsupported | unsupported | fail | parameter type not modelled: char **  |
| O2/model2/123 | `frac-calc/frac-calc.c:calcula` | unsupported | inconclusive | pass | the versions differ only on an input where the original has undefined behaviour (signed integer over frac={-1544520147, 1884181, -1988515774, 1794927475, 0, 0, 0, 0, 0, 0, -570425343, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, r={0, 1555013258, 0, 741516796, -1632398199, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0} |
| O2/model2/125 | `frac-calc/frac-calc.c:divtokens` | unsupported | inconclusive | fail | timeout  |
| O2/model2/127 | `frac-calc/frac-calc.c:help` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/129 | `frac-calc/frac-calc.c:misto` | unsupported | different | fail | equivalent within the bounds (pointer parameter 1 is NULL or points to a buffer of 4 elements; globa mist=1, frac={130,103,9,129,36,234,181,220,37,231,130,179,162,37,89,73,67,133,40,162,207,204,129,26,138,21,239,106,128,191,32,70,96,186,185,140,83,19,253,12,240,123,237,0,42,76,142,29,105,233,84,102,12,194,163,22,28,76,250,185,126,130,119,181,38,6,104,82,192,59,203,234,47,21,217,204,57,53,185,84,8,98,160,255,96,120,88,50,148,77,41,247,70,156,121,47,243,150,201,74,140,29,131,64,18,0,26,16,14,142,77,219,22,132,101,251,24,44,22,12,20,126,38,148,49,47,131,198,45,119,11,199,160,83,179,36,50,176,243,124,240,163,98,132,105,227,202,9,181,154,37,43,27,147,204,129,78,202,245,170,139,190,103,121,77,247,218,193,144,157,54,134,81,245,230,3,93,81,15,81,73,139,234,171,66,182,171,126,96,208,99,89,13,119,217,80,250,221,82,216,205,62,86,92,138,121,5,75,129,160,235,182,131,168,167,154,189,50,166,205,60,80,212,215,246,215,46,68,246,241,6,234,215,182,29,171,64,64,160,181,64,166,141,146,9,79,109,241,240,25,249,60,80,40,2,14}, i=4 |
| O2/model2/130 | `frac-calc/frac-calc.c:print` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/131 | `frac-calc/frac-calc.c:simplifica` | unsupported | inconclusive | pass | timeout  |
| O2/model2/132 | `fuzzy-match/fuzzy-match.c:fuzzy_match` | unsupported | inconclusive | fail | timeout  |
| O2/model2/135 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | unsupported | bounded | fail |   |
| O2/model2/137 | `fy-shuffle/fy-shuffle.c:print` | unsupported | bounded | pass |   |
| O2/model2/139 | `gcd-list/gcd-list.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/143 | `grad-descent/grad-descent.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/159 | `graph-tests/graph-tests.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/162 | `graph-tests/graph-tests.c:towers` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model2/163 | `graph-tests/graph-tests.c:towers_test` | unsupported | proven | pass |   |
| O2/model2/174 | `huff-encode/huff-encode.c:encodeString` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/178 | `huff-encode/huff-encode.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/181 | `idct-alg/idct-alg.c:idct_2d` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/182 | `idct-alg/idct-alg.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model2/183 | `idct-alg/idct-alg.c:print_matrix` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/185 | `indirect-test/indirect-test.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/193 | `kadane/kadane.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/194 | `kepler/kepler.c:J` | unsupported | inconclusive | pass | timeout  |
| O2/model2/196 | `kepler/kepler.c:binary` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O2/model2/197 | `kepler/kepler.c:e_series` | unsupported | different | pass | differs in return value bytes[0:]=00000000000000000000000000000000000000000000100000000000 |
| O2/model2/201 | `knapsack/knapsack.c:knapSack` | unsupported | unsupported | pass | parameter type not modelled: int (*)[251]  |
| O2/model2/202 | `knapsack/knapsack.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/204 | `knights-tour/knights-tour.c:printSolution` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/205 | `knights-tour/knights-tour.c:solveKT` | unsupported | inconclusive | build-fail | timeout  |
| O2/model2/217 | `life/life.c:getUpRight` | unsupported | different | pass | differs in return value x=2147483647, y=0 |
| O2/model2/219 | `life/life.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/221 | `longdiv/longdiv.c:cut_off` | unsupported | unsupported | pass | return type not modelled: char *  |
| O2/model2/223 | `longdiv/longdiv.c:sbc` | unsupported | unsupported | fail | return type not modelled: char *  |
| O2/model2/224 | `longdiv/longdiv.c:splice` | unsupported | unsupported | pass | return type not modelled: char *  |
| O2/model2/226 | `longdiv/longdiv.c:times_digit` | unsupported | unsupported | pass | return type not modelled: char *  |
| O2/model2/227 | `lu-decomp/lu-decomp.c:lu_decomposition` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/228 | `lu-decomp/lu-decomp.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model2/230 | `lz-compress/lz-compress.c:lz77_decompress` | unsupported | inconclusive | fail | timeout  |
| O2/model2/232 | `mandelbrot/mandelbrot.c:main` | unsupported | unsupported | fail | signatures differ (return int vs void)  |
| O2/model2/236 | `mersenne/mersenne.c:genrand` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/237 | `mersenne/mersenne.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/238 | `mersenne/mersenne.c:sgenrand` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/243 | `minspan/minspan.c:initializeData` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/244 | `minspan/minspan.c:main` | unsupported | inconclusive | pass | out of memory (3 GB limit)  |
| O2/model2/245 | `minspan/minspan.c:minSpanTree` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/246 | `minspan/minspan.c:minVal` | unsupported | bounded | pass |   |
| O2/model2/248 | `murmur-hash/murmur-hash.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/249 | `murmur-hash/murmur-hash.c:murmurhash` | unsupported | different | fail | differs in return value key={9, 64, -121, -84}, len=4, seed=2051426227 |
| O2/model2/250 | `n-queens/n-queens.c:is_safe` | unsupported | bounded | pass |   |
| O2/model2/261 | `parrondo/parrondo.c:play_c` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/263 | `pascal/pascal.c:num_digits` | bounded | proven | pass |   |
| O2/model2/264 | `pascal/pascal.c:print_centered` | unsupported | inconclusive | pass | timeout  |
| O2/model2/268 | `primal-test/primal-test.c:split_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O2/model2/274 | `qsort-demo/qsort-demo.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model2/278 | `qsort-demo/qsort-demo.c:sort_cstrings_example` | unsupported | inconclusive | fail | timeout  |
| O2/model2/291 | `rabinkarp-search/rabinkarp-search.c:search` | unsupported | bounded | pass |   |
| O2/model2/292 | `rand-test/rand-test.c:bad_rand` | inconclusive | different | fail | differs in return value  |
| O2/model2/293 | `rand-test/rand-test.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/295 | `ransac/ransac.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/304 | `rho-factor/rho-factor.c:factor` | unsupported | unsupported | fail | return type not modelled: unsigned long *  |
| O2/model2/305 | `rho-factor/rho-factor.c:factor_worker` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/306 | `rho-factor/rho-factor.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/312 | `rsa-cipher/rsa-cipher.c:print_hex_int128` | unsupported | different | fail | differs in globals bytes[0:]=00000000000000000000000000000000 |
| O2/model2/314 | `sat-solver/sat-solver.c:main` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O2/model2/315 | `sat-solver/sat-solver.c:printAssignment` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/317 | `sat-solver/sat-solver.c:solveSAT` | unsupported | proven | pass |   |
| O2/model2/318 | `shortest-path/shortest-path.c:floydWarshall` | unsupported | unsupported | pass | parameter type not modelled: int (*)[8]  |
| O2/model2/319 | `shortest-path/shortest-path.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/325 | `spirograph/spirograph.c:test` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/327 | `sudoku-solver/sudoku-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model2/328 | `sudoku-solver/sudoku-solver.c:printBoard` | unsupported | inconclusive | fail | timeout  |
| O2/model2/330 | `tetris-sim/tetris-sim.c:aggregate_height` | unsupported | bounded | pass |   |
| O2/model2/332 | `tetris-sim/tetris-sim.c:bumpiness` | unsupported | bounded | pass |   |
| O2/model2/334 | `tetris-sim/tetris-sim.c:clear_lines` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/335 | `tetris-sim/tetris-sim.c:count_holes` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/337 | `tetris-sim/tetris-sim.c:get_column_heights` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O2/model2/340 | `tetris-sim/tetris-sim.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model2/342 | `tiny-NN/tiny-NN.c:fillArrayRand` | unsupported | bounded | pass |   |
| O2/model2/350 | `topo-sort/topo-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/353 | `totient/totient.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model2/354 | `totient/totient.c:phi` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O0/model1/2 | `aes/aes.c:aes_decrypt` | unsupported | inconclusive | pass | timeout  |
| O0/model1/3 | `aes/aes.c:aes_encrypt` | unsupported | inconclusive | pass | timeout  |
| O0/model1/4 | `aes/aes.c:gf256_mul2` | proven | proven | pass |   |
| O0/model1/5 | `aes/aes.c:inv_mix_columns` | unsupported | bounded | pass |   |
| O0/model1/6 | `aes/aes.c:inv_shift_rows` | unsupported | different | fail | differs in pointer outputs s={7, 0, 23, 1, 3, 127, 7, 0, 75, 1, 7, 0, 7, 128, 3, 1, 111, 39, 23, 119, 95, 23, 31, 47, 47, 7, 7, 15, 103, 175, 223, 55} |
| O0/model1/8 | `aes/aes.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/9 | `aes/aes.c:mix_columns` | unsupported | bounded | pass |   |
| O0/model1/10 | `aes/aes.c:shift_rows` | unsupported | bounded | pass |   |
| O0/model1/23 | `audio-codec/audio-codec.c:decode` | unsupported | bounded | pass |   |
| O0/model1/24 | `audio-codec/audio-codec.c:encode` | unsupported | bounded | pass |   |
| O0/model1/42 | `bit-kernels/bit-kernels.c:count_bits_kernighan` | bounded | proven | pass |   |
| O0/model1/43 | `bit-kernels/bit-kernels.c:count_bits_naive` | bounded | proven | pass |   |
| O0/model1/44 | `bit-kernels/bit-kernels.c:count_bits_parallel` | proven | proven | pass |   |
| O0/model1/46 | `bit-kernels/bit-kernels.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/49 | `blake2b/blake2b.c:G` | unsupported | different | fail | differs in pointer outputs v={14063360754743680542, 18264092924854915569, 283674016808960, 9251254873216963041}, a=0, b=3, c=1, d=0, x=8390677358504780943, y=11345094683866565120 |
| O0/model1/52 | `blake2b/blake2b.c:test` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/58 | `boyer-moore-search/boyer-moore-search.c:search` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/76 | `checkers/functions.c:check_move_error_1_to_5` | unsupported | unsupported | pass | parameter type not modelled: unsigned char (*)[8]  |
| O0/model1/83 | `checkers/functions.c:min` | proven | proven | pass |   |
| O0/model1/86 | `checkers/functions.c:print_error_message` | unsupported | bounded | pass |   |
| O0/model1/88 | `cipher/cipher.c:decipher` | unsupported | different | fail | differs in pointer outputs in={1192537587, 231198608, 3204908927, 1600063239, 4148627239, 401018799, 128915327, 130483999, 386336519, 131012359, 2145877839, 934760439, 4280780783, 122621847, 254799623, 665827207, 3078031151, 386336655, 118466311, 2542231303, 3475441471, 3339126599, 3344912191, 3880242991, 117901095, 122672903, 2936473519, 2538542863, 663176983, 1732708231, 1191646983, 120031111}, out={0, 0, 2808555271, 1191651079, 3753363207, 1475301263, 118958071, 1191651263, 2802272007, 531103679, 1339526959, 4289664935, 395792271, 1194266383, 1191663583, 3757047631, 127893439, 2938625799, 925345703, 2807498551, 1460141831, 258445071, 117901103, 3214345991, 4015478687, 133105415, 2265392903, 117942215, 128411399, 2265386967, 1728513887, 118980359}, key={16906497, 16857345, 1094224173, 553738525, 2414845863, 121046791, 659003231, 126338911, 117901071, 127373063, 524773207, 654772055, 264195863, 117937927, 122111783, 1470584583, 2534874911, 1326389207, 120540943, 2134314823, 117907319, 117948231, 1192173543, 3352291215, 2399604551, 129457927, 3473344439, 1334282215, 4152868863, 3339145151, 252118791, 118960119} |
| O0/model1/93 | `congrad/congrad.c:cg_dot` | unsupported | inconclusive | pass | timeout  |
| O0/model1/96 | `congrad/congrad.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/97 | `connect4-minimax/connect4-minimax.c:board_full` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model1/98 | `connect4-minimax/connect4-minimax.c:check_win` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/99 | `connect4-minimax/connect4-minimax.c:evaluate_window` | unsupported | bounded | pass |   |
| O0/model1/100 | `connect4-minimax/connect4-minimax.c:get_next_open_row` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/102 | `connect4-minimax/connect4-minimax.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/103 | `connect4-minimax/connect4-minimax.c:make_move` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O0/model1/104 | `connect4-minimax/connect4-minimax.c:minimax` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O0/model1/105 | `connect4-minimax/connect4-minimax.c:play_game` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/106 | `connect4-minimax/connect4-minimax.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/107 | `connect4-minimax/connect4-minimax.c:score_position` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/108 | `connect4-minimax/connect4-minimax.c:terminal_score` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O0/model1/109 | `connect4-minimax/connect4-minimax.c:undo_move` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/119 | `distinctness/distinctness.c:isDistinct` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/123 | `fft-int/fft-int.c:fix_loud` | unsupported | bounded | pass |   |
| O0/model1/126 | `flood-fill/flood-fill.c:printMatrix` | unsupported | unsupported | pass | parameter type not modelled: char (*)[10]  |
| O0/model1/127 | `frac-calc/frac-calc.c:avaliatokens` | unsupported | unsupported | pass | parameter type not modelled: char **  |
| O0/model1/128 | `frac-calc/frac-calc.c:calcula` | unsupported | inconclusive | pass | timeout  |
| O0/model1/130 | `frac-calc/frac-calc.c:divtokens` | unsupported | inconclusive | pass | timeout  |
| O0/model1/132 | `frac-calc/frac-calc.c:help` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/134 | `frac-calc/frac-calc.c:misto` | unsupported | bounded | pass |   |
| O0/model1/135 | `frac-calc/frac-calc.c:print` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/136 | `frac-calc/frac-calc.c:simplifica` | unsupported | inconclusive | pass | timeout  |
| O0/model1/138 | `fuzzy-match/fuzzy-match.c:fuzzy_match` | unsupported | inconclusive | pass | timeout  |
| O0/model1/139 | `fuzzy-match/fuzzy-match.c:fuzzy_match_recurse` | unsupported | inconclusive | pass | timeout  |
| O0/model1/141 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | unsupported | bounded | pass |   |
| O0/model1/143 | `fy-shuffle/fy-shuffle.c:print` | unsupported | bounded | pass |   |
| O0/model1/146 | `gcd-list/gcd-list.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/150 | `grad-descent/grad-descent.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/155 | `graph-tests/graph-tests.c:bfs_test` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model1/165 | `graph-tests/graph-tests.c:link_list` | unsupported | proven | pass |   |
| O0/model1/166 | `graph-tests/graph-tests.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/169 | `graph-tests/graph-tests.c:towers` | unsupported | bounded | pass |   |
| O0/model1/180 | `huff-encode/huff-encode.c:encodeString` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/367 | `weekday/weekday.c:main` | unsupported | unsupported | pass | parameter type not modelled: char **  |
| O3/model1/2 | `aes/aes.c:add_round_key` | unsupported | bounded | pass |   |
| O3/model1/5 | `aes/aes.c:gf256_mul2` | proven | proven | pass |   |
| O3/model1/6 | `aes/aes.c:inv_mix_columns` | unsupported | different | fail | differs in pointer outputs s={101, 38, 109, 223, 92, 220, 208, 22, 219, 154, 25, 63, 1, 107, 8, 114, 23, 63, 87, 31, 23, 15, 15, 7, 39, 79, 255, 207, 47, 31, 55, 23} |
| O3/model1/7 | `aes/aes.c:inv_shift_rows` | unsupported | different | fail | differs in pointer outputs s={15, 0, 0, 1, 7, 129, 1, 2, 111, 128, 0, 253, 159, 0, 0, 0, 15, 31, 215, 71, 7, 7, 7, 143, 175, 15, 167, 7, 231, 119, 183, 71} |
| O3/model1/9 | `aes/aes.c:key_expansion` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/10 | `aes/aes.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/11 | `aes/aes.c:mix_columns` | unsupported | different | fail | differs in pointer outputs s={205, 138, 0, 198, 14, 44, 0, 146, 179, 250, 88, 17, 78, 121, 0, 85, 7, 199, 71, 39, 39, 7, 71, 7, 47, 7, 71, 7, 7, 23, 7, 47} |
| O3/model1/12 | `aes/aes.c:shift_rows` | unsupported | different | fail | differs in pointer outputs s={127, 1, 1, 3, 143, 2, 1, 2, 15, 254, 0, 1, 47, 0, 0, 0, 183, 199, 151, 159, 159, 15, 143, 7, 23, 15, 167, 23, 255, 7, 7, 55} |
| O3/model1/26 | `audio-codec/audio-codec.c:decode` | unsupported | different | fail | differs in pointer outputs out={0, 0, 0, 0}, in={209, 165, 1, 1}, len=4 |
| O3/model1/45 | `bit-kernels/bit-kernels.c:count_bits_parallel` | proven | proven | pass |   |
| O3/model1/49 | `blake2b/blake2b.c:blake2b` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/57 | `boyer-moore-search/boyer-moore-search.c:search` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/60 | `bubble-sort/bubble-sort.c:print_data` | unsupported | inconclusive | pass | timeout  |
| O3/model1/74 | `checkers/functions.c:check_move_error_1_to_5` | unsupported | unsupported | pass | parameter type not modelled: unsigned char (*)[8]  |
| O3/model1/80 | `checkers/functions.c:min` | proven | proven | pass |   |
| O3/model1/81 | `checkers/functions.c:movable_checker` | proven | proven | pass |   |
| O3/model1/83 | `checkers/functions.c:print_error_message` | unsupported | bounded | pass |   |
| O3/model1/85 | `cipher/cipher.c:decipher` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/89 | `connect4-minimax/connect4-minimax.c:board_full` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O3/model1/90 | `connect4-minimax/connect4-minimax.c:evaluate_window` | unsupported | different | fail | differs in return value window={-150995715, -150995715, -150995715, -380370947}, player=-150995715 |
| O3/model1/91 | `connect4-minimax/connect4-minimax.c:get_next_open_row` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/93 | `connect4-minimax/connect4-minimax.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/94 | `connect4-minimax/connect4-minimax.c:make_move` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/95 | `connect4-minimax/connect4-minimax.c:minimax` | unsupported | unsupported | fail | parameter type not modelled: int (*)[7]  |
| O3/model1/96 | `connect4-minimax/connect4-minimax.c:play_game` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/97 | `connect4-minimax/connect4-minimax.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/98 | `connect4-minimax/connect4-minimax.c:terminal_score` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O3/model1/99 | `connect4-minimax/connect4-minimax.c:undo_move` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O3/model1/109 | `distinctness/distinctness.c:isDistinct` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/116 | `flood-fill/flood-fill.c:printMatrix` | unsupported | unsupported | pass | parameter type not modelled: char (*)[10]  |
| O3/model1/117 | `frac-calc/frac-calc.c:avaliatokens` | unsupported | unsupported | fail | parameter type not modelled: char **  |
| O3/model1/119 | `frac-calc/frac-calc.c:divtokens` | unsupported | inconclusive | fail | timeout  |
| O3/model1/121 | `frac-calc/frac-calc.c:help` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/123 | `frac-calc/frac-calc.c:misto` | unsupported | different | fail | equivalent within the bounds (pointer parameter 1 is NULL or points to a buffer of 4 elements; globa mist=0, frac={176,155,208,229,178,61,113,183,142,113,133,212,67,187,158,77,115,103,11,91,249,218,177,130,217,76,174,107,135,212,123,105,183,210,103,85,251,148,123,65,137,254,99,81,121,239,76,142,55,71,1,221,14,190,107,223,168,153,48,116,66,158,157,196,77,187,24,148,241,42,220,19,201,92,202,93,137,114,50,72,26,128,253,194,43,245,166,23,197,78,118,62,120,72,68,86,192,153,112,240,93,9,247,168,215,86,22,232,177,138,209,246,197,20,0,56,96,90,52,0,62,176,221,190,147,146,89,165,158,249,194,237,154,25,241,130,195,2,124,144,59,239,26,28,118,38,218,69,39,117,29,139,42,248,87,243,10,112,202,135,0,52,102,72,198,171,38,116,8,38,208,55,83,69,255,22,130,101,79,25,213,236,91,23,93,73,31,143,228,83,187,226,119,19,149,212,61,161,32,56,10,154,121,57,221,218,153,144,167,94,32,166,199,178,103,205,198,129,22,222,229,170,103,97,155,178,75,189,94,84,230,169,204,135,12,54,234,127,19,129,130,113,199,150,97,9,13,11,239,40,96,172,59,207,46,104}, i=3 |
| O3/model1/124 | `frac-calc/frac-calc.c:print` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/125 | `frac-calc/frac-calc.c:simplifica` | unsupported | different | fail | differs in pointer outputs r={1106051114, 251671553, 1074528545, 0, -1962934272, 252649327, -1616065, 791611215, 253187919, 803149599, 118451975, 117913423, 923740015, -1885397081, 2133266223, -949491937, 252131183, -1357969657, -1761114337, 1326386959, -947972121, 119478039, 654776071, 1873741615, 121595663, 118433543, -1486356721, -945879281, 1603254151, -1089007849, 1328492295, 117903111} |
| O3/model1/126 | `fuzzy-match/fuzzy-match.c:fuzzy_match` | unsupported | inconclusive | fail | timeout  |
| O3/model1/129 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | unsupported | bounded | pass |   |
| O3/model1/131 | `fy-shuffle/fy-shuffle.c:print` | unsupported | bounded | pass |   |
| O3/model1/133 | `gcd-list/gcd-list.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/137 | `grad-descent/grad-descent.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/153 | `graph-tests/graph-tests.c:main` | unsupported | inconclusive | build-fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/156 | `graph-tests/graph-tests.c:towers` | unsupported | different | pass | differs in return value num=6, frompeg=0, topeg=0, auxpeg=0 |
| O3/model1/167 | `huff-encode/huff-encode.c:encodeString` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/173 | `idct-alg/idct-alg.c:idct_2d` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/174 | `idct-alg/idct-alg.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O3/model1/175 | `idct-alg/idct-alg.c:print_matrix` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/184 | `kadane/kadane.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/185 | `kepler/kepler.c:J` | unsupported | inconclusive | pass | timeout  |
| O3/model1/187 | `kepler/kepler.c:binary` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O3/model1/189 | `kepler/kepler.c:j_series` | unsupported | proven | pass |   |
| O3/model1/192 | `knapsack/knapsack.c:knapSack` | unsupported | unsupported | pass | parameter type not modelled: int (*)[251]  |
| O3/model1/195 | `knights-tour/knights-tour.c:printSolution` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/196 | `knights-tour/knights-tour.c:solveKT` | unsupported | inconclusive | build-fail | timeout  |
| O3/model1/212 | `longdiv/longdiv.c:cut_off` | unsupported | unsupported | pass | return type not modelled: char *  |
| O3/model1/213 | `longdiv/longdiv.c:isgte` | unsupported | inconclusive | fail | native difference (differs in return value), but its validity under C semantics was not established: A={96, 32, 80, 59, -128, 64, 32, -128, -128, -128, -128, 56, 52, -128, 1, 56, 52, -128, 1, 1, 16, 50, 16, 2, -128, 1, 0, 52, -128, 49, 0, 2}, B={32, 34, 119, 57, 4, 16, 64, 32, -96, 2, 0, -55, 120, 32, -104, 21, -37, -128, -128, 29, 3, 1, -128, 1, -76, -98, -44, -44, 16, -37, -128, 0} |
| O3/model1/215 | `longdiv/longdiv.c:sbc` | unsupported | unsupported | fail | return type not modelled: char *  |
| O3/model1/216 | `longdiv/longdiv.c:splice` | unsupported | unsupported | pass | return type not modelled: char *  |
| O3/model1/218 | `longdiv/longdiv.c:times_digit` | unsupported | unsupported | pass | return type not modelled: char *  |
| O3/model1/219 | `lu-decomp/lu-decomp.c:lu_decomposition` | unsupported | unsupported | fail | parameter type not modelled: double (*)[5]  |
| O3/model1/220 | `lu-decomp/lu-decomp.c:main` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O3/model1/222 | `lz-compress/lz-compress.c:lz77_decompress` | unsupported | inconclusive | fail | timeout  |
| O3/model1/224 | `mandelbrot/mandelbrot.c:main` | unsupported | unsupported | fail | signatures differ (return int vs void)  |
| O3/model1/235 | `minspan/minspan.c:initializeData` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/236 | `minspan/minspan.c:main` | unsupported | inconclusive | pass | out of memory (3 GB limit)  |
| O3/model1/237 | `minspan/minspan.c:minSpanTree` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O3/model1/238 | `minspan/minspan.c:minVal` | unsupported | bounded | pass |   |
| O3/model1/240 | `murmur-hash/murmur-hash.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/241 | `murmur-hash/murmur-hash.c:murmurhash` | unsupported | different | fail | differs in return value key={9, 64, -121, -84}, len=4, seed=2051426227 |
| O3/model1/242 | `n-queens/n-queens.c:is_safe` | unsupported | bounded | pass |   |
| O3/model1/252 | `parrondo/parrondo.c:main` | unsupported | unsupported | fail | signatures differ (return int vs void)  |
| O3/model1/253 | `parrondo/parrondo.c:play_c` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/255 | `pascal/pascal.c:num_digits` | bounded | proven | pass |   |
| O3/model1/256 | `pascal/pascal.c:print_centered` | unsupported | inconclusive | pass | timeout  |
| O3/model1/259 | `primal-test/primal-test.c:miller_rabin_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O3/model1/260 | `primal-test/primal-test.c:split_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O3/model1/266 | `qsort-demo/qsort-demo.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O3/model1/273 | `qsort-test/qsort-test.c:is_sorted` | unsupported | bounded | pass |   |
| O3/model1/283 | `rabinkarp-search/rabinkarp-search.c:search` | unsupported | different | pass | the rewrite crashes natively on an input the original handles (pl_n_search.pointer_dereference.19) txt=NULL, n=0, pat={-16, 0, 0, 64}, m=0, ret={0, 0, -687279872, -1430838488} |
| O3/model1/284 | `rand-test/rand-test.c:bad_rand` | inconclusive | different | fail | differs in return value  |
| O3/model1/297 | `rho-factor/rho-factor.c:factor_worker` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/303 | `rsa-cipher/rsa-cipher.c:print_hex_int128` | unsupported | different | fail | differs in globals bytes[0:]=00000000000000000000000000000000 |
| O3/model1/316 | `spirograph/spirograph.c:test` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/318 | `sudoku-solver/sudoku-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O3/model1/321 | `tetris-sim/tetris-sim.c:aggregate_height` | unsupported | bounded | pass |   |
| O3/model1/323 | `tetris-sim/tetris-sim.c:bumpiness` | unsupported | bounded | pass |   |
| O3/model1/325 | `tetris-sim/tetris-sim.c:clear_lines` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/326 | `tetris-sim/tetris-sim.c:count_holes` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/327 | `tetris-sim/tetris-sim.c:evaluate_board` | unsupported | unsupported | fail | parameter type not modelled: int (*)[10]  |
| O3/model1/328 | `tetris-sim/tetris-sim.c:get_column_heights` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O3/model1/331 | `tetris-sim/tetris-sim.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O3/model1/333 | `tiny-NN/tiny-NN.c:fillArrayRand` | unsupported | bounded | pass |   |
| O3/model1/344 | `totient/totient.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O3/model1/345 | `totient/totient.c:phi` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O3/model1/356 | `verlet/verlet.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/188 | `idct-alg/idct-alg.c:idct_2d` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/189 | `idct-alg/idct-alg.c:main` | unsupported | inconclusive | pass | timeout  |
| O0/model1/190 | `idct-alg/idct-alg.c:print_matrix` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/200 | `kadane/kadane.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/201 | `kepler/kepler.c:J` | unsupported | inconclusive | pass | timeout  |
| O0/model1/203 | `kepler/kepler.c:binary` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model1/204 | `kepler/kepler.c:e_series` | unsupported | proven | pass |   |
| O0/model1/205 | `kepler/kepler.c:j_series` | unsupported | proven | pass |   |
| O0/model1/208 | `knapsack/knapsack.c:knapSack` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/211 | `knights-tour/knights-tour.c:printSolution` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/212 | `knights-tour/knights-tour.c:solveKT` | unsupported | inconclusive | pass | timeout  |
| O0/model1/213 | `knights-tour/knights-tour.c:solveKTUtil` | unsupported | unsupported | pass | parameter type not modelled: int (*)[5]  |
| O0/model1/226 | `life/life.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/228 | `longdiv/longdiv.c:cut_off` | unsupported | unsupported | pass | return type not modelled: char *  |
| O0/model1/229 | `longdiv/longdiv.c:isgte` | unsupported | bounded | pass |   |
| O0/model1/231 | `longdiv/longdiv.c:sbc` | unsupported | unsupported | pass | return type not modelled: char *  |
| O0/model1/232 | `longdiv/longdiv.c:splice` | unsupported | unsupported | pass | return type not modelled: char *  |
| O0/model1/235 | `lu-decomp/lu-decomp.c:lu_decomposition` | unsupported | unsupported | pass | parameter type not modelled: double (*)[5]  |
| O0/model1/236 | `lu-decomp/lu-decomp.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model1/238 | `lz-compress/lz-compress.c:lz77_decompress` | unsupported | inconclusive | pass | timeout  |
| O0/model1/240 | `mandelbrot/mandelbrot.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/245 | `mersenne/mersenne.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/251 | `minspan/minspan.c:initializeData` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model1/252 | `minspan/minspan.c:main` | unsupported | inconclusive | pass | out of memory (3 GB limit)  |
| O0/model1/253 | `minspan/minspan.c:minSpanTree` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model1/254 | `minspan/minspan.c:minVal` | unsupported | bounded | pass |   |
| O0/model1/256 | `murmur-hash/murmur-hash.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/258 | `n-queens/n-queens.c:is_safe` | unsupported | bounded | pass |   |
| O0/model1/268 | `parrondo/parrondo.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/269 | `parrondo/parrondo.c:play_c` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/271 | `pascal/pascal.c:num_digits` | bounded | proven | pass |   |
| O0/model1/272 | `pascal/pascal.c:print_centered` | unsupported | inconclusive | pass | timeout  |
| O0/model1/275 | `primal-test/primal-test.c:miller_rabin_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O0/model1/282 | `qsort-demo/qsort-demo.c:main` | unsupported | inconclusive | pass | timeout  |
| O0/model1/287 | `qsort-test/qsort-test.c:is_sorted` | unsupported | bounded | pass |   |
| O0/model1/288 | `qsort-test/qsort-test.c:is_sorted_string_array` | unsupported | unsupported | pass | parameter type not modelled: const char **  |
| O0/model1/295 | `rabinkarp-search/rabinkarp-search.c:search` | unsupported | inconclusive | fail | the versions differ only on an input where the original has undefined behaviour (signed integer over txt={50, -3, -59, 108}, n=4, pat={-2, 2, 0, 4}, m=1, ret={1, 1, 0, 0} |
| O0/model1/311 | `rho-factor/rho-factor.c:factor` | unsupported | unsupported | fail | return type not modelled: unsigned long *  |
| O0/model1/312 | `rho-factor/rho-factor.c:factor_worker` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/313 | `rho-factor/rho-factor.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/314 | `rho-factor/rho-factor.c:multiplication_modulo` | unsupported | unsupported | pass | signatures differ (parameters)  |
| O0/model1/316 | `rle-compress/rle-compress.c:test` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/317 | `rsa-cipher/rsa-cipher.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/318 | `rsa-cipher/rsa-cipher.c:mod_inverse` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/319 | `rsa-cipher/rsa-cipher.c:mod_pow` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/320 | `rsa-cipher/rsa-cipher.c:print_hex_int128` | unsupported | different | fail | differs in globals bytes[0:]=00000000000000000000000000000000 |
| O0/model1/328 | `shortest-path/shortest-path.c:printSolution` | unsupported | unsupported | pass | parameter type not modelled: int (*)[8]  |
| O0/model1/330 | `sieve/sieve.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/334 | `spirograph/spirograph.c:test` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/336 | `sudoku-solver/sudoku-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model1/339 | `tetris-sim/tetris-sim.c:aggregate_height` | unsupported | bounded | pass |   |
| O0/model1/341 | `tetris-sim/tetris-sim.c:bumpiness` | unsupported | bounded | pass |   |
| O0/model1/343 | `tetris-sim/tetris-sim.c:clear_lines` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/344 | `tetris-sim/tetris-sim.c:count_holes` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/345 | `tetris-sim/tetris-sim.c:evaluate_board` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O0/model1/346 | `tetris-sim/tetris-sim.c:get_column_heights` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O0/model1/349 | `tetris-sim/tetris-sim.c:print_board` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O0/model1/352 | `tiny-NN/tiny-NN.c:train` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/357 | `topo-sort/topo-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/360 | `totient/totient.c:main` | unsupported | unsupported | pass | signatures differ (return int vs void)  |
| O0/model1/362 | `totient/totient.c:phi` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model1/363 | `totient/totient.c:phiphi` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O0/model1/376 | `verlet/verlet.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O0/model1/381 | `weekday/weekday.c:main` | unsupported | unsupported | pass | parameter type not modelled: char **  |
| O1/model1/2 | `aes/aes.c:aes_decrypt` | unsupported | inconclusive | pass | timeout  |
| O1/model1/3 | `aes/aes.c:aes_encrypt` | unsupported | inconclusive | fail | timeout  |
| O1/model1/4 | `aes/aes.c:inv_mix_columns` | unsupported | different | fail | differs in pointer outputs s={104, 228, 92, 20, 247, 251, 149, 246, 107, 20, 214, 225, 13, 160, 244, 193, 23, 223, 255, 7, 95, 31, 23, 23, 71, 143, 7, 15, 7, 31, 15, 31} |
| O1/model1/5 | `aes/aes.c:inv_shift_rows` | unsupported | different | fail | differs in pointer outputs s={7, 0, 23, 1, 3, 127, 7, 0, 75, 1, 7, 0, 7, 128, 3, 1, 111, 39, 23, 119, 95, 23, 31, 47, 47, 7, 7, 15, 103, 175, 223, 55} |
| O1/model1/8 | `aes/aes.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/9 | `aes/aes.c:mix_columns` | unsupported | different | fail | differs in pointer outputs s={128, 40, 136, 1, 113, 40, 18, 20, 97, 80, 142, 254, 11, 40, 151, 248, 15, 15, 7, 7, 23, 31, 71, 7, 31, 7, 7, 39, 15, 15, 7, 79} |
| O1/model1/10 | `aes/aes.c:shift_rows` | unsupported | bounded | pass |   |
| O1/model1/24 | `audio-codec/audio-codec.c:decode` | unsupported | different | fail | differs in pointer outputs out={0, 0, 0, 13312}, in={190, 1, 1, 1}, len=3 |
| O1/model1/45 | `bit-kernels/bit-kernels.c:count_bits_kernighan` | bounded | proven | pass |   |
| O1/model1/46 | `bit-kernels/bit-kernels.c:count_bits_naive` | bounded | proven | pass |   |
| O1/model1/47 | `bit-kernels/bit-kernels.c:count_bits_parallel` | proven | proven | pass |   |
| O1/model1/49 | `bit-kernels/bit-kernels.c:main` | unsupported | inconclusive | build-fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/51 | `blake2b/blake2b.c:G` | unsupported | different | fail | differs in pointer outputs v={72348964619354113, 18380970785211748941, 5242035497545833293, 15463524639067402635}, a=2, b=1, c=2, d=3, x=5319982578884113627, y=1137269544107270143 |
| O1/model1/54 | `blake2b/blake2b.c:test` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/61 | `boyer-moore-search/boyer-moore-search.c:search` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/64 | `bubble-sort/bubble-sort.c:print_data` | unsupported | inconclusive | pass | timeout  |
| O1/model1/77 | `checkers/functions.c:board_cost` | unsupported | unsupported | pass | parameter type not modelled: unsigned char (*)[8]  |
| O1/model1/85 | `checkers/functions.c:min` | proven | proven | pass |   |
| O1/model1/86 | `checkers/functions.c:movable_checker` | proven | proven | pass |   |
| O1/model1/88 | `checkers/functions.c:outside_of_board` | unsupported | proven | pass |   |
| O1/model1/90 | `checkers/functions.c:print_error_message` | unsupported | inconclusive | pass | native difference (differs in globals), but its validity under C semantics was not established: sema error_code=3 |
| O1/model1/92 | `cipher/cipher.c:decipher` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/97 | `connect4-minimax/connect4-minimax.c:board_full` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O1/model1/98 | `connect4-minimax/connect4-minimax.c:check_win` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O1/model1/99 | `connect4-minimax/connect4-minimax.c:evaluate_window` | unsupported | bounded | pass |   |
| O1/model1/100 | `connect4-minimax/connect4-minimax.c:get_next_open_row` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/102 | `connect4-minimax/connect4-minimax.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/103 | `connect4-minimax/connect4-minimax.c:make_move` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/104 | `connect4-minimax/connect4-minimax.c:minimax` | unsupported | unsupported | fail | parameter type not modelled: int (*)[7]  |
| O1/model1/105 | `connect4-minimax/connect4-minimax.c:play_game` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/107 | `connect4-minimax/connect4-minimax.c:score_position` | unsupported | unsupported | fail | parameter type not modelled: int (*)[7]  |
| O1/model1/108 | `connect4-minimax/connect4-minimax.c:terminal_score` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O1/model1/109 | `connect4-minimax/connect4-minimax.c:undo_move` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O1/model1/119 | `distinctness/distinctness.c:isDistinct` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/123 | `fft-int/fft-int.c:fix_loud` | unsupported | bounded | pass |   |
| O1/model1/126 | `flood-fill/flood-fill.c:printMatrix` | unsupported | unsupported | pass | parameter type not modelled: char (*)[10]  |
| O1/model1/127 | `frac-calc/frac-calc.c:avaliatokens` | unsupported | unsupported | fail | parameter type not modelled: char **  |
| O1/model1/128 | `frac-calc/frac-calc.c:calcula` | unsupported | inconclusive | pass | timeout  |
| O1/model1/130 | `frac-calc/frac-calc.c:divtokens` | unsupported | inconclusive | fail | timeout  |
| O1/model1/132 | `frac-calc/frac-calc.c:help` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/134 | `frac-calc/frac-calc.c:misto` | unsupported | bounded | pass |   |
| O1/model1/135 | `frac-calc/frac-calc.c:print` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/136 | `frac-calc/frac-calc.c:simplifica` | unsupported | inconclusive | pass | timeout  |
| O1/model1/137 | `fuzzy-match/fuzzy-match.c:fuzzy_match` | unsupported | inconclusive | fail | timeout  |
| O1/model1/140 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | unsupported | bounded | fail |   |
| O1/model1/142 | `fy-shuffle/fy-shuffle.c:print` | unsupported | bounded | pass |   |
| O1/model1/144 | `gcd-list/gcd-list.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/148 | `grad-descent/grad-descent.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/153 | `graph-tests/graph-tests.c:bfs_test` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model1/163 | `graph-tests/graph-tests.c:link_list` | unsupported | proven | pass |   |
| O1/model1/164 | `graph-tests/graph-tests.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/167 | `graph-tests/graph-tests.c:towers` | unsupported | bounded | pass |   |
| O1/model1/179 | `huff-encode/huff-encode.c:encodeString` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/186 | `idct-alg/idct-alg.c:idct_2d` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/187 | `idct-alg/idct-alg.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model1/188 | `idct-alg/idct-alg.c:print_matrix` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/198 | `kadane/kadane.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/199 | `kepler/kepler.c:J` | unsupported | inconclusive | pass | timeout  |
| O1/model1/201 | `kepler/kepler.c:binary` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O1/model1/202 | `kepler/kepler.c:e_series` | unsupported | different | pass | differs in return value bytes[0:]=00000000000000000000000000000000000000000000100000000000 |
| O1/model1/206 | `knapsack/knapsack.c:knapSack` | unsupported | unsupported | pass | parameter type not modelled: int (*)[251]  |
| O1/model1/209 | `knights-tour/knights-tour.c:printSolution` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/210 | `knights-tour/knights-tour.c:solveKT` | unsupported | inconclusive | pass | timeout  |
| O1/model1/211 | `knights-tour/knights-tour.c:solveKTUtil` | unsupported | unsupported | pass | parameter type not modelled: int (*)[5]  |
| O1/model1/224 | `life/life.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/226 | `longdiv/longdiv.c:cut_off` | unsupported | unsupported | pass | return type not modelled: char *  |
| O1/model1/227 | `longdiv/longdiv.c:isgte` | unsupported | bounded | pass |   |
| O1/model1/229 | `longdiv/longdiv.c:sbc` | unsupported | unsupported | fail | return type not modelled: char *  |
| O1/model1/230 | `longdiv/longdiv.c:splice` | unsupported | unsupported | pass | return type not modelled: char *  |
| O1/model1/232 | `longdiv/longdiv.c:times_digit` | unsupported | unsupported | pass | return type not modelled: char *  |
| O1/model1/233 | `lu-decomp/lu-decomp.c:lu_decomposition` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/234 | `lu-decomp/lu-decomp.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model1/236 | `lz-compress/lz-compress.c:lz77_decompress` | unsupported | inconclusive | fail | timeout  |
| O1/model1/238 | `mandelbrot/mandelbrot.c:main` | unsupported | unsupported | pass | signatures differ (return int vs void)  |
| O1/model1/243 | `mersenne/mersenne.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/249 | `minspan/minspan.c:initializeData` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/250 | `minspan/minspan.c:main` | unsupported | inconclusive | pass | out of memory (3 GB limit)  |
| O1/model1/251 | `minspan/minspan.c:minSpanTree` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/252 | `minspan/minspan.c:minVal` | unsupported | bounded | pass |   |
| O1/model1/254 | `murmur-hash/murmur-hash.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/255 | `murmur-hash/murmur-hash.c:murmurhash` | unsupported | different | fail | differs in return value key={-20, 48, 27, -122}, len=2, seed=400564267 |
| O1/model1/256 | `n-queens/n-queens.c:is_safe` | unsupported | bounded | pass |   |
| O1/model1/266 | `parrondo/parrondo.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/267 | `parrondo/parrondo.c:play_c` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/269 | `pascal/pascal.c:num_digits` | bounded | proven | pass |   |
| O1/model1/270 | `pascal/pascal.c:print_centered` | unsupported | inconclusive | pass | timeout  |
| O1/model1/274 | `primal-test/primal-test.c:split_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O1/model1/280 | `qsort-demo/qsort-demo.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model1/290 | `qsort-test/qsort-test.c:print_array` | unsupported | bounded | pass |   |
| O1/model1/297 | `rabinkarp-search/rabinkarp-search.c:search` | unsupported | different | pass | differs in pointer outputs txt={0, 0, 0, 32}, n=4, pat={-128, 0, 0, 33}, m=4, ret={0, 0, 0, 1} |
| O1/model1/298 | `rand-test/rand-test.c:bad_rand` | inconclusive | different | fail | differs in return value  |
| O1/model1/313 | `rho-factor/rho-factor.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/314 | `rho-factor/rho-factor.c:multiplication_modulo` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/318 | `rsa-cipher/rsa-cipher.c:mod_inverse` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/319 | `rsa-cipher/rsa-cipher.c:mod_pow` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/320 | `rsa-cipher/rsa-cipher.c:print_hex_int128` | unsupported | different | fail | differs in globals bytes[0:]=00000000000000000000000000000000 |
| O1/model1/328 | `shortest-path/shortest-path.c:printSolution` | unsupported | unsupported | pass | parameter type not modelled: int (*)[8]  |
| O1/model1/333 | `spirograph/spirograph.c:test` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/335 | `sudoku-solver/sudoku-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model1/338 | `tetris-sim/tetris-sim.c:aggregate_height` | unsupported | bounded | pass |   |
| O1/model1/340 | `tetris-sim/tetris-sim.c:bumpiness` | unsupported | bounded | pass |   |
| O1/model1/342 | `tetris-sim/tetris-sim.c:clear_lines` | unsupported | unsupported | fail | parameter type not modelled: int (*)[10]  |
| O1/model1/343 | `tetris-sim/tetris-sim.c:count_holes` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O1/model1/344 | `tetris-sim/tetris-sim.c:evaluate_board` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O1/model1/345 | `tetris-sim/tetris-sim.c:get_column_heights` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O1/model1/348 | `tetris-sim/tetris-sim.c:print_board` | unsupported | unsupported | fail | parameter type not modelled: int (*)[10]  |
| O1/model1/350 | `tiny-NN/tiny-NN.c:fillArrayNull` | unsupported | bounded | pass |   |
| O1/model1/351 | `tiny-NN/tiny-NN.c:fillArrayRand` | unsupported | bounded | pass |   |
| O1/model1/352 | `tiny-NN/tiny-NN.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/359 | `topo-sort/topo-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/362 | `totient/totient.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O1/model1/364 | `totient/totient.c:phi` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model1/365 | `totient/totient.c:phiphi` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O1/model1/378 | `weekday/weekday.c:main` | unsupported | unsupported | pass | parameter type not modelled: char **  |
| O2/model1/4 | `aes/aes.c:gf256_mul2` | proven | proven | pass |   |
| O2/model1/5 | `aes/aes.c:inv_mix_columns` | unsupported | different | fail | differs in pointer outputs s={186, 67, 72, 44, 218, 123, 204, 97, 19, 27, 227, 251, 165, 242, 227, 198, 143, 15, 159, 199, 15, 135, 23, 23, 7, 7, 15, 31, 39, 7, 23, 239} |
| O2/model1/6 | `aes/aes.c:inv_shift_rows` | unsupported | different | fail | differs in pointer outputs s={7, 0, 23, 1, 3, 127, 7, 0, 75, 1, 7, 0, 7, 128, 3, 1, 111, 39, 23, 119, 95, 23, 31, 47, 47, 7, 7, 15, 103, 175, 223, 55} |
| O2/model1/9 | `aes/aes.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/10 | `aes/aes.c:mix_columns` | unsupported | different | fail | differs in pointer outputs s={104, 128, 8, 224, 70, 214, 184, 80, 187, 211, 28, 76, 255, 1, 255, 255, 135, 23, 7, 79, 247, 135, 39, 71, 39, 15, 7, 231, 199, 23, 143, 7} |
| O2/model1/11 | `aes/aes.c:shift_rows` | unsupported | bounded | pass |   |
| O2/model1/44 | `bit-kernels/bit-kernels.c:count_bits_parallel` | proven | proven | pass |   |
| O2/model1/46 | `bit-kernels/bit-kernels.c:main` | unsupported | inconclusive | build-fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/47 | `blake2b/blake2b.c:F` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/48 | `blake2b/blake2b.c:G` | unsupported | different | fail | differs in pointer outputs v={10264615989358804974, 15685437064448396738, 731790803211246279, 6473585927144152224}, a=2, b=3, c=0, d=1, x=711687569052913878, y=10178908890801447440 |
| O2/model1/49 | `blake2b/blake2b.c:blake2b` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/57 | `boyer-moore-search/boyer-moore-search.c:search` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/60 | `bubble-sort/bubble-sort.c:print_data` | unsupported | inconclusive | pass | timeout  |
| O2/model1/75 | `checkers/functions.c:check_move_error_1_to_5` | unsupported | unsupported | pass | parameter type not modelled: unsigned char (*)[8]  |
| O2/model1/82 | `checkers/functions.c:min` | proven | proven | pass |   |
| O2/model1/83 | `checkers/functions.c:movable_checker` | proven | proven | pass |   |
| O2/model1/86 | `checkers/functions.c:print_error_message` | unsupported | bounded | pass |   |
| O2/model1/88 | `cipher/cipher.c:decipher` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/92 | `connect4-minimax/connect4-minimax.c:board_full` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O2/model1/93 | `connect4-minimax/connect4-minimax.c:check_win` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/94 | `connect4-minimax/connect4-minimax.c:evaluate_window` | unsupported | bounded | pass |   |
| O2/model1/95 | `connect4-minimax/connect4-minimax.c:get_next_open_row` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/97 | `connect4-minimax/connect4-minimax.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/98 | `connect4-minimax/connect4-minimax.c:make_move` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/99 | `connect4-minimax/connect4-minimax.c:minimax` | unsupported | unsupported | fail | parameter type not modelled: int (*)[7]  |
| O2/model1/100 | `connect4-minimax/connect4-minimax.c:play_game` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/101 | `connect4-minimax/connect4-minimax.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/102 | `connect4-minimax/connect4-minimax.c:score_position` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/103 | `connect4-minimax/connect4-minimax.c:terminal_score` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O2/model1/104 | `connect4-minimax/connect4-minimax.c:undo_move` | unsupported | unsupported | pass | parameter type not modelled: int (*)[7]  |
| O2/model1/114 | `distinctness/distinctness.c:isDistinct` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/118 | `fft-int/fft-int.c:fix_loud` | unsupported | different | pass | equivalent within the bounds (pointer parameter 0 is NULL or points to a buffer of 32 elements; poin loud={176,155,208,229,178,61,113,183,142,113,133,212,67,187,158,77,115,103,11,91,249,218,177,130,217,76,174,107,135,212,123,105,183,210,103,85,251,148,123,65,137,254,99,81,121,239,76,142,55,71,1,221,14,190,107,223,168,153,48,116,66,158,157,196,77,187,24,148,241,42,220,19,201,92,202,93,137,114,50,72,26,128,253,194,43,245,166,23,197,78,118,62,120,72,68,86,192,153,112,240,93,9,247,168,215,86,22,232,177,138,209,246,197,20,0,56,96,90,52,0,62,176,221,190,147,146,89,165,158,249,194,237,154,25,241,130,195,2,124,144,59,239,26,28,118,38,218,69,39,117,29,139,42,248,87,243,10,112,202,135,0,52,102,72,198,171,38,116,8,38,208,55,83,69,255,22,130,101,79,25,213,236,91,23,93,73,31,143,228,83,187,226,119,19,149,212,61,161,32,56,10,154,121,57,221,218,153,144,167,94,32,166,199,178,103,205,198,129,22,222,229,170,103,97,155,178,75,189,94,84,230,169,204,135,12,54,234,127,19,129,130,113,199,150,97,9,13,11,239,40,96,172,59,207,46,104}, fr={28,168,127,177,248,57,79,15,127,163,200,5,27,219,174,149,254,27,23,177,138,41,197,96,212,91,239,166,31,247,240,209,120,16,154,143,118,204,57,41,71,39,5,223,240,9,41,133,128,31,15,17,107,125,103,139,88,96,246,5,83,3,109,9,185,226,247,78,2,208,47,23,3,7,211,226,59,101,9,185,78,206,83,215,56,84,18,84,136,103,111,27,123,201,70,198,151,130,191,244,227,46,96,6,236,227,104,62,192,173,106,34,48,208,59,69,121,19,175,48,38,20,198,129,244,215,150,13,219,164,9,201,220,121,63,63,21,39,59,79,195,166,229,180,195,190,19,171,6,26,138,133,146,253,226,31,163,176,233,212,155,44,10,176,37,193,40,248,17,81,179,42,156,209,86,200,171,60,186,213,200,45,201,108,184,203,102,54,222,109,215,174,189,34,12,198,225,128,175,36,244,75,175,228,139,48,158,43,225,140,179,202,65,199,128,15,71,15,115,217,156,225,90,156,41,183,108,4,110,2,190,175,160,181,224,125,95,111,123,117,197,92,234,213,160,81,33,53,95,119,123,45,111,231,240,149}, fi={178,49,119,81,157,16,60,254,39,161,194,11,87,67,47,71,19,7,167,252,27,43,91,109,95,39,139,160,203,146,77,87,237,90,98,80,244,29,239,36,232,161,160,231,186,167,180,3,249,220,197,124,134,245,104,26,138,63,209,96,88,12,246,67,251,250,205,178,199,104,130,69,101,95,1,21,143,122,110,54,0,192,51,243,190,95,203,20,166,119,51,215,82,208,31,65,71,73,27,9,39,163,84,252,83,197,170,179,34,168,119,71,39,91,123,37,141,80,228,151,32,110,66,110,66,238,181,98,112,50,76,48,124,210,91,23,233,154,151,228,3,153,248,191,234,45,159,68,54,150,237,60,54,82,14,102,242,61,87,251,152,249,180,217,166,129,132,131,130,141,182,89,65,157,248,81,237,124,250,149,100,138,49,151,146,163,160,39,141,30,12,210,1,93,11,185,138,17,29,109,237,92,226,159,242,225,130,191,204,153,86,44,166,45,27,241,72,52,2,154,53,205,220,145,92,122,214,27,65,87,63,179,14,8,246,5,39,91,121,235,136,41,225,248,105,129,56,226,81,55,239,36,222,201,8,32}, n=4, scale_shift=0 |
| O2/model1/121 | `flood-fill/flood-fill.c:printMatrix` | unsupported | unsupported | pass | parameter type not modelled: char (*)[10]  |
| O2/model1/122 | `frac-calc/frac-calc.c:avaliatokens` | unsupported | unsupported | fail | parameter type not modelled: char **  |
| O2/model1/123 | `frac-calc/frac-calc.c:calcula` | unsupported | inconclusive | pass | timeout  |
| O2/model1/125 | `frac-calc/frac-calc.c:divtokens` | unsupported | inconclusive | fail | timeout  |
| O2/model1/127 | `frac-calc/frac-calc.c:help` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/129 | `frac-calc/frac-calc.c:misto` | unsupported | different | fail | equivalent within the bounds (pointer parameter 1 is NULL or points to a buffer of 4 elements; globa mist=1, frac={130,103,9,129,36,234,181,220,37,231,130,179,162,37,89,73,67,133,40,162,207,204,129,26,138,21,239,106,128,191,32,70,96,186,185,140,83,19,253,12,240,123,237,0,42,76,142,29,105,233,84,102,12,194,163,22,28,76,250,185,126,130,119,181,38,6,104,82,192,59,203,234,47,21,217,204,57,53,185,84,8,98,160,255,96,120,88,50,148,77,41,247,70,156,121,47,243,150,201,74,140,29,131,64,18,0,26,16,14,142,77,219,22,132,101,251,24,44,22,12,20,126,38,148,49,47,131,198,45,119,11,199,160,83,179,36,50,176,243,124,240,163,98,132,105,227,202,9,181,154,37,43,27,147,204,129,78,202,245,170,139,190,103,121,77,247,218,193,144,157,54,134,81,245,230,3,93,81,15,81,73,139,234,171,66,182,171,126,96,208,99,89,13,119,217,80,250,221,82,216,205,62,86,92,138,121,5,75,129,160,235,182,131,168,167,154,189,50,166,205,60,80,212,215,246,215,46,68,246,241,6,234,215,182,29,171,64,64,160,181,64,166,141,146,9,79,109,241,240,25,249,60,80,40,2,14}, i=4 |
| O2/model1/130 | `frac-calc/frac-calc.c:print` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/131 | `frac-calc/frac-calc.c:simplifica` | unsupported | inconclusive | pass | timeout  |
| O2/model1/132 | `fuzzy-match/fuzzy-match.c:fuzzy_match` | unsupported | inconclusive | fail | timeout  |
| O2/model1/135 | `fy-shuffle/fy-shuffle.c:fy_shuffle` | unsupported | bounded | fail |   |
| O2/model1/137 | `fy-shuffle/fy-shuffle.c:print` | unsupported | bounded | pass |   |
| O2/model1/139 | `gcd-list/gcd-list.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/143 | `grad-descent/grad-descent.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/159 | `graph-tests/graph-tests.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/162 | `graph-tests/graph-tests.c:towers` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model1/163 | `graph-tests/graph-tests.c:towers_test` | unsupported | proven | pass |   |
| O2/model1/174 | `huff-encode/huff-encode.c:encodeString` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/181 | `idct-alg/idct-alg.c:idct_2d` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/182 | `idct-alg/idct-alg.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model1/183 | `idct-alg/idct-alg.c:print_matrix` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/193 | `kadane/kadane.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/194 | `kepler/kepler.c:J` | unsupported | inconclusive | pass | timeout  |
| O2/model1/196 | `kepler/kepler.c:binary` | unsupported | inconclusive | fail | cbmc: Out of memory  |
| O2/model1/197 | `kepler/kepler.c:e_series` | unsupported | different | pass | differs in return value bytes[0:]=00000000000000000000000000000000000000000000100000000000 |
| O2/model1/201 | `knapsack/knapsack.c:knapSack` | unsupported | unsupported | pass | parameter type not modelled: int (*)[251]  |
| O2/model1/204 | `knights-tour/knights-tour.c:printSolution` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/205 | `knights-tour/knights-tour.c:solveKT` | unsupported | inconclusive | build-fail | timeout  |
| O2/model1/219 | `life/life.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/221 | `longdiv/longdiv.c:cut_off` | unsupported | unsupported | pass | return type not modelled: char *  |
| O2/model1/224 | `longdiv/longdiv.c:splice` | unsupported | unsupported | pass | return type not modelled: char *  |
| O2/model1/226 | `longdiv/longdiv.c:times_digit` | unsupported | unsupported | pass | return type not modelled: char *  |
| O2/model1/227 | `lu-decomp/lu-decomp.c:lu_decomposition` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/228 | `lu-decomp/lu-decomp.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model1/230 | `lz-compress/lz-compress.c:lz77_decompress` | unsupported | inconclusive | fail | timeout  |
| O2/model1/232 | `mandelbrot/mandelbrot.c:main` | unsupported | unsupported | fail | signatures differ (return int vs void)  |
| O2/model1/237 | `mersenne/mersenne.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/243 | `minspan/minspan.c:initializeData` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/244 | `minspan/minspan.c:main` | unsupported | inconclusive | pass | out of memory (3 GB limit)  |
| O2/model1/245 | `minspan/minspan.c:minSpanTree` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/246 | `minspan/minspan.c:minVal` | unsupported | bounded | pass |   |
| O2/model1/248 | `murmur-hash/murmur-hash.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/249 | `murmur-hash/murmur-hash.c:murmurhash` | unsupported | different | fail | differs in return value key={9, 64, -121, -84}, len=4, seed=2051426227 |
| O2/model1/250 | `n-queens/n-queens.c:is_safe` | unsupported | bounded | pass |   |
| O2/model1/261 | `parrondo/parrondo.c:play_c` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/263 | `pascal/pascal.c:num_digits` | bounded | proven | pass |   |
| O2/model1/264 | `pascal/pascal.c:print_centered` | unsupported | inconclusive | pass | timeout  |
| O2/model1/268 | `primal-test/primal-test.c:split_int` | unsupported | unsupported | pass | the two versions define different globals  |
| O2/model1/274 | `qsort-demo/qsort-demo.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model1/291 | `rabinkarp-search/rabinkarp-search.c:search` | unsupported | bounded | pass |   |
| O2/model1/292 | `rand-test/rand-test.c:bad_rand` | inconclusive | different | fail | differs in return value  |
| O2/model1/304 | `rho-factor/rho-factor.c:factor` | unsupported | unsupported | fail | return type not modelled: unsigned long *  |
| O2/model1/305 | `rho-factor/rho-factor.c:factor_worker` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/306 | `rho-factor/rho-factor.c:main` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/312 | `rsa-cipher/rsa-cipher.c:print_hex_int128` | unsupported | different | fail | differs in globals bytes[0:]=00000000000000000000000000000000 |
| O2/model1/325 | `spirograph/spirograph.c:test` | unsupported | inconclusive | fail | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/327 | `sudoku-solver/sudoku-solver.c:main` | unsupported | inconclusive | pass | cbmc: Out of memory  |
| O2/model1/330 | `tetris-sim/tetris-sim.c:aggregate_height` | unsupported | bounded | pass |   |
| O2/model1/332 | `tetris-sim/tetris-sim.c:bumpiness` | unsupported | bounded | pass |   |
| O2/model1/334 | `tetris-sim/tetris-sim.c:clear_lines` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/335 | `tetris-sim/tetris-sim.c:count_holes` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/336 | `tetris-sim/tetris-sim.c:evaluate_board` | unsupported | unsupported | fail | parameter type not modelled: int (*)[10]  |
| O2/model1/337 | `tetris-sim/tetris-sim.c:get_column_heights` | unsupported | unsupported | pass | parameter type not modelled: int (*)[10]  |
| O2/model1/340 | `tetris-sim/tetris-sim.c:print_board` | unsupported | unsupported | fail | signatures differ (parameters)  |
| O2/model1/342 | `tiny-NN/tiny-NN.c:fillArrayRand` | unsupported | bounded | pass |   |
| O2/model1/350 | `topo-sort/topo-sort.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/353 | `totient/totient.c:main` | unsupported | inconclusive | pass | vacuous: no execution of the original reaches the comparison within the modelled inputs and bounds (  |
| O2/model1/354 | `totient/totient.c:phi` | unsupported | inconclusive | fail | cbmc: Out of memory  |
