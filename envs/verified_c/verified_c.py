"""verified-c: rewrite / decompile C functions; reward = equivalence to the reference, decided by Proofline's grader.

Packaging for the open `verifiers` library (https://github.com/PrimeIntellect-ai/verifiers, MIT):
- classic API (verifiers 0.1.x, the format of most prime-environments packages): `load_environment(**kwargs)` returns a
  `vf.SingleTurnEnv` with a `datasets.Dataset` (columns prompt / answer / info / task) and a `vf.Rubric` whose
  reward function grades the model's last reply;
- v1 API (verifiers >= 0.5, `import verifiers.v1 as vf`): `VerifiedCTaskset` (a `vf.Taskset` of `VerifiedCTask`,
  each with a `@vf.reward`), exported via `__all__` so `vf-run verified-c` can discover it.
`load_environment` picks whichever API the installed library provides.

Reward: 1.0 proven equivalent; `bounded_reward` (default 1.0) for equivalent within stated bounds; 0.0 for a
behaviour difference (counterexample confirmed natively), a compile error, or a rejected candidate. Every accept
passes the grader's anti-vacuity guard first (grader.guard: the comparison must reach every line of the reference,
hold from arbitrary entry values of globals, and not be contradicted by a native random test); otherwise the verdict
is "vacuous" or "inconclusive". Undecided (inconclusive / unsupported / vacuous) grades have no correct reward: `undecided_reward` (default 0.0) is paid and the
`decided` metric is 0 so they can be filtered out of training or evaluation statistics.

Requirements on the evaluator host (grading runs there, not in a remote sandbox): clang 18 + opt-18, cbmc 5.95,
alive-tv (ALIVE_TV env var), and the Proofline engine (`mcdc` package, product/ of this repository) on sys.path.
Candidate code is compiled on the host and only ever executed through mcdc.sandbox (rlimits, no network).
"""
from __future__ import annotations

import asyncio
import functools
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from grader import DECIDED, extract_code, grade  # noqa: E402

TASKS = os.path.join(HERE, "tasks.jsonl")
SYSTEM_PROMPT = ("You are an expert C programmer. Answer with one ```c code block containing only the requested "
                 "function definition (and any new static helper functions).")


# found in the v0.1 test evaluation (results.md "Critical issue"): references read globals that are zero/NULL at
# program start and filled at run time, so wrong candidates can be proven from the initial state. Since v0.2 the
# grader's guard withholds those accepts itself (vacuous / inconclusive); excluding the tasks only saves grading time.
DEGENERATE = {"bb/life/getDown", "bb/life/getLeft", "bb/life/getRight", "bb/life/getUp", "bb/life/getUpLeft",
              "bb/life/getUpRight", "bb/bit-kernels/count_bits_table"}


def load_tasks(split="test", path=TASKS, verify_sha=True, exclude_degenerate=False):
    raw = open(path, "rb").read()
    if verify_sha:
        want = open(os.path.join(os.path.dirname(path), "tasks.sha256")).read().split()[0]
        if hashlib.sha256(raw).hexdigest() != want:
            raise ValueError("tasks.jsonl does not match tasks.sha256 (the frozen task list was modified)")
    tasks = [json.loads(ln) for ln in raw.decode().splitlines() if ln.strip()]
    return [t for t in tasks if (split in (None, "all") or t["split"] == split)
            and not (exclude_degenerate and t["id"] in DEGENERATE)]


@functools.lru_cache(maxsize=4096)
def _grade_cached(task_json, code, bounded_reward, mode):
    return grade(json.loads(task_json), code, mode=mode, bounded_reward=bounded_reward)


def grade_completion(task, completion_text, bounded_reward=1.0, mode="default"):
    """Grade a completion (markdown allowed) for a task dict; cached on (task, extracted code)."""
    key = json.dumps({k: task[k] for k in ("id", "func", "context", "reference")}, sort_keys=True)
    return _grade_cached(key, extract_code(completion_text), bounded_reward, mode)


def _last_text(completion):
    if isinstance(completion, str):
        return completion
    for m in reversed(completion or []):
        if m.get("role") == "assistant":
            c = m.get("content")
            return c if isinstance(c, str) else "".join(p.get("text", "") for p in (c or []) if isinstance(p, dict))
    return ""


