"""Native lockstep differential testing of two versions of a C function (integer parameters and return value).

Used after a bounded verdict from either reasoning backend: a bounded result only covers executions within the loop
or buffer bound, and a real difference can sit just beyond it. A mismatch here is a natively observed difference;
no mismatch is evidence, not proof, and is reported as such.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile

from . import sandbox
from .alive_equiv import CLANG, INT_TYPES, _run, _signature

DIFF_N = 20000
BUDGET = 10  # CPU seconds (the sandbox kills at 20) for the native comparison; the calls made in that time are reported
DIFF_ELEMS = 256  # buffer length (elements) in the native differential
UBSAN = ["-fsanitize=undefined", "-fno-sanitize=vptr,function", "-fsanitize-minimal-runtime", "-fsanitize-recover=all"]


PTR = re.compile(r"^(?:const\s+|volatile\s+)*(.+?)\s*\*\s*(?:const|restrict|volatile)?\s*$")


def _kinds(pt):
    """per parameter: ("i", C type) for an integer, ("p", element C type) for a pointer to integers; None otherwise."""
    out = []
    for t in pt:
        t = re.sub(r"\b(restrict|__restrict)\b", "", t).strip()
        if t in INT_TYPES:
            out.append(("i", INT_TYPES[t]))
            continue
        m = PTR.match(t)
        if m and m.group(1).strip() in INT_TYPES:
            out.append(("p", INT_TYPES[m.group(1).strip()]))
            continue
        return None
    return out


def differential(old, new, func, flags=(), extra=(), n=DIFF_N):
    """Bounded results only hold within their bounds. Run both versions natively, in lockstep, on boundary values then
    pseudo-random inputs: integers, and integer buffers of 1-64 elements (same contents for both versions) placed right
    before an inaccessible page so writes past the end trap. Compared: the return value and every buffer's contents.
    Returns ("diff", k, args, old_out, new_out) for the first differing call k, ("same", calls) or None when it cannot
    run (unsupported signature, build failure, timeout, no call completed). The comparison stops, without a claim, at
    the first call on which either version has undefined behaviour (UBSan) or traps. Stateful functions are called in
    the same sequence in both versions, so a difference at k > 0 depends on the k earlier calls."""
    sig = _signature(old, func, flags)
    if sig is None or func == "main":
        return None
    ret, pt, names = sig
    kinds = _kinds(pt)
    if kinds is None or len(pt) > 8 or (ret != "void" and ret not in INT_TYPES):
        return None
    if ret == "void" and not any(k == "p" for k, _ in kinds):
        return None  # nothing observable to compare
    np_ = len(pt)
    proto = ", ".join(f"{t} *p{i}" if k == "p" else f"{t} p{i}" for i, (k, t) in enumerate(kinds)) or "void"
    call = ", ".join(f"p{i}" for i in range(np_))
    body = f"return (long long){func}({call});" if ret != "void" else f"{func}({call}); return 0;"
    cargs = ", ".join(f"({t} *)b[{i}]" if k == "p" else f"({t})v[{i}]" for i, (k, t) in enumerate(kinds))
    ptrs = [i for i, (k, _) in enumerate(kinds) if k == "p"]
    sizes = "{" + ", ".join(f"sizeof({t})" for _, t in kinds) + "}" if kinds else "{0}"
    isptr = "{" + ", ".join("1" if k == "p" else "0" for k, _ in kinds) + "}" if kinds else "{0}"
    signed = "{" + ", ".join("0" if t.startswith("unsigned") or t == "_Bool" else "1" for _, t in kinds) + "}" if kinds else "{0}"
    with tempfile.TemporaryDirectory(prefix="pl_diff_") as td:
        objs = []
        for tag, path in (("a", old), ("b", new)):
            w = os.path.join(td, tag + ".c")
            open(w, "w").write(f'#define main pl_unused_main_{tag}\n#include "{os.path.abspath(path)}"\n'
                               f"long long pl_call_{tag}({proto}) {{ {body} }}\n")
            o = os.path.join(td, tag + ".o")
            if _run([CLANG, "-O0", "-w", "-std=gnu11", *UBSAN, *flags, "-c", w, "-o", o]).returncode:
                return None
            _run(["objcopy", "-G", f"pl_call_{tag}", o])
            objs.append(o)
        decl = f"long long pl_call_a({proto}); long long pl_call_b({proto});"
        m = os.path.join(td, "m.c")
        open(m, "w").write(f"""#define _GNU_SOURCE
