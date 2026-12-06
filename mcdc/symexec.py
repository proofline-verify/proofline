"""Bounded symbolic executor for a safety-critical C subset (pycparser AST -> Z3).

Scope (deliberately narrow; widen only when a design partner's code needs it):
  scalar params (int/unsigned/short/char/bool/stdint), locals, = += -= *= etc,
  arithmetic/bitwise/comparison/logical ops, ternary, if/else, return,
  while/for/do with bounded unrolling, calls to unknown functions -> fresh symbols.

Every decision (if/while/for/do/ternary condition, and any &&/|| expression used
as a value) is recorded per path as a Decision occurrence with its leaf
conditions as Z3 Bool terms over the function inputs plus the path condition.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import z3
from pycparser import c_ast, c_parser

BV = 32

TYPE_INFO = {  # name -> (bits, signed)
    "int": (32, True), "signed": (32, True), "signed int": (32, True),
    "unsigned": (32, False), "unsigned int": (32, False),
    "short": (16, True), "unsigned short": (16, False),
    "short int": (16, True), "signed short": (16, True), "unsigned short int": (16, False),
    "char": (8, True), "signed char": (8, True), "unsigned char": (8, False),
    "_Bool": (1, False), "bool": (1, False),
    "int8_t": (8, True), "uint8_t": (8, False), "int16_t": (16, True),
    "uint16_t": (16, False), "int32_t": (32, True), "uint32_t": (32, False),
}

PRELUDE = """
typedef int bool; typedef signed char int8_t; typedef unsigned char uint8_t;
typedef short int16_t; typedef unsigned short uint16_t; typedef int int32_t;
typedef unsigned int uint32_t;
"""


class Unsupported(Exception):
    pass


@dataclass
class Val:
    e: z3.BitVecRef
    signed: bool = True


@dataclass
class Leaf:
    idx: int
    text: str
    node: object


@dataclass
class CondTree:
    """Boolean structure of a decision: ('leaf', i) | ('not', t) | ('and'|'or', a, b)."""
    t: tuple


@dataclass
class Occurrence:
    pathcond: z3.BoolRef
    leaf_vals: list  # list[z3.BoolRef], indexed by leaf idx


@dataclass
class Decision:
    id: str
    line: int
    kind: str
    text: str
    leaves: list
    tree: CondTree
    occurrences: list = field(default_factory=list)
    reqs: list = field(default_factory=list)


@dataclass
class Param:
    name: str
    ctype: str
    bits: int
    signed: bool
    sym: z3.BitVecRef


class FuncModel:
    def __init__(self, func: c_ast.FuncDef, src_lines: list[str], unroll: int = 4, max_paths: int = 4096,
                 typedefs: dict | None = None):
        self.func = func
        self.typedefs = typedefs or {}
        self.name = func.decl.name
        self.src_lines = src_lines
        self.unroll = unroll
        self.max_paths = max_paths
        self.params: list[Param] = []
        self.assumptions: list[z3.BoolRef] = []
        self.decisions: dict[int, Decision] = {}  # keyed by id(node)
        self.order: list[Decision] = []
        self.stubs = 0
        self.truncated = False
        self.paths = 0
        self.ret_type = self._typename(func.decl.type.type)
        self._gen = c_generator()
        self._build_params()

    # ---------- types / params ----------
    def _typename(self, t) -> str:
        if isinstance(t, c_ast.TypeDecl) and isinstance(t.type, c_ast.IdentifierType):
            return " ".join(t.type.names)
        raise Unsupported(f"unsupported type {type(t).__name__}")

    def _tinfo(self, name: str):
        name = resolve_typedef(name, self.typedefs)
        if "long" in name.split():
            # LP64 targets (the clang oracle) make long 64-bit; the engine models 32-bit bit-vectors only.
            raise Unsupported(f"64-bit type '{name}' (engine models <= 32-bit scalars)")
        if name not in TYPE_INFO:
            raise Unsupported(f"unsupported scalar type '{name}'")
        return TYPE_INFO[name]

    def _build_params(self):
        args = self.func.decl.type.args
        if args is None:
            return
        for p in args.params:
            if isinstance(p, c_ast.Typename):  # (void)
                continue
            tn = self._typename(p.type)
            bits, signed = self._tinfo(tn)
            sym = z3.BitVec(p.name, BV)
            if bits == 1:
                self.assumptions.append(z3.Or(sym == 0, sym == 1))
            elif bits < 32:
                if signed:
                    lo, hi = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
                    self.assumptions += [sym >= lo, sym <= hi]
                else:
                    self.assumptions.append(z3.ULE(sym, (1 << bits) - 1))
            self.params.append(Param(p.name, tn, bits, signed, sym))

    # ---------- decisions ----------
    def _decision_for(self, node, kind) -> Decision:
        key = id(node)
        if key in self.decisions:
            return self.decisions[key]
        leaves: list[Leaf] = []

        def build(n):
            if isinstance(n, c_ast.BinaryOp) and n.op in ("&&", "||"):
                return ("and" if n.op == "&&" else "or", build(n.left), build(n.right))
            if isinstance(n, c_ast.UnaryOp) and n.op == "!" and _is_boolish(n.expr):
                return ("not", build(n.expr))
            lf = Leaf(len(leaves), self._gen.visit(n), n)
            leaves.append(lf)
            return ("leaf", lf.idx)

        tree = CondTree(build(node))
        line = node.coord.line if node.coord else 0
        d = Decision(f"{self.name}:D{len(self.order) + 1}", line, kind, self._gen.visit(node), leaves, tree)
        d.reqs = self._reqs_near(line)
        self.decisions[key] = d
        self.order.append(d)
        return d

    def _reqs_near(self, line: int) -> list[str]:
        """Deterministic trace rule: tag on the decision's own line, else the
        function-header tag (comment within 4 lines above the definition)."""
        import re
        pat = r"REQ:\s*([A-Za-z0-9_.\-]+)"
        own = re.findall(pat, self.src_lines[line - 1]) if 0 < line <= len(self.src_lines) else []
        if own:
            return list(dict.fromkeys(own))
        fl = self.func.decl.coord.line if self.func.decl.coord else 1
        hdr, ln = [], fl - 1
        while ln >= 1:  # only the contiguous comment block directly above the definition
            t = self.src_lines[ln - 1].strip()
            if not (t.startswith(("/*", "*", "//")) or t.endswith("*/")):
                break
            hdr += re.findall(pat, t)
            ln -= 1
        return list(dict.fromkeys(hdr))

    # ---------- execution ----------
    def run(self):
        env = {p.name: Val(p.sym, p.signed) for p in self.params}
        start = State(env, z3.And(*self.assumptions) if self.assumptions else z3.BoolVal(True))
        finals = self._exec(self.func.body, [start])
        self.paths = len(finals)
        self.finals = finals
        return self

    def _exec(self, node, states):
        states = [s for s in states if not s.done]
        if not states:
            return []
        if isinstance(node, c_ast.Compound):
            out = states
            for item in node.block_items or []:
                live = [s for s in out if not s.done]
                done = [s for s in out if s.done]
                out = done + self._exec(item, live)
            return out
        if isinstance(node, c_ast.Decl):
            out = []
            for s in states:
                tn = self._typename(node.type)
                bits, signed = self._tinfo(tn)
                if node.init is None:
                    self.stubs += 1
                    v = Val(z3.BitVec(f"uninit_{node.name}_{self.stubs}", BV), signed)
                    s.env[node.name] = v
                    out.append(s)
                else:
                    for s2, v in self._eval(node.init, s):
                        s2.env[node.name] = Val(_trunc(v.e, bits, signed), signed)
                        out.append(s2)
            return out
        if isinstance(node, c_ast.DeclList):
            for d in node.decls:
                states = self._exec(d, states)
            return states
        if isinstance(node, c_ast.Return):
            out = []
            for s in states:
                if node.expr is None:
                    s.done = True
                    out.append(s)
                    continue
                for s2, v in self._eval(node.expr, s):
                    s2.done = True
                    s2.ret = v
                    out.append(s2)
            return out
        if isinstance(node, c_ast.If):
            out = []
            d = self._decision_for(node.cond, "if")
            for s in states:
                for s2, b in self._eval_decision(node.cond, d, s):
                    for st, val in feasible_forks(s2, b):
                        br = node.iftrue if val else node.iffalse
                        out += self._exec(br, [st]) if br else [st]
            return self._cap(out)
        if isinstance(node, (c_ast.While, c_ast.For, c_ast.DoWhile)):
            return self._loop(node, states)
        if isinstance(node, c_ast.EmptyStatement):
            return states
        if isinstance(node, c_ast.Break):
            for s in states:
                s.brk = True
            return states
        # expression statement
        out = []
        for s in states:
            out += [s2 for s2, _ in self._eval(node, s)]
        return out

    def _loop(self, node, states):
        kind = {c_ast.While: "while", c_ast.For: "for", c_ast.DoWhile: "do"}[type(node)]
        if isinstance(node, c_ast.For) and node.init is not None:
            states = self._exec(node.init, states)
        d = self._decision_for(node.cond, kind) if node.cond is not None else None
        exited = []
        cur = states
        for it in range(self.unroll + 1):
            nxt = []
            for s in cur:
                if s.done or s.brk:
                    s.brk = False
                    exited.append(s)
                    continue
                if kind == "do" and it == 0:
                    nxt.append(s)
                    continue
                if d is None:
                    nxt.append(s)
                    continue
                for s2, b in self._eval_decision(node.cond, d, s):
                    for st, val in feasible_forks(s2, b):
                        (nxt if val else exited).append(st)
            if it == self.unroll:
                # bound reached: drop remaining iterations (sound for coverage, not for proofs)
                self.truncated = self.truncated or bool(nxt)
                break
            body = self._exec(node.stmt, nxt)
            if isinstance(node, c_ast.For) and node.next is not None:
                body = [b for s in body for b, _ in ([(s, None)] if s.done or s.brk else self._eval(node.next, s))]
            cur = self._cap(body)
        return self._cap(exited)

    def _cap(self, states):
        if len(states) > self.max_paths:
            self.truncated = True
            return states[: self.max_paths]
        return states

    def _eval_decision(self, cond, d: Decision, s):
        """Evaluate a decision's leaves (no short-circuit side effects assumed) and record."""
        vals = []
        for lf in d.leaves:
            res = self._eval(lf.node, s)
            if len(res) != 1:
                raise Unsupported("side effects / branching inside a condition leaf")
            s, v = res[0]
            vals.append(v.e != 0)
        d.occurrences.append(Occurrence(z3.simplify(s.pc), [z3.simplify(v) for v in vals]))
        return [(s, tree_value(d.tree.t, vals))]

    def _eval(self, n, s):
        """Returns list[(state, Val)]. Branching only via && / || used as values (recorded)."""
        if isinstance(n, c_ast.Constant):
            txt = n.value.rstrip("uUlL")
            if n.type == "char":
                return [(s, Val(z3.BitVecVal(ord(txt.strip("'")[0]), BV)))]
            v = int(txt, 0)
            return [(s, Val(z3.BitVecVal(v, BV), not n.value.lower().endswith("u")))]
        if isinstance(n, c_ast.ID):
            if n.name in ("true", "false"):
                return [(s, Val(z3.BitVecVal(1 if n.name == "true" else 0, BV)))]
            if n.name not in s.env:
                raise Unsupported(f"unknown identifier {n.name}")
            return [(s, s.env[n.name])]
        if isinstance(n, c_ast.Cast):
            tn = self._typename(n.to_type.type)
            bits, signed = self._tinfo(tn)
            return [(s2, Val(_bool01(v.e) if bits == 1 else _trunc(v.e, bits, signed), signed)) for s2, v in self._eval(n.expr, s)]
        if isinstance(n, c_ast.TernaryOp):
            d = self._decision_for(n.cond, "ternary")
            out = []
            for s2, b in self._eval_decision(n.cond, d, s):
                for st, val in feasible_forks(s2, b):
                    out += self._eval(n.iftrue if val else n.iffalse, st)
            return out
        if isinstance(n, c_ast.UnaryOp):
            if n.op in ("p++", "p--", "++", "--"):
                return self._assign(n.expr, c_ast.BinaryOp("+" if "+" in n.op else "-", n.expr, c_ast.Constant("int", "1")), s, post=n.op.startswith("p"))
            out = []
            for s2, v in self._eval(n.expr, s):
                if n.op == "!":
                    out.append((s2, Val(z3.If(v.e == 0, z3.BitVecVal(1, BV), z3.BitVecVal(0, BV)))))
                elif n.op == "-":
                    out.append((s2, Val(-v.e, v.signed)))
                elif n.op == "+":
                    out.append((s2, v))
                elif n.op == "~":
                    out.append((s2, Val(~v.e, v.signed)))
                else:
                    raise Unsupported(f"unary {n.op}")
            return out
        if isinstance(n, c_ast.BinaryOp):
            if n.op in ("&&", "||"):
                d = self._decision_for(n, "expr")
                return [(s2, Val(_bool01(b))) for s2, b in self._eval_decision(n, d, s)]
            out = []
            for s1, a in self._eval(n.left, s):
                for s2, b in self._eval(n.right, s1):
                    out.append((s2, _binop(n.op, a, b)))
            return out
        if isinstance(n, c_ast.Assignment):
            if n.op == "=":
                return self._assign(n.lvalue, n.rvalue, s)
            return self._assign(n.lvalue, c_ast.BinaryOp(n.op[:-1], n.lvalue, n.rvalue), s)
        if isinstance(n, c_ast.FuncCall):
            # unknown callee: model result as an unconstrained input (stub)
            self.stubs += 1
            nm = n.name.name if isinstance(n.name, c_ast.ID) else "call"
            return [(s, Val(z3.BitVec(f"stub_{nm}_{self.stubs}", BV)))]
        raise Unsupported(f"expression {type(n).__name__}")

    def _assign(self, lv, rv, s, post=False):
        if not isinstance(lv, c_ast.ID):
            raise Unsupported("assignment to non-variable")
        old = s.env.get(lv.name)
        out = []
        for s2, v in self._eval(rv, s):
            s2.env[lv.name] = Val(v.e, old.signed if old else v.signed)
            out.append((s2, old if post else s2.env[lv.name]))
        return out


