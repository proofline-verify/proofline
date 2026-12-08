# One-page site (GitHub Pages): outline and recommendation

Not built. Recommendation: **do not build it yet.** Revisit once one of the triggers below holds.

## Would it add anything over the README?
Today, little. Visitors come from GitHub links, and the README already shows a real report, install, run, Action
and limits on the first screen. A second page would have to be kept in sync with the README, and drift between the
two risks stating more than was verified. What a page could add that a README cannot:
- a readable side-by-side view of a counterexample (old code, new code, the input, both outputs);
- a browsable table of the benchmark results (the 96 confirmed differences, the 24 that pass the programs' own tests),
  each linking to the two function versions. Today that report is not public at all; publishing it in the repository
  (`docs/`) matters more than any site;
- a URL that does not look like a code repository, for readers who are not developers (assessors, managers).

Triggers to build it: the benchmark report is public and someone asks for a browsable form of it; or a non-developer
audience (a certification or safety team) is being addressed; or traffic arrives from outside GitHub.

## Outline (if built)
Single static page from `docs/` (no framework, no analytics, no external fonts or scripts, no cookies).
1. Header: name, the two-sentence description from the README, links to GitHub and the install command.
2. One real example: old code | new code | input | old output | new output, from the sds trial or the benchmark.
   Verbatim tool output underneath.
3. Install and run: the same three commands as the README (pipx, `proofline check`, Docker), copied from the README
   by a script, not by hand, and run in CI.
4. Verdicts: the five-row table.
5. Evidence: benchmark numbers with a link to the full per-pair report and the reproduction command; the real-repo
   trial with its low coverage stated as plainly as in the README.
6. Limits: the README list, unchanged.
7. Feedback: issue templates and proofline@agentmail.to; "no telemetry".
No marketing adjectives, no "finds bugs", no customer logos or quotes that do not exist.
