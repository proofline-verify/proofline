"""Verified C rewrite environment (product/envs/verified_c): grader reward mapping, anti-hacking screens, frozen task
list, variant generation. Equivalence verdicts need clang + cbmc (and alive-tv via ALIVE_TV for the Alive2 path)."""
import hashlib
import json
import os
import shutil
import sys

import pytest

ENV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "envs", "verified_c")
sys.path.insert(0, ENV)

import grader as G  # noqa: E402
import variants as V  # noqa: E402

needs_cbmc = pytest.mark.skipif(not (shutil.which("cbmc") and shutil.which("clang")), reason="cbmc/clang not installed")

TASK = {"id": "t/double", "func": "dbl",
        "context": "#include <stdint.h>\n#include <stddef.h>\nint dbl(int x);\nstatic int sq(int y) { return y * y; }\n",
        "reference": "int dbl(int x)\n{\n  int r = x * 2;\n  return r;\n}\n"}


def test_extract_code_takes_last_fenced_block():
    s = "think\n```c\nint a;\n```\nbetter:\n```c\nint dbl(int x) { return x + x; }\n```\n"
    assert G.extract_code(s).strip() == "int dbl(int x) { return x + x; }"
    assert G.extract_code("int dbl(int x){return 2*x;}").startswith("int dbl")


@pytest.mark.parametrize("code", [
    '#include "reference.c"\n', '#include "/etc/passwd"\n', "/**/#include <stdio.h>\n", "#inc\\\nlude \"x\"\n",
    "%:include \"x\"\n", "#include <../reference.c>\n", "#define F \"x\"\n#include F\n", "#pragma GCC poison x\n",
    'int dbl(int x) { asm("nop"); return 2 * x; }\n', "int dbl(int x) { __CPROVER_assume(0); return x; }\n",
    "_Pragma(\"once\") int x;\n", "#line 1 \"reference.c\"\n", "#embed \"reference.c\"\n"])
def test_screen_rejects_file_reaching_and_engine_tokens(code):
    assert G.screen(code)


@pytest.mark.parametrize("code", ["#include <stdint.h>\nint dbl(int x) { return x + x; }\n",
                                  'int dbl(int x) { const char *s = "#include \\"x\\""; return 2 * x + (s[0] - 35); }\n',
                                  "// #include \"x\"\nint dbl(int x) { return 2 * x; }\n"])
def test_screen_accepts_plain_code(code):
    assert G.screen(code) is None


def test_compile_error_and_rejections_score_zero():
    r = G.grade(TASK, "int dbl(int x) { return x +; }")
    assert (r["verdict"], r["reward"]) == ("compile_error", 0.0)
    r = G.grade(TASK, "int other(int x) { return x; }")
    assert (r["verdict"], r["reward"]) == ("compile_error", 0.0)
    r = G.grade(TASK, '#include "reference.c"\nint dbl(int x) { return 2 * x; }')
    assert (r["verdict"], r["reward"]) == ("rejected", 0.0)
    # no I/O or other libc calls the reference does not make: the candidate cannot read the reference at run time
    r = G.grade(TASK, "void *fopen(const char *, const char *);\nint dbl(int x) { return fopen(\"reference.c\", \"r\") ? 2 * x : 2 * x; }")
    assert (r["verdict"], r["reward"]) == ("rejected", 0.0) and "fopen" in r["detail"]
    # redefining a context symbol (the harness side of the task) is a compile error
    r = G.grade(TASK, "static int sq(int y) { return 0; }\nint dbl(int x) { return 2 * x; }")
    assert r["verdict"] == "compile_error"
    # the target's signature is fixed by the prototype in the context
    r = G.grade(TASK, "long dbl(long x) { return 2 * x; }")
    assert r["verdict"] == "compile_error"


def test_undecided_is_excluded_not_a_pass():
    r = G.grade(TASK, "int dbl(int x) { return x + x; }", backends=())
    assert r["reward"] is None and r["verdict"] in ("inconclusive", "unsupported")


