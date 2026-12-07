"""Results are rechecked from arbitrary entry values of mutable globals: a proof that holds from every entry state
says so; a difference that needs a non-initial state is reported in the note with those entry values."""
import shutil

import pytest

from mcdc import cbmc_equiv as C

pytestmark = pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")

OLD = """const int tab[4] = {3, 1, 4, 1};
int counter;
int bump(int k){ counter += tab[k & 3]; return counter; }
int stepc(void){ return ++counter; }
"""
NEW = """const int tab[4] = {3, 1, 4, 1};
int counter;
int bump(int k){ counter = counter + tab[k % 4 < 0 ? (k % 4) + 4 : k % 4]; return counter; }
int stepc(void){ if (counter > 100) counter = 0; return ++counter; }
"""


def _pair(tmp_path):
    a, b = tmp_path / "a.c", tmp_path / "b.c"
    a.write_text(OLD)
    b.write_text(NEW)
    return str(a), str(b)


def test_proof_from_every_entry_state(tmp_path):
    r = C.check(*_pair(tmp_path), "bump", timeout=120)
    assert r.verdict == "proven"
    assert any("arbitrary values" in a for a in r.assumptions)
    assert not any(a.startswith("globals start at their initial values") for a in r.assumptions)


def test_difference_only_from_other_entry_state(tmp_path):
    r = C.check(*_pair(tmp_path), "stepc", timeout=120)
    assert r.verdict == "proven"  # from the program's initial globals the two agree
    assert any("globals start at their initial values" in a for a in r.assumptions)
    assert "holds only from the program's initial globals" in r.note and "entry counter=" in r.note
    assert r.entry_counterexample


def test_entry_check_can_be_disabled(tmp_path):
    r = C.check(*_pair(tmp_path), "stepc", timeout=120, entry_check=False)
    assert r.verdict == "proven" and not r.note


def test_out_of_memory_message_is_inconclusive(monkeypatch, tmp_path):
    from mcdc import cbmc_equiv
    monkeypatch.setattr(cbmc_equiv, "_cbmc", lambda *a, **k: ([{"messageType": "ERROR", "messageText": "Out of memory"}], None))
    monkeypatch.setattr(cbmc_equiv, "_status", lambda msgs: ({}, ["Out of memory"], set()))
    o, n = tmp_path / "o.c", tmp_path / "n.c"
    o.write_text("int f(int x) { return x + 1; }\n")
    n.write_text("int f(int x) { return 1 + x; }\n")
    r = cbmc_equiv.check(str(o), str(n), "f", unwind=4, timeout=30)
    assert r.verdict == "inconclusive" and "Out of memory" in r.note