@dataclass
class State:
    env: dict
    pc: z3.BoolRef
    done: bool = False
    brk: bool = False
    ret: Val | None = None

    def fork(self, cond):
        return State(dict(self.env), z3.And(self.pc, cond), self.done, self.brk, self.ret)


def feasible_forks(s, b):
    """Fork on boolean b, dropping branches that are concretely or provably infeasible."""
    bs = z3.simplify(b)
    if z3.is_true(bs):
        return [(s.fork(z3.BoolVal(True)), True)]
    if z3.is_false(bs):
        return [(s.fork(z3.BoolVal(True)), False)]
    out = []
    for val, cnd in ((True, bs), (False, z3.Not(bs))):
        sol = z3.Solver()
        sol.set("timeout", 2000)
        sol.add(s.pc, cnd)
        if sol.check() != z3.unsat:
            out.append((s.fork(cnd), val))
    return out


def resolve_typedef(name: str, typedefs: dict, depth: int = 0) -> str:
    """Follow typedef chains (name -> base type string) to a TYPE_INFO key where possible."""
    seen = set()
    while name in typedefs and name not in TYPE_INFO and name not in seen:
        seen.add(name)
        name = typedefs[name]
    return name


def collect_typedefs(ast) -> dict:
    """typedef name -> underlying scalar type name, for typedefs of plain identifier types."""
    out = {}
    for e in ast.ext:
        if isinstance(e, c_ast.Typedef) and isinstance(e.type, c_ast.TypeDecl) \
                and isinstance(e.type.type, c_ast.IdentifierType):
            out[e.name] = " ".join(e.type.type.names)
    return out


