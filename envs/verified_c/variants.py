"""Correct and wrong variants of a reference function, for curation and for the evaluation of the grader.

- rename(ref, func, which): a behaviour-preserving rewrite that renames local variables (and parameters);
- mutants(ref, func, seed, n, exclude): seeded first-order mutants (relational / arithmetic / logical operator swaps,
  integer constant +1, condition negation). A mutant can be equivalent to the reference (the classic equivalent-mutant
  problem): a "proven" verdict on a mutant is checked by native random differential testing before it is counted as
  a grader error.
"""
from __future__ import annotations

import copy
import random

from pycparser import c_ast, c_parser
from pycparser.c_generator import CGenerator

from mcdc.equiv_external import PARSE_ONLY, TU_PRELUDE
from mcdc.symexec import PRELUDE

_REL = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "=="}
_ARITH = {"+": "-", "-": "+", "*": "+", "&": "|", "|": "&", "^": "|", "<<": ">>", ">>": "<<"}
_LOG = {"&&": "||", "||": "&&"}


def _parse_fn(context, ref, func):
    """Parse reference in its context (typedef names must be known to pycparser); return the FuncDef."""
    import re
    ctx = re.sub(r"^#include.*$", "", context, flags=re.M)
    ast = c_parser.CParser().parse(PRELUDE + TU_PRELUDE + PARSE_ONLY + "\n" + ctx + "\n" + ref, filename="<ref>")
    fd = [e for e in ast.ext if isinstance(e, c_ast.FuncDef) and e.decl.name == func]
    return fd[-1]


class _Renamer(c_ast.NodeVisitor):
    def __init__(self, mapping):
        self.m = mapping

    def visit_Decl(self, n):
        if n.name in self.m:
            n.name = self.m[n.name]
            t = n.type
            while not isinstance(t, c_ast.TypeDecl) and hasattr(t, "type"):
                t = t.type
            if isinstance(t, c_ast.TypeDecl):
                t.declname = n.name
        self.generic_visit(n)

    def visit_ID(self, n):
        if n.name in self.m:
            n.name = self.m[n.name]

    def visit_StructRef(self, n):  # never rename a field name
        self.visit(n.name)


def _locals(fd, params=True):
    names = []

    class V(c_ast.NodeVisitor):
        def visit_Decl(self, n):
            if n.name and n.name not in names and not isinstance(n.type, c_ast.FuncDecl):
                names.append(n.name)
            self.generic_visit(n)
    if fd.body:
        V().visit(fd.body)
    ps = []
    if params and fd.decl.type.args:
        ps = [p.name for p in fd.decl.type.args.params if getattr(p, "name", None)]
    return names, ps


def rename(context, ref, func, which="one"):
    """which="one": first local (else first parameter) gets a new name; "all": every local and parameter."""
    fd = copy.deepcopy(_parse_fn(context, ref, func))
    loc, ps = _locals(fd)
    if which == "one":
        pick = (loc or ps)[:1]
        mapping = {n: f"{n}_v" for n in pick}
    else:
        mapping = {n: f"pl_{n}" for n in loc + ps}
    if fd.decl.type.args:
        for p in fd.decl.type.args.params:
            _Renamer(mapping).visit(p)
    _Renamer(mapping).visit(fd.body)
    txt = CGenerator().visit(fd) + "\n"
    if which == "all":  # also add a dead local: a different, still trivial, rewrite than the curation one
        i = txt.index("{")
        txt = txt[:i + 1] + "\n  int pl_unused = 0;\n  (void) pl_unused;" + txt[i + 1:]
    return txt, mapping


def _sites(fd):
    sites = []

    class V(c_ast.NodeVisitor):
        def visit_BinaryOp(self, n):
            for table, kind in ((_REL, "rel"), (_ARITH, "arith"), (_LOG, "log")):
                if n.op in table:
                    sites.append((kind, n, table[n.op]))
            self.generic_visit(n)

        def visit_Constant(self, n):
            if n.type == "int" and n.value.rstrip("uUlL").isdigit():
                sites.append(("const", n, None))

        def visit_If(self, n):
            sites.append(("negate", n, None))
            self.generic_visit(n)

        def visit_ArrayDecl(self, n):  # array sizes in declarations are not behaviour mutations of interest
            self.visit(n.type)
    V().visit(fd.body)
    return sites


def _apply(kind, node, arg):
    if kind in ("rel", "arith", "log"):
        node.op = arg
    elif kind == "const":
        suf = node.value[len(node.value.rstrip("uUlL")):]
        node.value = str(int(node.value.rstrip("uUlL")) + 1) + suf
    elif kind == "negate":
        node.cond = c_ast.UnaryOp("!", node.cond)


def mutants(context, ref, func, seed, n, exclude=()):
    """Up to n distinct mutants (text, description), deterministic in seed; texts in `exclude` are skipped."""
    base = _parse_fn(context, ref, func)
    k = len(_sites(base))
    order = list(range(k))
    random.Random(seed).shuffle(order)
    gen = CGenerator()
    ref_txt = gen.visit(base)
    out, seen = [], set(exclude)
    for i in order:
        fd = copy.deepcopy(base)
        kind, node, arg = _sites(fd)[i]
        before = gen.visit(node) if not isinstance(node, c_ast.If) else gen.visit(node.cond)
        _apply(kind, node, arg)
        after = gen.visit(node) if not isinstance(node, c_ast.If) else "!(" + before + ")"
        txt = gen.visit(fd) + "\n"
        if txt.strip() == ref_txt.strip() or txt in seen:
            continue
        seen.add(txt)
        out.append((txt, f"{kind}: {before[:60]} -> {after[:60]}"))
        if len(out) >= n:
            break
    return out
