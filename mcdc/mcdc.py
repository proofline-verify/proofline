"""MC/DC objective solver.

Tier 1 — unique-cause MC/DC with C short-circuit don't-cares. For decision D and
condition c, an independence pair (A, B) satisfies: both reach D, outcome(A) !=
outcome(B), c(A) != c(B), c evaluated in both, and every other condition is
unevaluated in at least one vector or holds the same value.

Tier 2 — masking MC/DC (Chilenski): c(A) != c(B), outcome differs, and in each
vector flipping c alone would flip the outcome (c is not masked). Accepted under
DO-178C; reported distinctly so reviewers see which form was used.

If neither exists the objective is classified (unreachable / invariant / coupled),
which is itself review evidence (dead code, defensive logic, requirement gaps).

Encoding: all occurrences of a decision (paths, loop iterations) are folded into
one query per condition via a selector variable per vector.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import z3

from .symexec import FuncModel, tree_evaluated, tree_value


@dataclass
class Objective:
    decision: str
    line: int
    condition: str
    status: str  # covered | covered-masking | infeasible-coupled | unreachable | invariant | unknown
    pair: tuple | None = None
    note: str = ""
    reqs: list = field(default_factory=list)


@dataclass
class Result:
    func: str
    params: list
    tests: list
    objectives: list
    paths: int
    truncated: bool
    stubs: int


def _consts(e, seen):
    out, stack = [], [e]
    while stack:
        x = stack.pop()
        if x.get_id() in seen:
            continue
        seen.add(x.get_id())
        if z3.is_const(x) and x.decl().kind() == z3.Z3_OP_UNINTERPRETED:
            out.append(x)
        else:
            stack.extend(x.children())
    return out


def _signed(v):
    return v - (1 << 32) if v >= (1 << 31) else v


def _flip_leaf(t, c):
    k = t[0]
    if k == "leaf":
        return ("not", t) if t[1] == c else t
    if k == "not":
        return ("not", _flip_leaf(t[1], c))
    return (k, _flip_leaf(t[1], c), _flip_leaf(t[2], c))


def solve(fm: FuncModel, timeout_ms: int = 15000) -> Result:
    seen: set = set()
    syms = {p.sym.get_id(): p.sym for p in fm.params + fm.extra}
    for e in fm.assumptions + [x for d in fm.order for o in d.occurrences for x in [o.pathcond, *o.leaf_vals]]:
        for c in _consts(e, seen):
            syms.setdefault(c.get_id(), c)
    inputs = list(syms.values())
    names = [str(s) for s in inputs]
    base = z3.And(*fm.assumptions) if fm.assumptions else z3.BoolVal(True)
    # every vector must follow one complete, defined execution: paths that would dereference NULL (or otherwise
    # hit undefined behaviour the model prunes) were dropped from fm.finals, so this keeps vectors off them
    finals = getattr(fm, "finals", None)
    if finals:
        base = z3.And(base, z3.Or(*[st.pc for st in finals]))
    tests: list[dict] = []
    objectives: list[Objective] = []

    def vec(tag):
        return [z3.BitVec(f"{s}__{tag}", 32) for s in inputs]

    def copy(e, tag):
        return z3.substitute(e, *zip(inputs, vec(tag)))

    def add_test(t):
        if t in tests:
            return tests.index(t)
        tests.append(t)
        return len(tests) - 1

    def folded(d, tag):
        """(reached, leaves) for one vector over all occurrences via a selector."""
        sel = z3.Int(f"sel_{d.id}_{tag}")
        occ = d.occurrences
        reached = z3.Or(*[z3.And(sel == k, copy(o.pathcond, tag)) for k, o in enumerate(occ)])
        leaves = []
        for i in range(len(d.leaves)):
            expr = copy(occ[-1].leaf_vals[i], tag)
            for k in range(len(occ) - 2, -1, -1):
                expr = z3.If(sel == k, copy(occ[k].leaf_vals[i], tag), expr)
            leaves.append(expr)
        return reached, leaves

    for d in fm.order:
        if not d.occurrences:
            objectives += [Objective(d.id, d.line, lf.text, "unreachable", note="decision never reached within bounds", reqs=d.reqs) for lf in d.leaves]
            continue
        ra, la = folded(d, "A")
        rb, lb = folded(d, "B")
        ea, eb = tree_evaluated(d.tree.t, la), tree_evaluated(d.tree.t, lb)
        outa, outb = tree_value(d.tree.t, la), tree_value(d.tree.t, lb)
        n = len(d.leaves)
        for c in range(n):
            unique = [z3.Or(z3.Not(ea[k]), z3.Not(eb[k]), la[k] == lb[k]) for k in range(n) if k != c]
            masking = [tree_value(_flip_leaf(d.tree.t, c), la) != outa, tree_value(_flip_leaf(d.tree.t, c), lb) != outb]
            obj = None
            for status, extra in (("covered", unique), ("covered-masking", masking)):
                opt = z3.Optimize()
                opt.set("timeout", timeout_ms)
                opt.add(copy(base, "A"), copy(base, "B"), ra, rb, outa != outb, la[c] != lb[c], ea[c], eb[c], *extra)
                for t in tests:  # prefer reuse -> small suites
                    for tag in ("A", "B"):
                        opt.add_soft(z3.And(*[v == (t[nm] & 0xFFFFFFFF) for nm, v in zip(names, vec(tag))]), weight=10)
                for tag in ("A", "B"):  # readable values
                    for v in vec(tag):
                        opt.add_soft(z3.And(v >= -1000, v <= 1000), weight=1)
                r = opt.check()
                if r == z3.sat:
                    m = opt.model()
                    ta = {nm: _signed(m.eval(v, model_completion=True).as_long()) for nm, v in zip(names, vec("A"))}
                    tb = {nm: _signed(m.eval(v, model_completion=True).as_long()) for nm, v in zip(names, vec("B"))}
                    obj = Objective(d.id, d.line, d.leaves[c].text, status, (add_test(ta), add_test(tb)), reqs=d.reqs)
                    break
                if r == z3.unknown:
                    obj = Objective(d.id, d.line, d.leaves[c].text, "unknown", note="solver timeout", reqs=d.reqs)
                    break
            objectives.append(obj or _classify(d, c, base, timeout_ms))

    known = fm.params + fm.extra
    params = [(str(p.sym), p.ctype) for p in known] + [(nm, "stub") for nm in names if nm not in {str(p.sym) for p in known}]
    return Result(fm.name, params, tests, objectives, fm.paths, fm.truncated, fm.stubs)


def _classify(d, c, base, timeout_ms) -> Objective:
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    can = {True: False, False: False}
    for o in d.occurrences:
        ev = tree_evaluated(d.tree.t, o.leaf_vals)[c]
        for want in (True, False):
            if not can[want]:
                s.push()
                s.add(base, o.pathcond, ev, o.leaf_vals[c] == want)
                can[want] = s.check() == z3.sat
                s.pop()
    if not (can[True] or can[False]):
        return Objective(d.id, d.line, d.leaves[c].text, "unreachable",
                         note="condition is never evaluated (always short-circuited on reachable paths)", reqs=d.reqs)
    if not (can[True] and can[False]):
        return Objective(d.id, d.line, d.leaves[c].text, "invariant",
                         note=f"always {'true' if can[True] else 'false'} when evaluated: dead/defensive logic or requirement gap", reqs=d.reqs)
    return Objective(d.id, d.line, d.leaves[c].text, "infeasible-coupled",
                     note="no unique-cause or masking pair exists on reachable paths: coupled with earlier logic; needs justification or restructuring", reqs=d.reqs)
