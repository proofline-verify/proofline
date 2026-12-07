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
    obj: str | None = None  # set for a pointer to a modelled object (param name); e is 0 iff NULL
    uninit: bool = False    # value of a variable never written: reading it is undefined (counts as a stub)
    sval: bool = False      # the variable IS a struct object (obj names it); usable only via members or &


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
                 typedefs: dict | None = None, types: "CTypes | None" = None):
        self.func = func
        self.typedefs = typedefs or {}
        self.types = types or CTypes()
        self.extra: list[Param] = []      # object-field inputs reached through pointer params (created lazily)
        self.objs: dict[str, dict] = {}   # pointer param name -> {"kind": "struct"|"scalar", "node", "null", "ctext"}
        self._initial: dict[str, Val] = {}
        self.vartypes: dict[str, tuple] = {}
        self.calls: dict[str, dict] = {}  # external callee -> {"ret": (bits, signed, ctype) | None, "max": n, "sig": C text}
        self._leaf_derefs = None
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
        if isinstance(t, c_ast.TypeDecl) and isinstance(t.type, c_ast.Enum):
            return self.types.enum_type(t.type)
        raise Unsupported(f"unsupported type {type(t).__name__}")

    def _tinfo(self, name: str):
        name = resolve_typedef(name, self.typedefs)
        name = self.types.enum_typedefs.get(name, name)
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
            if isinstance(p, c_ast.EllipsisParam):
                raise Unsupported("variadic function")
            if isinstance(p.type, c_ast.PtrDecl):
                self._build_ptr_param(p)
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
            self.vartypes[p.name] = (bits, signed, tn)

    def _build_ptr_param(self, p):
        """Pointer param -> NULL-or-valid object. Object fields become inputs lazily (on first read)."""
        import copy
        pt = p.type.type
        if not isinstance(pt, c_ast.TypeDecl):
            raise Unsupported(f"pointer to {type(pt).__name__}")
        node = self.types.struct_of(pt.type)
        if node is not None:
            kind = "struct"
        else:
            if not isinstance(pt.type, (c_ast.IdentifierType, c_ast.Enum)):
                raise Unsupported(f"pointer to {type(pt.type).__name__}")
            tn = self._typename(pt)
            if resolve_typedef(tn, self.typedefs) in ("void",):
                raise Unsupported("pointer to void")
            self._tinfo(tn)
            if self._tinfo(tn)[0] == 8:
                raise Unsupported("pointer to char (string/buffer)")
            node, kind = tn, "scalar"
        td = copy.deepcopy(pt)
        td.quals = [q for q in td.quals if q not in ("const", "volatile")]
        td.declname = f"pl_o_{p.name}"
        null = z3.BitVec(f"{p.name}__null", BV)
        self.assumptions.append(z3.Or(null == 0, null == 1))
        self.objs[p.name] = {"kind": kind, "node": node, "null": null, "ctext": self._gen._generate_type(td)}
        self.params.append(Param(p.name, "ptr", 32, False, null))

    def _ptr_val(self, name):
        o = self.objs[name]
        return Val(z3.If(o["null"] == 1, z3.BitVecVal(0, BV), z3.BitVecVal(1, BV)), False, obj=name)

    def _field_info(self, obj, path):
        """(bits, signed, ctype) of a scalar reached by path ([] = the pointee itself for scalar pointers)."""
        o = self.objs[obj]
        if o["kind"] == "scalar":
            if path:
                raise Unsupported("member access on scalar pointer")
            return (*self._tinfo(o["node"]), o["node"])
        node = o["node"]
        for i, f in enumerate(path):
            decl = next((d for d in (node.decls or []) if d.name == f), None)
            if decl is None:
                raise Unsupported(f"unknown struct member {f}")
            if decl.bitsize is not None:
                raise Unsupported("bit-field member")
            t = decl.type
            if not isinstance(t, c_ast.TypeDecl):
                raise Unsupported(f"member {f} of type {type(t).__name__}")
            sub = self.types.struct_of(t.type)
            if sub is not None:
                if i == len(path) - 1:
                    raise Unsupported("whole-struct value")
                node = sub
                continue
            if i != len(path) - 1:
                raise Unsupported("member access on scalar member")
            tn = self._typename(t)
            return (*self._tinfo(tn), tn)
        raise Unsupported("whole-struct value")

    def _key(self, n, s):
        """Lvalue key for an object member/pointee, or None if n is not one. Returns (key, obj, path)."""
        if isinstance(n, c_ast.StructRef):
            if n.type == "->":
                base = self._ptr_of(n.name, s)
                return f"{base}->{n.field.name}", base, [n.field.name]
            inner = self._key(n.name, s)
            if inner is None:
                raise Unsupported("member of non-modelled struct")
            k, obj, path = inner
            return f"{k}.{n.field.name}", obj, path + [n.field.name]
        if isinstance(n, c_ast.ID) and n.name in s.env and s.env[n.name].sval:
            return f"{s.env[n.name].obj}->", s.env[n.name].obj, []
        if isinstance(n, c_ast.UnaryOp) and n.op == "*":
            base = self._ptr_of(n.expr, s)
            if self.objs[base]["kind"] == "struct":
                return f"{base}->", base, []
            return f"*{base}", base, []
        return None

    def _ptr_of(self, n, s):
        if isinstance(n, c_ast.ID) and n.name in s.env and s.env[n.name].obj:
            return s.env[n.name].obj
        raise Unsupported("dereference of unmodelled pointer")

    def _norm(self, key, obj, path):
        # "(*p).f" and "p->f" name the same member
        return f"{obj}->" + ".".join(path) if self.objs[obj]["kind"] == "struct" else f"*{obj}"

    def _read(self, key, obj, path, s):
        key = self._norm(key, obj, path)
        if key in s.env:
            return s.env[key]
        st = s.env.get(f"{obj}#st")
        if st is not None:
            bits, signed, ct = self._field_info(obj, path)
            if st == "zero":
                return Val(z3.BitVecVal(0, BV), signed)
            if st == "uninit":
                self.stubs += 1  # read of uninitialised memory: undefined, never "verified"
                return Val(z3.BitVec(f"uninit_{key}", BV), signed)
            _, g, k, i = st  # last written by the k-th call to g through argument i
            nm = f"stub_{g}__{k}__a{i}__" + "__".join(path)
            outs = self.calls[g]["outs"].setdefault(i, {"kind": "obj", "type": self.objs[obj]["tname"], "paths": {}})
            if outs.get("kind") != "obj" or outs.get("type") != self.objs[obj]["tname"]:
                raise Unsupported(f"callee {g} argument {i} used with different object types")
            outs["paths"][tuple(path)] = ct
            ck = f"{key}@{g}#{k}#{i}"
            if ck not in self._initial:
                sym = z3.BitVec(nm, BV)
                self.assumptions += _range(sym, bits, signed)
                self.extra.append(Param(nm, ct, bits, signed, sym))
                self._initial[ck] = Val(sym, signed)
            return self._initial[ck]
        if key not in self._initial:
            bits, signed, ct = self._field_info(obj, path)
            nm = f"{obj}__f__" + "__".join(path) if path else f"{obj}__v"
            sym = z3.BitVec(nm, BV)
            self.assumptions += _range(sym, bits, signed)
            self.extra.append(Param(nm, ct, bits, signed, sym))
            self._initial[key] = Val(sym, signed)
        return self._initial[key]

    def _deref_ok(self, obj, s):
        """Dereferencing NULL is undefined: keep only executions where obj is non-NULL."""
        if self.objs[obj]["null"] is None:  # local object: its address is never NULL
            return [s]
        if self._leaf_derefs is not None:
            self._leaf_derefs.add(obj)
            return [s]
        nn = self.objs[obj]["null"] == 0
        st = s.fork(nn)
        sol = z3.Solver()
        sol.set("timeout", 2000)
        sol.add(st.pc)
        return [] if sol.check() == z3.unsat else [st]

    RESERVED = {"printf", "main"}  # used by the harness itself

    def _call(self, n, s):
        """Call to an external function -> controllable stub: the k-th call to g returns input stub_g__k and has no
        other effect. The oracle harness links a generated stub with exactly these semantics, so the evidence is
        unit-level MC/DC with stubbed dependencies (the usual DO-178C low-level test setup)."""
        if not isinstance(n.name, c_ast.ID):
            raise Unsupported("call through function pointer")
        nm = n.name.name
        args = n.args.exprs if n.args else []
        if nm == "__builtin_expect" and args:
            return self._eval(args[0], s)
        if nm in self.types.defined:
            raise Unsupported("call to function defined in the same file (stub/inline not yet supported)")
        if nm in self.RESERVED or nm.startswith("__builtin"):
            raise Unsupported(f"call to {nm}")
        if nm in NORETURN:
            raise Unsupported("call to a no-return function (a returning stub would change control flow)")
        # arguments are only evaluated for their side effects (nested calls, assignments); C leaves the order
        # between arguments unspecified, so at most one argument may have side effects
        eff = [a for a in args if _has_effects(a)]
        if len(eff) > 1:
            raise Unsupported("side effects in several call arguments (unspecified order)")
        states = [(s, None)]
        if eff:
            states = self._eval(eff[0], s)
        info = self.calls.get(nm)
        if info is None:
            info = self.calls[nm] = {"ret": self._callee_ret(nm), "max": 0, "sig": self._callee_sig(nm), "outs": {}}
        writable = self._writable_params(nm)
        out = []
        for st, _ in states:
            k = st.ncalls.get(nm, 0)
            st.ncalls = {**st.ncalls, nm: k + 1}
            info["max"] = max(info["max"], k + 1)
            for i, a in enumerate(args):
                if i in writable:
                    self._havoc(nm, k, i, a, st)
            if info["ret"] is None:
                out.append((st, Val(z3.BitVecVal(0, BV))))
                continue
            bits, signed, ct = info["ret"]
            key = f"stub_{nm}__{k}"
            if key not in self._initial:
                sym = z3.BitVec(key, BV)
                self.assumptions += _range(sym, bits, signed)
                self.extra.append(Param(key, ct, bits, signed, sym))
                self._initial[key] = Val(sym, signed)
            out.append((st, self._initial[key]))
        return out

    def _writable_params(self, nm):
        """Indices of the callee's parameters through which it may write: non-const pointers."""
        d = self._callee_decl(nm)
        out = set()
        for i, p in enumerate(d.type.args.params if d.type.args else []):
            t = getattr(p, "type", None)
            if isinstance(t, c_ast.PtrDecl) and "const" not in getattr(t.type, "quals", []):
                out.add(i)
        return out

    def _havoc(self, g, k, i, a, st):
        """Argument i of the k-th call to g may be written by the callee: local struct objects, address-taken
        scalars and modelled members get new, solver-chosen contents (the harness stub writes the same values)."""
        obj = None
        if isinstance(a, c_ast.UnaryOp) and a.op == "&" and isinstance(a.expr, c_ast.ID) and a.expr.name in st.env \
                and st.env[a.expr.name].sval:
            obj = st.env[a.expr.name].obj
        elif isinstance(a, c_ast.ID) and a.name in st.env and st.env[a.name].obj and self.objs[st.env[a.name].obj].get("local"):
            obj = st.env[a.name].obj
        if obj is not None:
            for key in [x for x in st.env if x.startswith(f"{obj}->")]:
                del st.env[key]
            st.env[f"{obj}#st"] = ("call", g, k, i)
            return
        target = None
        if isinstance(a, c_ast.UnaryOp) and a.op == "&":
            if isinstance(a.expr, c_ast.ID) and a.expr.name in self.vartypes and a.expr.name in st.env \
                    and not st.env[a.expr.name].obj:
                bits, signed, ct = self.vartypes[a.expr.name]
                target = a.expr.name
            elif isinstance(a.expr, c_ast.StructRef):
                key, o, path = self._key(a.expr, st)
                bits, signed, ct = self._field_info(o, path)
                target = self._norm(key, o, path)
        if target is None:
            return  # pointer to something unmodelled (or a param object): the stub does not write through it
        prev = self.calls[g]["outs"].setdefault(i, {"kind": "scalar", "type": ct})
        if prev != {"kind": "scalar", "type": ct}:
            raise Unsupported(f"callee {g} argument {i} used with different object types")
        nm = f"stub_{g}__{k}__a{i}"
        ck = f"{nm}#"
        if ck not in self._initial:
            sym = z3.BitVec(nm, BV)
            self.assumptions += _range(sym, bits, signed)
            self.extra.append(Param(nm, ct, bits, signed, sym))
            self._initial[ck] = Val(sym, signed)
        st.env[target] = self._initial[ck]

    def _callee_decl(self, nm):
        d = self.types.funcdecls.get(nm)
        if d is None:
            raise Unsupported(f"call to undeclared function {nm}")
        return d

    def _callee_ret(self, nm):
        rt = self._callee_decl(nm).type.type
        if isinstance(rt, c_ast.TypeDecl) and isinstance(rt.type, c_ast.IdentifierType) and rt.type.names == ["void"]:
            return None
        if not isinstance(rt, c_ast.TypeDecl):
            raise Unsupported(f"callee {nm} returns {type(rt).__name__}")
        tn = self._typename(rt)
        return (*self._tinfo(tn), tn)

    def _callee_sig(self, nm):
        import copy
        d = copy.deepcopy(self._callee_decl(nm))
        d.storage = [x for x in d.storage if x not in ("extern", "static")]
        d.funcspec = []
        ps = d.type.args.params if d.type.args else []
        for i, p in enumerate(ps):
            if isinstance(p, c_ast.EllipsisParam):
                continue
            if isinstance(p, c_ast.Typename) and isinstance(p.type, c_ast.TypeDecl) \
                    and getattr(p.type.type, "names", None) == ["void"]:
                continue
            _set_declname(p.type, f"pl_a{i}")
            ps[i] = c_ast.Decl(f"pl_a{i}", p.quals, [], [], [], p.type, None, None)
        return self._gen.visit(d)

    def stub_prelude(self) -> str:
        return "\n".join(self.stub_defs().values())

    def stub_defs(self) -> dict:
        """callee -> C definition of its stub (sequence-driven returns, no other effect)."""
        out = {}
        for nm, info in self.calls.items():
            decls = [f"static long long *pl_seq_{nm}; static int pl_len_{nm}, pl_n_{nm};"]
            writes = []
            for i, o in sorted(info["outs"].items()):
                if o["kind"] == "scalar":
                    arr = f"pl_o_{nm}_{i}"
                    decls.append(f"static long long *{arr};")
                    writes.append(f"if (pl_a{i}) *({o['type']} *)pl_a{i} = ({o['type']}){arr}[pl_k];")
                else:
                    for path, ct in sorted(o["paths"].items()):
                        arr = f"pl_o_{nm}_{i}_" + "_".join(path)
                        decls.append(f"static long long *{arr};")
                        writes.append(f"if (pl_a{i}) (({o['type']} *)pl_a{i})->{'.'.join(path)} = ({ct}){arr}[pl_k];")
            ret = "" if info["ret"] is None else f" return pl_k < pl_len_{nm} ? ({info['ret'][2]})pl_seq_{nm}[pl_k] : 0;"
            body = f" int pl_k = pl_n_{nm}++; if (pl_k < pl_len_{nm}) {{ {' '.join(writes)} }}{ret}"
            out[nm] = "\n".join(decls) + f"\n{info['sig']}\n{{{body}}}"
        return out

    def stub_setup(self, test: dict) -> list:
        lines = []

        def arr(name, syms):
            return f"{name} = (long long[]){{{', '.join(f'({test.get(x, 0)})' for x in syms) or '0'}}};"
        for nm, info in self.calls.items():
            n = max(info["max"], 1)
            lines.append(arr(f"pl_seq_{nm}", [f"stub_{nm}__{k}" for k in range(n)]) + f" pl_len_{nm} = {info['max']}; pl_n_{nm} = 0;")
            for i, o in sorted(info["outs"].items()):
                if o["kind"] == "scalar":
                    lines.append(arr(f"pl_o_{nm}_{i}", [f"stub_{nm}__{k}__a{i}" for k in range(n)]))
                else:
                    for path in sorted(o["paths"]):
                        lines.append(arr(f"pl_o_{nm}_{i}_" + "_".join(path), [f"stub_{nm}__{k}__a{i}__" + "__".join(path) for k in range(n)]))
        return lines

    def predict(self, test: dict):
        """Model-predicted return value for a test vector (None if void or not determined). Compared with the
        observed value from the clang-compiled run: a mismatch means the model is wrong for this function."""
        ins = [(p.sym, z3.BitVecVal(test.get(str(p.sym), 0) & 0xFFFFFFFF, BV)) for p in self.params + self.extra]
        for st in self.finals:
            if st.ret is None:
                continue
            if z3.is_true(z3.simplify(z3.substitute(st.pc, *ins))):
                v = z3.simplify(z3.substitute(st.ret.e, *ins))
                if not z3.is_bv_value(v):
                    return None
                v = v.as_long()
                return v - (1 << 32) if v >= (1 << 31) and self.ret_signed() else v
        return None

    def ret_signed(self):
        try:
            return self._tinfo(self.ret_type)[1]
        except Unsupported:
            return True

    def call_args(self, test: dict) -> list:
        """C arguments for one test vector: ints for scalars, {setup, expr} for pointer params."""
        out = []
        for p in self.params:
            if p.ctype != "ptr":
                out.append(test[p.name])
                continue
            o = self.objs[p.name]
            if test.get(str(p.sym), 0) == 1:
                out.append({"setup": [], "expr": "0"})
                continue
            var = f"pl_o_{p.name}"
            setup = [f"{o['ctext']} = {{0}};" if o["kind"] == "struct" else f"{o['ctext']} = 0;"]
            for e in self.extra:
                if e.name.startswith(f"{p.name}__f__"):
                    setup.append(f"{var}.{'.'.join(e.name[len(p.name) + 5:].split('__'))} = ({test.get(e.name, 0)});")
                elif e.name == f"{p.name}__v":
                    setup.append(f"{var} = ({test.get(e.name, 0)});")
            out.append({"setup": setup, "expr": f"&{var}"})
        return out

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
        env = {p.name: (self._ptr_val(p.name) if p.ctype == "ptr" else Val(p.sym, p.signed)) for p in self.params}
        start = State(env, z3.And(*self.assumptions) if self.assumptions else z3.BoolVal(True))
        finals = self._exec(self.func.body, [start])
        self.paths = len(finals)
        self.finals = finals
        return self

    def _exec(self, node, states):
        # a state that has executed `break` skips every statement until its enclosing loop picks it up
        broken = [s for s in states if s.brk and not s.done]
        states = [s for s in states if not s.done and not s.brk]
        return broken + self._exec1(node, states) if states else broken

    def _exec1(self, node, states):
        if isinstance(node, c_ast.Compound):
            out = states
            for item in node.block_items or []:
                live = [s for s in out if not s.done and not s.brk]
                done = [s for s in out if s.done or s.brk]
                out = done + self._exec(item, live)
            return out
        if isinstance(node, c_ast.Decl) and isinstance(node.type, c_ast.PtrDecl):
            out = []
            for s in states:
                if node.init is None:
                    s.env[node.name] = Val(z3.BitVec(f"uptr_{node.name}", BV), False)  # unmodelled until assigned
                    out.append(s)
                    continue
                for s2, v in self._eval(node.init, s):
                    s2.env[node.name] = Val(v.e, False, v.obj)
                    out.append(s2)
            return out
        if isinstance(node, c_ast.Decl) and isinstance(node.type, c_ast.TypeDecl) \
                and self.types.struct_of(node.type.type) is not None:
            return self._decl_struct(node, states)
        if isinstance(node, c_ast.Decl):
            out = []
            for s in states:
                tn = self._typename(node.type)
                bits, signed = self._tinfo(tn)
                self.vartypes[node.name] = (bits, signed, tn)
                if node.init is None:
                    s.env[node.name] = Val(z3.BitVec(f"uninit_{node.name}", BV), signed, uninit=True)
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

    def _decl_struct(self, node, states):
        """Local struct object: members live in the state as '<obj>->a.b'; '#st' says what unwritten members hold."""
        import copy
        snode = self.types.struct_of(node.type.type)
        line = node.coord.line if node.coord else 0
        obj = f"{node.name}__L{line}"
        if obj not in self.objs:
            td = copy.deepcopy(node.type)
            td.quals = [q for q in td.quals if q not in ("const", "volatile")]
            td.declname = None
            self.objs[obj] = {"kind": "struct", "node": snode, "null": None, "local": True,
                              "tname": self._gen._generate_type(td).strip()}
        out = []
        for s in states:
            for k in [k for k in s.env if k.startswith(f"{obj}->")]:
                del s.env[k]
            s.env[node.name] = Val(z3.BitVecVal(1, BV), False, obj=obj, sval=True)
            if node.init is None:
                s.env[f"{obj}#st"] = "uninit"
                out.append(s)
                continue
            if not isinstance(node.init, c_ast.InitList):
                raise Unsupported("struct value initialiser (copy)")
            s.env[f"{obj}#st"] = "zero"
            out += self._init_list(node.init, obj, snode, [], [s])
        return out

    def _init_list(self, il, obj, snode, prefix, states):
        fields = [d for d in (snode.decls or [])]
        pos = 0
        for e in il.exprs:
            if isinstance(e, c_ast.NamedInitializer):
                if len(e.name) != 1 or not isinstance(e.name[0], c_ast.ID):
                    raise Unsupported("designated initialiser form")
                pos = next((i for i, d in enumerate(fields) if d.name == e.name[0].name), None)
                if pos is None:
                    raise Unsupported("unknown member in initialiser")
                e = e.expr
            if pos >= len(fields):
                raise Unsupported("too many initialisers")
            d = fields[pos]
            path = prefix + [d.name]
            pos += 1
            if isinstance(e, c_ast.InitList):
                sub = self.types.struct_of(d.type.type) if isinstance(d.type, c_ast.TypeDecl) else None
                if sub is None:
                    raise Unsupported("array/aggregate member initialiser")
                states = self._init_list(e, obj, sub, path, states)
                continue
            bits, signed, _ = self._field_info(obj, path)
            nxt = []
            for s in states:
                for s2, v in self._eval(e, s):
                    s2.env[f"{obj}->" + ".".join(path)] = Val(_trunc(v.e, bits, signed), signed)
                    nxt.append(s2)
            states = nxt
        return states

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
        vals, derefs = [], []
        for lf in d.leaves:
            if lf.idx > 0 and _has_call(lf.node):
                # C may skip this leaf (short-circuit), which would shift the stub call sequence
                raise Unsupported("call in a short-circuited condition operand")
            prev, self._leaf_derefs = self._leaf_derefs, set()
            try:
                res = self._eval(lf.node, s)
            finally:
                got, self._leaf_derefs = self._leaf_derefs, prev
            if len(res) != 1:
                raise Unsupported("side effects / branching inside a condition leaf")
            s, v = res[0]
            vals.append(v.e != 0)
            derefs.append(got)
        if any(derefs):
            # a leaf that dereferences p is only defined where p != NULL whenever C evaluates that leaf
            ev = tree_evaluated(d.tree.t, vals)
            need = [z3.Implies(ev[k], self.objs[o]["null"] == 0) for k, ds in enumerate(derefs) for o in ds
                    if self.objs[o]["null"] is not None]
            if prev is not None:
                prev.update(o for ds in derefs for o in ds)
            s = s.fork(z3.And(*need))
            sol = z3.Solver()
            sol.set("timeout", 2000)
            sol.add(s.pc)
            if sol.check() == z3.unsat:
                return []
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
            if n.name not in s.env and n.name in self.types.enum_consts:
                return [(s, Val(z3.BitVecVal(self.types.enum_consts[n.name], BV)))]
            if n.name not in s.env:
                raise Unsupported(f"unknown identifier {n.name}")
            v = s.env[n.name]
            if v.sval:
                raise Unsupported("struct value used as a whole")
            if v.uninit:
                self.stubs += 1  # read of an uninitialised variable: undefined, never "verified"
            return [(s, v)]
        if isinstance(n, (c_ast.StructRef,)) or (isinstance(n, c_ast.UnaryOp) and n.op == "*"):
            key, obj, path = self._key(n, s)
            return [(st, self._read(key, obj, path, st)) for st in self._deref_ok(obj, s)]
        if isinstance(n, c_ast.Cast) and isinstance(n.to_type.type, c_ast.PtrDecl):
            return [(s2, Val(v.e, False, v.obj)) for s2, v in self._eval(n.expr, s)]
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
            if n.op == "&":
                if isinstance(n.expr, c_ast.ID) and n.expr.name in s.env and s.env[n.expr.name].sval:
                    return [(s, Val(z3.BitVecVal(1, BV), False, obj=s.env[n.expr.name].obj))]
                raise Unsupported("address-of (other than a local struct)")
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
                    if (a.obj or b.obj) and n.op not in ("==", "!="):
                        raise Unsupported("pointer arithmetic / ordering")
                    out.append((s2, _binop(n.op, a, b)))
            return out
        if isinstance(n, c_ast.Assignment):
            if n.op == "=":
                return self._assign(n.lvalue, n.rvalue, s)
            return self._assign(n.lvalue, c_ast.BinaryOp(n.op[:-1], n.lvalue, n.rvalue), s)
        if isinstance(n, c_ast.FuncCall):
            return self._call(n, s)
        raise Unsupported(f"expression {type(n).__name__}")

    def _assign(self, lv, rv, s, post=False):
        k = self._key(lv, s) if isinstance(lv, (c_ast.StructRef, c_ast.UnaryOp)) else None
        if k is not None:
            key, obj, path = k
            bits, signed, _ = self._field_info(obj, path)
            key = self._norm(key, obj, path)
            out = []
            for st in self._deref_ok(obj, s):
                old = self._read(key, obj, path, st)
                for s2, v in self._eval(rv, st):
                    s2.env[key] = Val(_trunc(v.e, bits, signed), signed)
                    out.append((s2, old if post else s2.env[key]))
            return out
        if not isinstance(lv, c_ast.ID):
            raise Unsupported("assignment to non-variable")
        old = s.env.get(lv.name)
        out = []
        for s2, v in self._eval(rv, s):
            if old is not None and isinstance(old.e, z3.BitVecRef) and (old.obj or v.obj):
                s2.env[lv.name] = Val(v.e, False, v.obj)
            else:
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

    ncalls: dict = field(default_factory=dict)

    def fork(self, cond):
        return State(dict(self.env), z3.And(self.pc, cond), self.done, self.brk, self.ret, self.ncalls)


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


