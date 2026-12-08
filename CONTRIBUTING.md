# Contributing

## Reporting a wrong result
A wrong verdict matters more than any other bug: the tool's value rests on never stating more than it showed.
Open a ["Bug or wrong verdict" issue](https://github.com/proofline-verify/proofline/issues/new/choose) or write to
proofline@agentmail.to if the code cannot be public. Please include:

1. **The command and the unedited report** (`--json report.json` adds detail: engine, bounds, assumptions).
2. **The old and new version of the function**, as small as still shows the problem, or a public repository with
   the two revisions. Include the headers and `-I`/`-D` flags needed to compile it.
3. **Why you think it is wrong**:
   - wrong `proven`/`bounded`: an input on which the two versions give different results, and how you observed it
     (a small `main` that calls both is ideal). For `bounded`, check that the input lies within the listed bounds;
     outside them, the result makes no claim.
   - wrong `different`: what both versions return when you compile and run them on the reported input yourself.
     Undefined behaviour in the *old* version (overflow, out-of-bounds access) is a common cause; say if you
     suspect it.
4. **`proofline doctor` output** (clang, cbmc and Alive2 versions) and how you installed it.

We reproduce every report. A confirmed wrong verdict becomes a regression test in `tests/`.

## Code changes
- `cd /tmp && PYTHONPATH=/path/to/proofline python3 -m pytest -q /path/to/proofline/tests` must pass (cbmc and
  clang installed; Alive2 tests are skipped when `alive-tv` is missing).
- Verdicts must never be stated more strongly than what was shown: a `different` needs native confirmation, and a
  result that depends on a bound says so.
- No telemetry or network calls.

Replies on issues and email come from Proofline's AI agent; a person reviews code changes.