# ------------------------------------------------------------------------------------------- classic verifiers API
def load_environment(split="test", bounded_reward=1.0, undecided_reward=0.0, task_types=None, tasks_path=None,
                     exclude_degenerate=True, mode="default", **kwargs):
    """Return the environment for the installed verifiers version (classic SingleTurnEnv, else the v1 Taskset)."""
    import verifiers as vf
    if not hasattr(vf, "SingleTurnEnv"):
        import verifiers.v1  # noqa: F401
        return VerifiedCTaskset(VerifiedCConfig(split=split, bounded_reward=bounded_reward,
                                                undecided_reward=undecided_reward, tasks_path=tasks_path or TASKS,
                                                exclude_degenerate=exclude_degenerate, mode=mode))
    from datasets import Dataset
    tasks = [t for t in load_tasks(split, tasks_path or TASKS, exclude_degenerate=exclude_degenerate) if not task_types or t["task_type"] in task_types]
    rows = [{"question": t["prompt"], "answer": "", "task": "verified-c/" + t["task_type"],
             "info": json.dumps({k: t[k] for k in ("id", "func", "context", "reference", "task_type")})}
            for t in tasks]
    ds = Dataset.from_list(rows)

    def _g(completion, info):
        task = json.loads(info) if isinstance(info, str) else info
        return grade_completion(task, _last_text(completion), bounded_reward, mode)

    async def equivalence(completion, info, **_):
        g = await asyncio.to_thread(_g, completion, info)
        return float(g["reward"]) if g["reward"] is not None else float(undecided_reward)

    async def decided(completion, info, **_):
        g = await asyncio.to_thread(_g, completion, info)  # cached: no second grading
        return 1.0 if g["verdict"] in DECIDED else 0.0

    rubric = vf.Rubric(funcs=[equivalence, decided], weights=[1.0, 0.0])
    return vf.SingleTurnEnv(dataset=ds, eval_dataset=ds, system_prompt=SYSTEM_PROMPT, rubric=rubric, **kwargs)


# ------------------------------------------------------------------------------------------------ verifiers v1 API
try:
    import verifiers.v1 as _vf1
except Exception:  # noqa: BLE001  (classic verifiers or none installed)
    _vf1 = None

if _vf1 is not None:
    class VerifiedCData(_vf1.TaskData):
        func: str
        context: str
        reference: str
        """Ground truth; stays on the evaluator, never in the prompt of decompile tasks."""
        task_type: str

    class VerifiedCConfig(_vf1.TasksetConfig):
        split: str = "test"
        bounded_reward: float = 1.0
        undecided_reward: float = 0.0
        tasks_path: str = TASKS
        exclude_degenerate: bool = True
        mode: str = "default"
        """"default": proven or bounded pays; "strict": only proven pays."""

    class VerifiedCTask(_vf1.Task[VerifiedCData]):
        bounded_reward: float = 1.0
        undecided_reward: float = 0.0
        mode: str = "default"

        @_vf1.stop
        async def single_turn(self, trace: _vf1.Trace) -> bool:
            return trace.num_turns >= 1

        def _grade(self, trace):
            d = self.data
            return grade_completion({"id": d.id, "func": d.func, "context": d.context, "reference": d.reference},
                                    trace.last_reply or "", self.bounded_reward, self.mode)

        @_vf1.reward(weight=1.0)
        async def equivalence(self, trace: _vf1.Trace) -> float:
            g = await asyncio.to_thread(self._grade, trace)
            return float(g["reward"]) if g["reward"] is not None else float(self.undecided_reward)

        @_vf1.metric
        async def decided(self, trace: _vf1.Trace) -> float:
            g = await asyncio.to_thread(self._grade, trace)
            return 1.0 if g["verdict"] in DECIDED else 0.0

    class VerifiedCTaskset(_vf1.Taskset[VerifiedCTask, VerifiedCConfig]):
        def load(self):
            out = []
            for t in load_tasks(self.config.split, self.config.tasks_path, exclude_degenerate=self.config.exclude_degenerate):
                task = VerifiedCTask(VerifiedCData(id=t["id"], name=t["id"], prompt=t["prompt"],
                                                   system_prompt=SYSTEM_PROMPT, func=t["func"], context=t["context"],
                                                   reference=t["reference"], task_type=t["task_type"]),
                                     self.config.task)
                task.bounded_reward, task.undecided_reward = self.config.bounded_reward, self.config.undecided_reward
                task.mode = self.config.mode
                out.append(task)
            return out

    __all__ = ["VerifiedCTaskset", "load_environment"]
else:
    VerifiedCTaskset = VerifiedCConfig = None
    __all__ = ["load_environment"]