def _range(sym, bits, signed):
    if bits == 1:
        return [z3.Or(sym == 0, sym == 1)]
    if bits < 32:
        if signed:
            return [sym >= -(1 << (bits - 1)), sym <= (1 << (bits - 1)) - 1]
        return [z3.ULE(sym, (1 << bits) - 1)]
    return []


NORETURN = {"exit", "_exit", "_Exit", "abort", "longjmp", "siglongjmp", "__assert_fail", "pthread_exit", "quick_exit"}


class CTypes:
    """Struct and enum information of a translation unit (for pointer/struct/enum modelling)."""

    def __init__(self, ast=None):
        self.tags: dict[str, c_ast.Struct] = {}
        self.typedef_structs: dict[str, c_ast.Node] = {}
        self.enum_consts: dict[str, int] = {}
        self.enum_tags: dict[str, str] = {}
        self.enum_typedefs: dict[str, str] = {}
        self._scalar_tds = collect_typedefs(ast) if ast is not None else {}
        self.funcdecls: dict[str, c_ast.Decl] = {}
        self.defined: set[str] = set()
        for e in (ast.ext if ast is not None else []):
            if isinstance(e, c_ast.FuncDef):
                self.defined.add(e.decl.name)
                self.funcdecls.setdefault(e.decl.name, e.decl)
            elif isinstance(e, c_ast.Decl) and isinstance(e.type, c_ast.FuncDecl):
                self.funcdecls[e.name] = e
        if ast is not None:
            for n in _walk(ast):
                if isinstance(n, c_ast.Struct) and n.name and n.decls is not None:
                    self.tags[n.name] = n
                if isinstance(n, c_ast.Enum) and n.values is not None:
                    ut = self._enum_values(n)
                    if n.name:
                        self.enum_tags[n.name] = ut
            for e in ast.ext:
                if isinstance(e, c_ast.Typedef) and isinstance(e.type, c_ast.TypeDecl):
                    t = e.type.type
                    if isinstance(t, (c_ast.Struct, c_ast.Union)):
                        self.typedef_structs[e.name] = t
                    elif isinstance(t, c_ast.Enum):
                        self.enum_typedefs[e.name] = self.enum_type(t)

    def _enum_values(self, n) -> str:
        cur, neg = -1, False
        for ev in n.values.enumerators:
            if ev.value is None:
                cur += 1
            else:
                v = _const_int(ev.value, self.enum_consts)
                if v is None:
                    return "int"
                cur = v
            self.enum_consts[ev.name] = cur
            neg = neg or cur < 0
        # clang/GCC: an enum with no negative enumerators has underlying type unsigned int
        return "int" if neg else "unsigned int"

    def enum_type(self, n) -> str:
        if n.values is not None:
            return self._enum_values(n)
        return self.enum_tags.get(n.name, "int")

    def struct_of(self, t):
        """Struct node for a type specifier (struct tag or typedef name), else None. Unions are unsupported."""
        if isinstance(t, c_ast.Union):
            raise Unsupported("union")
        if isinstance(t, c_ast.Struct):
            node = t if t.decls is not None else self.tags.get(t.name)
            if node is None:
                raise Unsupported("incomplete struct type")
            return node
        if isinstance(t, c_ast.IdentifierType):
            nm = " ".join(t.names)
            seen = set()
            while nm not in self.typedef_structs and nm not in seen and nm in getattr(self, "_scalar_tds", {}):
                seen.add(nm)
                nm = self._scalar_tds[nm]
            if nm in self.typedef_structs:
                return self.struct_of(self.typedef_structs[nm])
        return None


