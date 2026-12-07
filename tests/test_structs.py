"""H5: struct-typed locals (initialiser lists, members), out-parameters written by stubbed callees, and locals
declared without an initialiser that are written before they are read. Same oracle gate as everything else."""
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc.cli import analyze  # noqa: E402

SRC = r"""
typedef struct { unsigned int obj_idx; int type; } token_t;
typedef struct { int count; int flags; struct { int lo; int hi; } range; } info_t;
int get_token(int mode, unsigned int id, token_t *tok);
void release(const token_t *tok);
int query(unsigned int idx, int *count);

/* OSAL pattern: a lookup fills a local token through a pointer, then the token's members drive the logic */
int task_info(unsigned int id, int verbose)
{
    token_t token;
    int rc;
    int count;
    rc = get_token(1, id, &token);
    if (rc == 0) {
        if (token.obj_idx > 16u || token.type != 3) { rc = -2; }
        else if (query(token.obj_idx, &count) == 0 && verbose) { rc = count; }
        release(&token);
    }
    return rc;
}

/* initialiser lists: designated, positional, nested; unmentioned members are zero */
int init_list(int a)
{
    info_t i = { .flags = 2 };
    info_t j = { a, 1, { -5, 5 } };
    token_t *p = &j;
    if (i.count == 0 && j.count > 5 && i.flags == 2 && j.range.hi > j.range.lo) { return 1; }
    return 0;
}

/* declared without initialiser, always written before read: fully analysable */
int written_first(int a)
{
    int rc;
    rc = a * 2;
    if (rc > 4 || rc < -4) { return 1; }
    return 0;
}

/* uninitialised member read on one path: undefined behaviour, must never be reported as verified */
int reads_uninit(int a)
{
    info_t i;
    if (a > 0) { i.count = a; }
    return i.count > 1;
}
"""


@pytest.fixture(scope="module")
def report():
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "structs.c")
        open(p, "w").write(SRC.replace("token_t *p = &j;", ""))
        yield analyze(p)


def test_supported_and_reconciled(report):
    fn = {f["name"]: f for f in report["functions"]}
    assert report["unsupported"] == [], report["unsupported"]
    assert set(fn) == {"task_info", "init_list", "written_first", "reads_uninit"}
    assert report["oracle"]["gaps_unexplained"] == []
    assert report["oracle"]["model_mismatches"] == []
    for name in ("task_info", "init_list", "written_first"):
        assert "oracle_note" not in fn[name], name
        assert all(o["status"] in ("covered", "covered-masking", "invariant") for o in fn[name]["objectives"]), fn[name]["objectives"]


def test_out_parameters_are_inputs(report):
    f = next(f for f in report["functions"] if f["name"] == "task_info")
    names = {n for n, _ in f["params"]}
    assert {"stub_get_token__0__a2__obj_idx", "stub_get_token__0__a2__type", "stub_query__0__a1"} <= names
    assert f["stubbed_callees"] == ["get_token", "query", "release"]


def test_initialiser_semantics(report):
    f = next(f for f in report["functions"] if f["name"] == "init_list")
    # i.count == 0, i.flags == 2 and j.range.hi > j.range.lo are constants: those conditions cannot flip
    by_cond = {o["condition"]: o["status"] for o in f["objectives"]}
    assert by_cond["j.count > 5"] == "covered"
    assert by_cond["i.count == 0"] == by_cond["i.flags == 2"] == "invariant"


def test_uninitialised_read_is_never_verified(report):
    f = next(f for f in report["functions"] if f["name"] == "reads_uninit")
    assert "oracle_note" in f