#include <stdio.h>
#include <string.h>
#include <signal.h>
#include <unistd.h>
#include <time.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/time.h>
{decl}
#define NP {max(np_, 1)}
#define HASPTR {1 if ptrs else 0}
#define PG 4096
static unsigned long long s = 88172645463325252ULL;
static unsigned long long nx(void) {{ s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; }}
/* UBSan minimal-runtime handlers: undefined behaviour in either version ends the comparison (no claim is made on it,
   and state left by it could make later calls differ for that reason alone) */
static volatile int pl_ub;
#define H(x) void __ubsan_handle_##x##_minimal(void) {{ pl_ub = 1; }} void __ubsan_handle_##x##_minimal_abort(void) {{ pl_ub = 1; }}
H(add_overflow) H(sub_overflow) H(mul_overflow) H(negate_overflow) H(divrem_overflow) H(shift_out_of_bounds)
H(out_of_bounds) H(implicit_conversion) H(pointer_overflow) H(load_invalid_value) H(builtin_unreachable)
H(missing_return) H(vla_bound_not_positive) H(nonnull_arg) H(nonnull_return) H(type_mismatch) H(alignment_assumption)
H(float_cast_overflow) H(invalid_builtin) H(function_type_mismatch) H(cfi_check_fail) H(nullability_arg) H(nullability_return)
static volatile long K;
static int RF = 1;  /* results go to a private copy of stdout; the functions' own output is discarded */
static volatile int DONE;
static volatile int INNEW; static volatile long long RA; static char ARGS[16384];
/* a trap or exit() while the rewrite runs, after the original returned on the same input: a behaviour change
   (reported as "crash"; its validity is then decided by the semantic check); the CPU timer (SIGVTALRM) and anything
   outside the rewrite's call: stop, no claim */
static void trap(int sig) {{ char m[48 + sizeof ARGS]; int l = INNEW && sig != SIGVTALRM ? snprintf(m, sizeof m, "DIFF %ld %lld crash%s\\n", K, RA, ARGS)
                                                    : snprintf(m, sizeof m, "SAME %ld\\n", K); write(RF, m, l); _exit(0); }}
static void at_exit(void) {{ if (!DONE) trap(0); }}  /* exit(): in the original, stop (no claim); in the rewrite, a change */
static const long long B[] = {{0, 1, -1, 2, -2, 7, 10, 31, 32, 100, 127, -128, 255, 1000, 65535, 2147483647LL, -2147483648LL}};
static const int ES[] = {sizes}, IP[] = {isptr}, SG[] = {signed};
static unsigned char *reg[2][NP], *in[NP];
/* a buffer of len bytes that ends exactly where an inaccessible page starts; the bytes before it are zero */
static unsigned char *place(int side, int i, int len) {{ memset(reg[side][i], 0, PG); return reg[side][i] + PG - len; }}
static long long elem(const unsigned char *p, int e, int sg) {{
  long long x = 0; memcpy(&x, p, e);
  if (sg && e < 8 && (x >> (8 * e - 1)) & 1) x -= 1LL << (8 * e);
  return x; }}
static void show(char *o, size_t cap, const unsigned char *p, int e, int sg, int len) {{
  size_t u = 0; u += snprintf(o + u, cap - u, "{{");
  for (int j = 0; j < len / e && u < cap - 24; j++) u += snprintf(o + u, cap - u, "%s%lld", j ? "," : "", elem(p + j * e, e, sg));
  snprintf(o + u, cap - u, "}}"); }}