def c_generator():
    from pycparser.c_generator import CGenerator
    return CGenerator()


def _is_boolish(n):
    return isinstance(n, c_ast.BinaryOp) and n.op in ("&&", "||") or isinstance(n, c_ast.UnaryOp) and n.op == "!"


def _bool01(b):
    return z3.If(b, z3.BitVecVal(1, BV), z3.BitVecVal(0, BV))


def _trunc(e, bits, signed):
    if bits >= 32:
        return e
    if bits == 1:
        return _bool01(e != 0)
    ex = z3.Extract(bits - 1, 0, e)
    return z3.SignExt(32 - bits, ex) if signed else z3.ZeroExt(32 - bits, ex)


def _binop(op, a: Val, b: Val) -> Val:
    uns = not (a.signed and b.signed)
    x, y = a.e, b.e
    cmp = {
        "<": z3.ULT if uns else (lambda p, q: p < q),
        "<=": z3.ULE if uns else (lambda p, q: p <= q),
        ">": z3.UGT if uns else (lambda p, q: p > q),
        ">=": z3.UGE if uns else (lambda p, q: p >= q),
        "==": lambda p, q: p == q,
        "!=": lambda p, q: p != q,
    }
    if op in cmp:
        return Val(_bool01(cmp[op](x, y)))
    if op == "+":
        return Val(x + y, not uns)
    if op == "-":
        return Val(x - y, not uns)
    if op == "*":
        return Val(x * y, not uns)
    if op == "/":
        return Val(z3.UDiv(x, y) if uns else x / y, not uns)
    if op == "%":
        return Val(z3.URem(x, y) if uns else z3.SRem(x, y), not uns)
    if op == "&":
        return Val(x & y, not uns)
    if op == "|":
        return Val(x | y, not uns)
    if op == "^":
        return Val(x ^ y, not uns)
    if op == "<<":
        return Val(x << y, a.signed)
    if op == ">>":
        return Val(z3.LShR(x, y) if not a.signed else x >> y, a.signed)
    raise Unsupported(f"binary {op}")


