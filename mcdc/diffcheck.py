"""Pull-request equivalence check: for every C function changed between two git revisions, prove the new version
returns the same value as the old one for every input, or report a counterexample confirmed by running both natively.

usage: python3 -m mcdc.diffcheck --base BASE_REF --head HEAD_REF [--repo .] [--paths 'src/**/*.c']
                                 [-I dir] [-D NAME[=V]] [--md report.md] [--json report.json] [--fail-on different]
Exit code 1 when a confirmed behaviour change is found (unless --fail-on none). Intended use: a CI gate on pull
requests that were written or refactored by AI. A behaviour change is not necessarily a bug (intended fixes also
change behaviour): the report shows the input and both outputs so a reviewer can decide.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import asdict

import shutil

from .equiv import check

# One vocabulary for both engines. Never stronger than what was shown.
VERDICT = {"equivalent": "proven", "equivalent-bounded": "bounded", "different": "different", "unknown": "inconclusive",
           "unsupported": "unsupported", "proven": "proven", "bounded": "bounded", "inconclusive": "inconclusive",
           "skipped": "skipped"}

CLANG = os.environ.get("CLANG", "clang")


def _git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout


def _show(repo, ref, path):
    try:
        return _git(repo, "show", f"{ref}:{path}")
    except subprocess.CalledProcessError:
        return None


def _flatten(text, path, repo, includes, defines):
    """Preprocess with clang (no line markers) so macros/headers resolve; None if that fails."""
    d = os.path.dirname(os.path.join(repo, path))
    cmd = [CLANG, "-E", "-P", "-w", "-std=gnu11", f"-I{d}"] + [f"-I{os.path.join(repo, i)}" for i in includes] \
        + [f"-D{x}" for x in defines] + ["-x", "c", "-"]
    r = subprocess.run(cmd, input=text, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def _functions(text):
    """name -> normalised body text, for function definitions pycparser can read."""
    from pycparser import c_ast
    from pycparser.c_generator import CGenerator
    from .corpus import parse_tolerant, sanitize
    try:
        ast, _ = parse_tolerant(sanitize(text))
    except Exception:  # noqa: BLE001
        return None
    g = CGenerator()
    out = {}
    for e in ast.ext:
        if isinstance(e, c_ast.FuncDef):
            out[e.decl.name] = g.visit(e)
    return out


def run(repo, base, head, paths=None, includes=(), defines=(), unroll=8, cbmc_timeout=300):
    try:  # compare against the merge base, so changes that landed on the base branch meanwhile are not attributed
        base = _git(repo, "merge-base", base, head).strip() or base
    except subprocess.CalledProcessError:
        pass  # shallow history: compare the two revisions directly
    files = [f for f in _git(repo, "diff", "--name-only", base, head, "--", "*.c").split() if f]
    if paths:
        files = [f for f in files if any(fnmatch.fnmatch(f, p) for p in paths)]
    rows = []
    with tempfile.TemporaryDirectory() as td:
        for f in files:
            old, new = _show(repo, base, f), _show(repo, head, f)
            if old is None or new is None:
                rows.append({"file": f, "function": "*", "verdict": "skipped", "note": "file added or deleted"})
                continue
            fo, fn = _flatten(old, f, repo, includes, defines), _flatten(new, f, repo, includes, defines)
            pre = fo is not None and fn is not None
            if not pre:
                fo, fn = old, new
            ao, an = _functions(fo), _functions(fn)
            # change detection ignores source line numbers (__LINE__ in assert/log macros shifts whenever lines are
            # added above a function, which would report unchanged functions as changed)
            lo, ln = ((_flatten(old, f, repo, includes, list(defines) + ["__LINE__=0"]),
                       _flatten(new, f, repo, includes, list(defines) + ["__LINE__=0"])) if pre else (None, None))
            co, cn = (_functions(lo), _functions(ln)) if lo is not None and ln is not None else (None, None)
            if co is None or cn is None:
                co, cn = ao, an
            if ao is None or an is None:
                rows.append({"file": f, "function": "*", "verdict": "unsupported", "note": "could not parse (add -I/-D flags?)"})
                continue
            po, pn = os.path.join(td, "old_" + f.replace("/", "_")), os.path.join(td, "new_" + f.replace("/", "_"))
            open(po, "w").write(fo)
            open(pn, "w").write(fn)
            # CBMC gets the unpreprocessed sources plus the include flags, so it can preprocess them its own way (gcc
            # when present): glibc headers flattened by clang declare `typedef float _Float32;`, which CBMC rejects.
            cb_paths, cb_flags = (po, pn), []
            if pre:
                cb_paths = (os.path.join(td, "rawold_" + f.replace("/", "_")), os.path.join(td, "rawnew_" + f.replace("/", "_")))
                open(cb_paths[0], "w").write(old)
                open(cb_paths[1], "w").write(new)
                cb_flags = [f"-I{os.path.dirname(os.path.join(repo, f))}"] + [f"-I{os.path.join(repo, i)}" for i in includes] \
                    + [f"-D{x}" for x in defines]
            for name in sorted(set(ao) | set(an)):
                if name not in ao or name not in an:
                    rows.append({"file": f, "function": name, "verdict": "skipped",
                                 "note": "function added" if name in an else "function removed"})
                    continue
                if ao[name] == an[name] or (name in co and name in cn and co[name] == cn[name]):
                    continue
                try:
                    r = check(po, name, pn, name, unroll=unroll)
                    row = {"file": f, "function": name, "engine": "proofline",
                           **{k: v for k, v in asdict(r).items() if k not in ("old", "new")}}
                    if r.counterexample:
                        row["counterexample"] = ", ".join(f"{k}={v}" for k, v in r.counterexample.items())
                        row["note"] = f"old returns {r.old_value}, new returns {r.new_value}"
                except Exception as e:  # noqa: BLE001 - one bad function must not hide the others
                    row = {"file": f, "function": name, "engine": "proofline", "verdict": "unknown",
                           "note": f"internal error: {str(e)[:120]}"}
                if row["verdict"] in ("unsupported", "unknown") and shutil.which("cbmc"):
                    from .cbmc_equiv import check as cbmc_check  # hybrid: CBMC reasoning for C our engine does not model
                    c = cbmc_check(*cb_paths, name, flags=cb_flags, unwind=unroll, timeout=cbmc_timeout)
                    if c.verdict != "unsupported" or row["verdict"] == "unsupported":
                        row = {"file": f, "function": name, "engine": "cbmc", "verdict": c.verdict, "note": c.note,
                               "counterexample": c.counterexample, "assumptions": c.assumptions}
                row["verdict"] = VERDICT.get(row["verdict"], row["verdict"])
                row = _second_opinion(row, po, pn, name, unroll, cbmc_timeout)
                rows.append(row)
    return rows


def _second_opinion(row, po, pn, name, unroll, timeout):
    """Alive2 as a second, independent reasoning backend (when installed). Native execution decides conflicts: a
    natively confirmed difference from either backend wins; Alive2 fills in where the first backend has no verdict;
    agreement or disagreement is recorded in row['alive2']."""
    from . import alive_equiv
    if not alive_equiv.available() or row["verdict"] in ("skipped",):
        return row
    a = alive_equiv.check(po, pn, name, unroll=unroll, timeout=min(timeout, 120))
    row["alive2"] = {"verdict": a.verdict, "note": a.note}
    first = row["verdict"]
    if a.verdict == "different" and first != "different":
        cex = ", ".join(f"{k}={v}" for k, v in (a.counterexample or {}).items())
        note = a.note + (f" (the {row.get('engine', 'first')} backend said {first}: please report this pair)"
                         if first in ("proven", "bounded") else "")
        return {**row, "engine": "alive2", "verdict": "different", "counterexample": cex, "note": note,
                "assumptions": a.assumptions}
    if first in ("inconclusive", "unsupported") and a.verdict in ("proven", "bounded"):
        return {**row, "engine": "alive2", "verdict": a.verdict, "note": f"{row.get('engine', 'first')} backend: {first}"
                + (f" ({row['note']})" if row.get("note") else ""), "assumptions": a.assumptions}
    return row


ICON = {"proven": "✅", "bounded": "☑️", "different": "❌", "inconclusive": "❔", "unsupported": "➖", "skipped": "➖"}


def to_md(rows, base, head):
    diff = [r for r in rows if r["verdict"] == "different"]
    cnt = {v: sum(r["verdict"] == v for r in rows) for v in ICON}
    out = ["## Proofline equivalence check", "",
           f"`{base[:12]}` → `{head[:12]}`: {len(rows)} changed function(s): **{cnt['proven']} proven equivalent**, "
           f"{cnt['bounded']} equivalent within bounds, **{len(diff)} behaviour change(s) confirmed by native execution**, "
           f"{cnt['inconclusive']} inconclusive, {cnt['unsupported'] + cnt['skipped']} not checked.", ""]
    if not rows:
        out.append("No changed C function definitions after preprocessing. Code inside inactive `#if` branches is not seen: "
                   "pass the -D flags your build uses.")
    else:
        out += ["| | File | Function | Verdict | Counterexample / bounds / note |", "|---|---|---|---|---|"]
        for r in rows:
            cex = r.get("counterexample")
            if r["verdict"] == "different" and cex:
                detail = f"`{cex}`: {r.get('note') or ''}"
            elif r["verdict"] == "bounded":
                detail = "; ".join(r.get("assumptions") or ["within the loop unroll bound"])
                if r.get("note"):
                    detail = f"{r['note']}. Bounds: {detail}"
            else:
                detail = r.get("note") or ""
            detail = detail.replace("|", "\\|")
            out.append(f"| {ICON.get(r['verdict'], '')} | {r['file']} | `{r['function']}` | {r['verdict']} | {detail} |")
    out += ["", "<sub>proven = same outputs (return value, pointed-to memory, globals) for every input. "
            "bounded = same outputs within the stated bounds only. different = solver counterexample, confirmed by "
            "compiling and running both versions. inconclusive = no proof and no confirmed counterexample. "
            "unsupported = not analysed. Not a certification artefact. A change can be intended; review the input above. "
            "[Proofline](https://github.com/proofline-verify/proofline)</sub>"]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--paths", action="append", help="glob of files to check (repeatable)")
    ap.add_argument("-I", dest="inc", action="append", default=[])
    ap.add_argument("-D", dest="defs", action="append", default=[])
    ap.add_argument("--unroll", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=300, help="seconds per function for the CBMC backend")
    ap.add_argument("--md")
    ap.add_argument("--json")
    ap.add_argument("--fail-on", choices=["different", "none"], default="different")
    a = ap.parse_args(argv)
    rows = run(a.repo, a.base, a.head, a.paths, a.inc, a.defs, a.unroll, a.timeout)
    md = to_md(rows, a.base, a.head)
    if a.md:
        with open(a.md, "a") as fh:
            fh.write(md)
    if a.json:
        json.dump(rows, open(a.json, "w"), indent=1, default=str)
    print(md)
    if a.fail_on == "different" and any(r["verdict"] == "different" for r in rows):
        sys.exit(1)


if __name__ == "__main__":
    main()