def _has_call(n):
    return any(isinstance(x, c_ast.FuncCall) and not (isinstance(x.name, c_ast.ID) and x.name.name == "__builtin_expect")
               for x in _walk(n))


def _has_effects(n):
    for x in _walk(n):
        if isinstance(x, (c_ast.FuncCall, c_ast.Assignment)) or (isinstance(x, c_ast.UnaryOp) and x.op in ("++", "--", "p++", "p--")):
            return True
    return False


def _set_declname(t, name):
    while not isinstance(t, c_ast.TypeDecl):
        t = t.type
    t.declname = name


def _const_int(n, consts):
    if isinstance(n, c_ast.Constant) and n.type in ("int", "unsigned int", "long int", "unsigned long int"):
        try:
            return int(n.value.rstrip("uUlL"), 0)
        except ValueError:
            return None
    if isinstance(n, c_ast.ID):
        return consts.get(n.name)
    if isinstance(n, c_ast.UnaryOp) and n.op in ("-", "+", "~"):
        v = _const_int(n.expr, consts)
        return None if v is None else {"-": -v, "+": v, "~": ~v}[n.op]
    if isinstance(n, c_ast.BinaryOp):
        a, b = _const_int(n.left, consts), _const_int(n.right, consts)
        if a is None or b is None:
            return None
        ops = {"+": a + b, "-": a - b, "*": a * b, "<<": a << b if 0 <= b < 64 else None, ">>": a >> b if 0 <= b < 64 else None,
               "|": a | b, "&": a & b, "^": a ^ b}
        return ops.get(n.op)
    if isinstance(n, c_ast.Cast):
        return _const_int(n.expr, consts)
    return None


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


def parse_c_types(src: str):
    """Like parse_c, plus CTypes and scalar typedefs of the translation unit."""
    funcs, lines = parse_c(src)
    return funcs, lines, _LAST_AST[0]


_LAST_AST = [None]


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
    _LAST_AST[0] = ast
    return funcs, lines


def _walk(n):
    yield n
    for _, ch in n.children():
        yield from _walk(ch)
