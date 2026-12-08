"""Cut a self-contained C translation unit around one function of a Bringup-Bench program.

The program file is preprocessed with stub system headers (mcdc.equiv_external: only project code remains, macros
expanded), parsed with pycparser, and the dependency closure of the target function over file-scope declarations is
kept (types, struct/union/enum tags, enum constants, globals, helper functions). A closure that references a
function or object the file does not define (libmin, libc) is rejected: tasks must be self-contained.

Output: (context, reference) where context = standard headers + every kept declaration except the target, preceded by
a prototype of the target; reference = the target's definition. context + reference is the reference TU; context +
candidate is the candidate TU.
"""
from __future__ import annotations

import os
import re
import tempfile

from pycparser import c_ast, c_parser
from pycparser.c_generator import CGenerator

from mcdc.equiv_external import PARSE_ONLY, PRELUDE_NAMES, TU_PRELUDE, preprocess, write_stubs
from mcdc.symexec import PRELUDE

HEADER = "#include <stdint.h>\n#include <stddef.h>\n"
# names the header provides (plus pycparser-only names): never emitted from the program's own typedefs
PROVIDED = set(PRELUDE_NAMES) | {"bool"}


class SliceError(Exception):
    pass


class _Refs(c_ast.NodeVisitor):
    def __init__(self):
        self.names = set()

    def visit_ID(self, n):
        self.names.add(n.name)

    def visit_IdentifierType(self, n):
        self.names.update(n.names)

    def visit_Struct(self, n):
        if n.name:
            self.names.add("struct " + n.name)
        self.generic_visit(n)

    def visit_Union(self, n):
        if n.name:
            self.names.add("union " + n.name)
        self.generic_visit(n)

    def visit_Enum(self, n):
        if n.name:
            self.names.add("enum " + n.name)
        self.generic_visit(n)

    def visit_StructRef(self, n):  # field names are not file-scope references
        self.visit(n.name)

    def visit_NamedInitializer(self, n):
        self.visit(n.expr)


def _defines(e):
    """file-scope names an external declaration defines, and whether it is a definition (vs a declaration only)."""
    out, is_def = set(), True
    if isinstance(e, c_ast.FuncDef):
        out.add(e.decl.name)
    elif isinstance(e, c_ast.Typedef):
        out.add(e.name)
    elif isinstance(e, c_ast.Decl):
        t = e.type
        if e.name:
            out.add(e.name)
            if isinstance(t, c_ast.FuncDecl) or "extern" in (e.storage or []):
                is_def = False
        tag = t
        while isinstance(tag, (c_ast.TypeDecl, c_ast.PtrDecl, c_ast.ArrayDecl)):
            tag = tag.type
        if isinstance(tag, (c_ast.Struct, c_ast.Union, c_ast.Enum)) and tag.name and (
                getattr(tag, "decls", None) is not None or getattr(tag, "values", None) is not None):
            out.add(f"{type(tag).__name__.lower()} {tag.name}")
        if isinstance(tag, c_ast.Enum) and tag.values:
            out |= {v.name for v in tag.values.enumerators}
    # typedef of an inline struct/enum also defines the tag and enumerators
    if isinstance(e, c_ast.Typedef):
        tag = e.type
        while isinstance(tag, (c_ast.TypeDecl, c_ast.PtrDecl, c_ast.ArrayDecl)):
            tag = tag.type
        if isinstance(tag, (c_ast.Struct, c_ast.Union, c_ast.Enum)) and tag.name and (
                getattr(tag, "decls", None) is not None or getattr(tag, "values", None) is not None):
            out.add(f"{type(tag).__name__.lower()} {tag.name}")
        if isinstance(tag, c_ast.Enum) and tag.values:
            out |= {v.name for v in tag.values.enumerators}
    return out, is_def


def parse_program(path, bench_root, stub_dir):
    write_stubs(stub_dir)
    pp = preprocess(open(path, errors="replace").read(), os.path.dirname(path), bench_root, stub_dir)
    parser = c_parser.CParser()
    try:
        ast = parser.parse(PRELUDE + TU_PRELUDE + PARSE_ONLY + "\n" + pp, filename="<tu>")
    except Exception as e:  # noqa: BLE001
        raise SliceError(f"pycparser: {type(e).__name__}: {str(e)[:120]}")
    return ast


def slice_function(ast, func):
    exts = list(ast.ext)
    defs = {}  # name -> list of indices that define it
    decl_only = set()
    for i, e in enumerate(exts):
        names, is_def = _defines(e)
        for n in names:
            if is_def:
                defs.setdefault(n, []).append(i)
            else:
                decl_only.add(n)
    target = [i for i, e in enumerate(exts) if isinstance(e, c_ast.FuncDef) and e.decl.name == func]
    if len(target) != 1:
        raise SliceError("target not defined exactly once")
    keep, todo, missing = set(), [target[0]], set()
    while todo:
        i = todo.pop()
        if i in keep:
            continue
        keep.add(i)
        e = exts[i]
        r = _Refs()
        r.visit(e)
        names = r.names  # a local that shadows a file-scope name pulls that name in too: harmless
        own, _ = _defines(e)
        for n in names - own:
            if n in PROVIDED or n in ("void", "char", "short", "int", "long", "float", "double", "signed", "unsigned",
                                      "_Bool"):
                continue
            if n in defs:
                todo.extend(defs[n])
            elif n in decl_only or n.startswith(("libmin_", "libtarg_", "_pctype")):
                missing.add(n)
            # else: a local name / struct field: not file scope
    if missing:
        raise SliceError("needs external definitions: " + ", ".join(sorted(missing)[:8]))
    if any(isinstance(exts[i], c_ast.FuncDef) and exts[i].decl.name == "main" for i in keep):
        raise SliceError("closure contains main")
    gen = CGenerator()
    ctx, ref = [], None
    for i in sorted(keep):
        e = exts[i]
        if isinstance(e, c_ast.Typedef) and e.name in PROVIDED:
            continue
        if i == target[0]:
            ref = gen.visit(e)
            continue
        txt = gen.visit(e)
        ctx.append(txt if isinstance(e, c_ast.FuncDef) else txt + ";")
    proto = gen.visit(exts[target[0]].decl) + ";"
    # prototype goes after the type declarations it needs: emit it right before the first function or global
    # definition that follows the types, simplest correct place = after all typedef/tag-only declarations
    types = [t for t in ctx if not _is_object_or_func(t)]
    rest = [t for t in ctx if _is_object_or_func(t)]
    context = HEADER + "\n".join(types) + ("\n" if types else "") + proto + "\n" + "\n".join(rest) + ("\n" if rest else "")
    return context, ref + "\n"


def _is_object_or_func(txt):
    s = txt.lstrip()
    if s.startswith("typedef"):
        return False
    if re.match(r"^(struct|union|enum)\s+\w*\s*\{", s) and s.rstrip().endswith("};"):
        return False
    return True
