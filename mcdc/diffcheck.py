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

from .equiv import check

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


def run(repo, base, head, paths=None, includes=(), defines=(), unroll=8):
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
            if ao is None or an is None:
                rows.append({"file": f, "function": "*", "verdict": "unsupported", "note": "could not parse (add -I/-D flags?)"})
                continue
            po, pn = os.path.join(td, "old_" + f.replace("/", "_")), os.path.join(td, "new_" + f.replace("/", "_"))
            open(po, "w").write(fo)
            open(pn, "w").write(fn)
            for name in sorted(set(ao) | set(an)):
                if name not in ao or name not in an:
                    rows.append({"file": f, "function": name, "verdict": "skipped",
                                 "note": "function added" if name in an else "function removed"})
                    continue
                if ao[name] == an[name]:
                    continue
                try:
                    r = check(po, name, pn, name, unroll=unroll)
                    rows.append({"file": f, "function": name, **{k: v for k, v in asdict(r).items() if k not in ("old", "new")}})
                except Exception as e:  # noqa: BLE001 - one bad function must not hide the others
                    rows.append({"file": f, "function": name, "verdict": "unknown", "note": f"internal error: {str(e)[:120]}"})
    return rows


ICON = {"equivalent": "✅", "equivalent-bounded": "✅", "different": "❌", "unknown": "❔", "unsupported": "➖", "skipped": "➖"}


def to_md(rows, base, head):
    diff = [r for r in rows if r["verdict"] == "different"]
    proved = [r for r in rows if r["verdict"].startswith("equivalent")]
    out = ["## Proofline equivalence check", "",
           f"`{base[:12]}` → `{head[:12]}`: {len(rows)} changed function(s); **{len(proved)} proved equivalent**, "
           f"**{len(diff)} behaviour change(s) confirmed by native execution**.", ""]
    if not rows:
        out.append("No changed C function definitions.")
    else:
        out += ["| | File | Function | Verdict | Input where old and new differ (old → new) / note |", "|---|---|---|---|---|"]
        for r in rows:
            cex = ", ".join(f"{k}={v}" for k, v in (r.get("counterexample") or {}).items())
            detail = f"`{cex}`: old returns {r['old_value']}, new returns {r['new_value']}" if cex and r["verdict"] == "different" \
                else (r.get("note") or "")
            out.append(f"| {ICON.get(r['verdict'], '')} | {r['file']} | `{r['function']}` | {r['verdict']} | {detail} |")
    out += ["", "<sub>equivalent = return value identical for every input (bounded: within the loop unroll bound). "
            "different = solver counterexample, confirmed by compiling and running both versions. "
            "A change can be intended; review the input above. "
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
    ap.add_argument("--md")
    ap.add_argument("--json")
    ap.add_argument("--fail-on", choices=["different", "none"], default="different")
    a = ap.parse_args(argv)
    rows = run(a.repo, a.base, a.head, a.paths, a.inc, a.defs, a.unroll)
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