def tree_value(t, vals):
    k = t[0]
    if k == "leaf":
        return vals[t[1]]
    if k == "not":
        return z3.Not(tree_value(t[1], vals))
    a, b = tree_value(t[1], vals), tree_value(t[2], vals)
    return z3.And(a, b) if k == "and" else z3.Or(a, b)


def tree_evaluated(t, vals, guard=None, acc=None):
    """Short-circuit semantics: for each leaf, the Z3 condition under which C evaluates it."""
    if acc is None:
        acc = {}
    guard = z3.BoolVal(True) if guard is None else guard
    k = t[0]
    if k == "leaf":
        acc[t[1]] = guard
    elif k == "not":
        tree_evaluated(t[1], vals, guard, acc)
    else:
        tree_evaluated(t[1], vals, guard, acc)
        left = tree_value(t[1], vals)
        tree_evaluated(t[2], vals, z3.And(guard, left if k == "and" else z3.Not(left)), acc)
    return acc


def parse_c(src: str):
    parser = c_parser.CParser()
    # strip preprocessor lines but keep line numbering
    import re
    lines = src.splitlines()
    # blank out comments (keep newlines so coordinates match the original file)
    nocom = re.sub(r"/\*.*?\*/|//[^\n]*", lambda m: re.sub(r"[^\n]", " ", m.group(0)), src, flags=re.S)
    clean = "\n".join("" if ln.lstrip().startswith("#") else ln for ln in nocom.splitlines())
    ast = parser.parse(PRELUDE.replace("\n", " ") + "\n#line 1\n" + clean, filename="<src>")
    funcs = [e for e in ast.ext if isinstance(e, c_ast.FuncDef)]
    return funcs, lines


def _walk(n):
    yield n
    for _, ch in n.children():
        yield from _walk(ch)