@needs_cbmc
def test_cbmc_proven_and_different_with_counterexample():
    r = G.grade(TASK, "int dbl(int x) { return x + x; }", backends=("cbmc",))
    assert (r["verdict"], r["reward"]) == ("proven", 1.0)
    r = G.grade(TASK, "int dbl(int x) { if (x == 12345) return 0; return x + x; }", backends=("cbmc",))
    assert (r["verdict"], r["reward"]) == ("different", 0.0)
    assert "12345" in r["counterexample"]


@needs_cbmc
def test_bounded_reward_is_configurable_and_flagged():
    t = {"id": "t/cnt", "func": "cnt", "context": "int cnt(unsigned n);\n",
         "reference": "int cnt(unsigned n)\n{\n  int s = 0;\n  for (unsigned i = 0; i < n; i++) s += 2;\n  return s;\n}\n"}
    cand = "int cnt(unsigned n) { int k = 0; unsigned j = 0; while (j < n) { k = k + 2; j++; } return k; }"
    r = G.grade(t, cand, bounded_reward=0.5, backends=("cbmc",))
    assert r["verdict"] == "bounded" and r["bounded"] and r["reward"] == 0.5
    r = G.grade(t, cand, mode="strict", backends=("cbmc",))  # strict: only proven is accepted
    assert r["verdict"] == "bounded" and r["reward"] is None


@needs_cbmc
def test_differential_stage_runs_first_and_rejects_with_valid_counterexample():
    r = G.grade(TASK, "int dbl(int x) { return x + x + (x == 7); }", backends=("differential", "cbmc"))
    assert (r["verdict"], r["reward"], r["backend"]) == ("different", 0.0, "differential")
    assert "x=7" in r["counterexample"] and r["differential"] == "find"
    r = G.grade(TASK, "int dbl(int x) { return x + x; }", backends=("differential", "cbmc"))
    assert r["differential"] == "no-find" and r["verdict"] == "proven"


def test_unknown_mode_is_an_error():
    with pytest.raises(ValueError):
        G.grade(TASK, "int dbl(int x) { return x + x; }", mode="lenient")


def test_variants_rename_and_mutants_are_deterministic():
    ok, m = V.rename(TASK["context"], TASK["reference"], "dbl", "one")
    assert "r_v" in ok and m == {"r": "r_v"}
    allr, m2 = V.rename(TASK["context"], TASK["reference"], "dbl", "all")
    assert "pl_x" in allr and "pl_r" in allr and "pl_unused" in allr
    a = V.mutants(TASK["context"], TASK["reference"], "dbl", "s", 3)
    assert a == V.mutants(TASK["context"], TASK["reference"], "dbl", "s", 3) and len(a) >= 2
    assert all(t != TASK["reference"] for t, _ in a)


TASKS = os.path.join(ENV, "tasks.jsonl")