int main(void) {{
  long long v[NP] = {{0}}; void *ba[NP], *bb[NP]; int L[NP] = {{0}};
  static char alt[1 << 16]; stack_t ss = {{.ss_sp = alt, .ss_size = sizeof alt}}; sigaltstack(&ss, 0);  /* stack overflow */
  struct sigaction sa = {{.sa_handler = trap, .sa_flags = SA_ONSTACK}};
  sigaction(SIGSEGV, &sa, 0); sigaction(SIGBUS, &sa, 0); sigaction(SIGFPE, &sa, 0); sigaction(SIGVTALRM, &sa, 0);
  atexit(at_exit);
  RF = dup(1); freopen("/dev/null", "w", stdout);
  struct itimerval it = {{{{0, 0}}, {{{BUDGET} + 3, 0}}}}; setitimer(ITIMER_VIRTUAL, &it, 0);  /* a runaway call */
  for (int i = 0; i < NP; i++) for (int side = 0; side < 2; side++) {{
    unsigned char *r = mmap(0, 2 * PG, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (r == MAP_FAILED) return 3;
    mprotect(r + PG, PG, PROT_NONE); reg[side][i] = r; }}
  for (int i = 0; i < NP; i++) in[i] = reg[0][i] ? (unsigned char *)mmap(0, PG, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0) : 0;
  for (long k = 0; k < {n}; k++) {{
    K = k;
    if ((k & 7) == 0 && clock() > {BUDGET} * (long)CLOCKS_PER_SEC) {{ DONE = 1; dprintf(RF, "SAME %ld\\n", k); return 0; }}
    /* buffers: always 256 elements (functions on fixed-size arrays read a whole block); sizes/indexes stay small */
    int len = {DIFF_ELEMS}, lim = (int[]){{4, 16, 64, 256}}[k < 1000 ? k % 4 : nx() % 4];
    for (int i = 0; i < {np_}; i++) {{
      if (IP[i]) {{
        L[i] = len * ES[i];
        ba[i] = place(0, i, L[i]); bb[i] = place(1, i, L[i]);
        /* element values: mostly small (as data usually is), sometimes any bit pattern */
        for (int j = 0; j < len; j++) {{ long long x = k % 4 == 3 ? (long long)nx() : (long long)(nx() % (k % 2 ? 16 : 256));
                                        memcpy((unsigned char *)ba[i] + j * ES[i], &x, ES[i]); }}
        memcpy(bb[i], ba[i], L[i]); memcpy(in[i], ba[i], L[i]);
      }} else if (HASPTR) v[i] = k < 1000 ? (long long[]){{0, 1, lim - 1, lim}}[(k / 4 + i) % 4] : (long long)(nx() % (lim + 1));
      /* with buffers, integers usually index or size them: keep them within the buffer so inputs stay valid */
      else v[i] = k < 1000 ? B[(k / (i ? 17 * i : 1)) % 17]
                     : (k % 3 == 0 ? (long long)(nx() % (len + 1)) : k % 3 == 1 ? (long long)(nx() % 64) : (long long)nx());
    }}
    pl_ub = 0;
    long long ra, rb;
    {{ void **b = ba; ra = pl_call_a({cargs}); }}
    if (pl_ub) {{ DONE = 1; dprintf(RF, "SAME %ld\\n", k); return 0; }}  /* UB in the original: no claim */
    {{ size_t u = 0; ARGS[0] = 0;
      for (int i = 0; i < {np_}; i++) {{
        if (IP[i]) {{ char x[4000]; show(x, sizeof x, in[i], ES[i], SG[i], L[i]); u += snprintf(ARGS + u, sizeof ARGS - u, " %s", x); }}
        else u += snprintf(ARGS + u, sizeof ARGS - u, " %lld", v[i]);
      }} }}
    RA = ra; INNEW = 1;
    {{ void **b = bb; rb = pl_call_b({cargs}); }}
    INNEW = 0;
    int ubn = pl_ub;  /* UB in the rewrite only, on an input the original handles: a behaviour change */
    static char oa[8192], ob[8192];
    int bad = -1;
    for (int i = 0; i < {np_}; i++) if (IP[i] && memcmp(ba[i], bb[i], L[i])) {{ bad = i; break; }}
    if (ra != rb || bad >= 0 || ubn) {{
      if (ubn) {{ snprintf(oa, sizeof oa, "%lld", ra); snprintf(ob, sizeof ob, "undefined-behaviour"); }}
      else if (bad >= 0) {{ char x[4000]; show(x, sizeof x, ba[bad], ES[bad], SG[bad], L[bad]); snprintf(oa, sizeof oa, "*p%d=%s", bad, x);
                      show(x, sizeof x, bb[bad], ES[bad], SG[bad], L[bad]); snprintf(ob, sizeof ob, "*p%d=%s", bad, x); }}
      else {{ snprintf(oa, sizeof oa, "%lld", ra); snprintf(ob, sizeof ob, "%lld", rb); }}
      DONE = 1; dprintf(RF, "DIFF %ld %s %s%s\\n", k, oa, ob, ARGS); return 0;
    }}
  }}
  DONE = 1; dprintf(RF, "SAME %d\\n", {n}); return 0; }}
""")
        exe = os.path.join(td, "x")
        if _run([CLANG, "-O0", "-w", "-no-pie", m, *objs, *extra, *flags, "-lm", "-o", exe]).returncode:
            return None
        try:
            out = sandbox.run([exe], capture_output=True, text=True, timeout=60)
        except subprocess.SubprocessError:
            return None
    w = (out.stdout.strip().splitlines() or [""])[-1].split()
    if out.returncode == 0 and w[:1] == ["DIFF"]:
        nm = lambda t: re.sub(r"^\*p(\d+)=", lambda m: f"*{names[int(m.group(1))] or 'p' + m.group(1)}=", t)
        return "diff", int(w[1]), {(names[i] or f"arg{i}"): (int(x) if kinds[i][0] == "i" else x)
                                   for i, x in enumerate(w[4:4 + np_])}, nm(w[2]), nm(w[3])
    if out.returncode == 0 and w[:1] == ["SAME"] and int(w[1]) > 0:
        return "same", int(w[1])
    return None