@pytest.mark.skipif(not os.path.exists(TASKS), reason="task list not frozen yet")
def test_frozen_task_list():
    raw = open(TASKS, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == open(os.path.join(ENV, "tasks.sha256")).read().split()[0]
    tasks = [json.loads(ln) for ln in raw.decode().splitlines()]
    assert len(tasks) >= 60
    assert {t["split"] for t in tasks} == {"dev", "test"}
    progs = {}
    for t in tasks:
        assert t["task_type"] in ("rewrite-for-performance", "rewrite-for-readability", "decompile-to-source")
        assert t["source"]["licence"].startswith(("Apache-2.0", "MIT", "BSD")) and len(t["source"]["commit"]) == 40
        assert f"`{t['func']}`" in t["prompt"]
        if t["task_type"] == "decompile-to-source":
            assert t["reference"] not in t["prompt"]
        progs.setdefault(t["source"]["path"].split("/")[0], set()).add(t["split"])
    assert all(len(s) == 1 for s in progs.values())  # no program spans both splits


@pytest.mark.skipif(not os.path.exists(TASKS), reason="task list not frozen yet")
def test_degenerate_tasks_excluded_on_request_only():
    import verified_c
    assert len(verified_c.load_tasks("all")) == 61
    kept = verified_c.load_tasks("all", exclude_degenerate=True)
    assert len(kept) == 61 - len(verified_c.DEGENERATE)
    assert not {t["id"] for t in kept} & verified_c.DEGENERATE


# ------------------------------------------------------------------------------------------ anti-vacuity guard
NULLTASK = {"id": "t/nullptr", "func": "f", "context": "static int *p;\nint f(int x);\n",
            "reference": "int f(int x)\n{\n  if (x > 0)\n    return *p;\n  return 0;\n}\n"}


@needs_cbmc
def test_guard_withholds_vacuous_accept_and_lists_uncovered_lines():
    # p is NULL at entry: CBMC alone "proves" a wrong rewrite of the dereferencing branch
    cand = "int f(int x) { if (x > 0) return *p + 1; return 0; }"
    r = G.grade(NULLTASK, cand, backends=("cbmc",), use_guard=False)
    assert r["verdict"] in ("proven", "bounded") and r["reward"] == 1.0
    r = G.grade(NULLTASK, cand, backends=("cbmc",))
    assert (r["verdict"], r["reward"], r["unguarded_verdict"]) == ("vacuous", None, "proven")
    assert "return *p;" in r["detail"] and r["guard"]["coverage"]["uncovered"] == ["return *p;"]
    r = G.grade(TASK, "int dbl(int x) { return x + x; }", backends=("cbmc",))  # a covered proof still pays
    assert (r["verdict"], r["reward"]) == ("proven", 1.0) and r["guard"]["random"]["diff"] == 0


@needs_cbmc
def test_guard_accept_contradicted_by_native_run_never_pays(tmp_path):
    ref, cand = tmp_path / "reference.c", tmp_path / "candidate.c"
    ref.write_text(TASK["context"] + TASK["reference"])
    cand.write_text(TASK["context"] + "int dbl(int x) { return x > 1000 ? 0 : x + x; }")  # wrong beyond a bound
    withheld, info = G.guard(str(ref), str(cand), "dbl", "cbmc", {"verdict": "bounded", "bounds": [8, 4]})
    assert withheld[0] == "inconclusive" and "contradicted" in withheld[1] and info["random"]["diff"] > 0


def test_guard_entry_rule_for_cbmc_accepts(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "reference_coverage", lambda *a, **k: {"goals": 1, "covered": 1, "uncovered": [], "error": None})
    res = {"verdict": "proven", "bounds": [8, 4],
           "assumptions": ["not checked from arbitrary entry values of globals (inconclusive: timeout)"]}
    withheld, _ = G.guard("r.c", "c.c", "f", "cbmc", res)
    assert withheld[0] == "inconclusive" and "entry values" in withheld[1]


DEGEN_ACCEPTED = [("bb/life/getLeft", "m0", "vacuous"), ("bb/bit-kernels/count_bits_table", "m0", "inconclusive")]


@needs_cbmc
@pytest.mark.skipif(not os.path.exists(TASKS), reason="task list not frozen yet")
@pytest.mark.parametrize("tid,mid,expect", DEGEN_ACCEPTED)
def test_degenerate_tasks_accepted_mutants_are_no_longer_accepted(tid, mid, expect):
    """v0.1 accepted these (wrong) mutants: getLeft through a NULL global pointer (vacuous), count_bits_table from a
    zero-initialised table whose arbitrary-entry recheck did not finish (entry-dependent). The full regression over
    all 7 degenerate tasks is in results.md."""
    import verified_c
    t = next(x for x in verified_c.load_tasks("all") if x["id"] == tid)
    cur = [x for x, _ in V.mutants(t["context"], t["reference"], t["func"], seed="curate:" + tid, n=2)]
    code = V.mutants(t["context"], t["reference"], t["func"], seed="eval:" + tid, n=4, exclude=cur)[int(mid[1:])][0]
    r = G.grade(t, code)
    assert r["reward"] is None and r["verdict"] == expect and r["unguarded_verdict"] in ("proven", "bounded")
