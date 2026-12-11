"""LedgerBudget: the eval harness's spend guard, a port of the T-80 `benchmark/budget.py` ledger (DESIGN 4.3, 8.5).

* Caps come from the committed `eval/budget.json`, which names the approving question. `load_budget_config` refuses a
  config whose question is not in `state/QUESTIONS.md` marked answered with the matching option.
* A JSONL ledger records every call (phase, task, tokens, model). Spend is recomputed from tokens at the configured
  price, so the stored `usd` is informational (as in T-80).
* Before each call the worst case (everything the hold estimates, priced as if as much of it as the output cap allows were
  output) must fit the phase group's sub-cap AND the total cap, or the call is refused with BudgetExceeded.
* Holds are durable (M6): before a call a `hold` row with its worst-case dollars is appended under an `fcntl.flock` on the
  ledger file, together with the cap check. `spent()` counts a hold with no `settle` row (carrying its hold id) at its worst
  case, so a killed process cannot let a later call pass a cap.
* A call that may have run but left nothing usable (failed with zero tokens reported) is charged its worst case.
* Reasoning headroom must be 0 so the cap sent is the cap in the table.
* It implements the `Budget` protocol of `app.tender.llm` (hold/settle) but imports nothing from `app`: it never calls
  `reserve()` and never writes `ai_usage`, so the harness is bound by this ledger and not by the app's tenant caps.
"""
from __future__ import annotations

import fcntl
import json
import math
import os
import re
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = HERE / "budget.json"
DEFAULT_LEDGER = HERE / "ledger.jsonl"
# T-356 (review T-343 S1): test-only switch that lets a live Ledger live outside eval/ (the name is still enforced). A module
# attribute, not an environment variable, so a shell export or a subprocess cannot carry it into a live CLI; tests turn it on
# with monkeypatch.setattr(ledger, "_TEST_ALLOW_ANYWHERE", True).
_TEST_ALLOW_ANYWHERE = False
DRY_MODEL = "fake"


class BudgetExceeded(RuntimeError):
    pass


class BudgetConfigError(ValueError):
    pass


# Q-19 answer A, pinned in code so an edited budget.json cannot loosen it (reviewer S2).
APPROVED_MODEL = "gpt-5-mini"
APPROVED_TOTAL = 6.00
# T-233: scored_l3 1.95 -> 1.50 and tuning_v3 0.45 (Studio Lead correction, 2026-11-29); recording_l3 stays 1.45; total unchanged.
# T-234: scored_l3 1.50 -> 1.25 and tuning_v32 0.25 (Studio Lead, 2026-11-29); total unchanged.
# T-237: scored_l3 1.25 -> 1.10 and tuning_v34 0.15 (Studio Lead, 2026-11-29T21:25Z); total unchanged.
# T-238: scored_l3 1.10 -> 0.70 and tuning_v35 0.40 (Studio Lead, 2026-11-29T22:30Z); total unchanged.
# T-262 part 3: recording_l3 1.45 -> 1.15 and sealed_m3 0.30 (Studio Lead, 2026-12-01); total unchanged.
# T-293: recording_l3 1.15 -> 1.10 and sealed_m3 0.30 -> 0.35 (Studio Lead, 2026-12-02); total unchanged.
# T-293v: recording_l3 1.10 -> 1.00 and sealed_m3 0.35 -> 0.45 (Studio Lead, 2026-12-03); total unchanged.
# L3 re-split (T-229 step 5): the total stays 6.00; the L2 groups are closed at their spend and the remainder is re-split.
# T-229 L4: scored_l3 0.70 -> 0.59 (closed at its spend, 0.5825) and recording_l3 1.00 -> 0.21 (it has spent 0.2046) fund a scored_l4 group of 0.90
# for L4E2, L4E3, L4E4 (Studio Lead, 2026-12-04); total unchanged.
APPROVED_GROUPS = {"tuning": 1.27, "scored": 0.85, "recording": 0.48, "scored_l3": 0.59, "scored_l4": 0.58, "recording_l3": 0.21, "tuning_v3": 0.44, "tuning_v32": 0.23, "tuning_v34": 0.13, "tuning_v35": 0.38, "sealed_m3": 0.45, "tuning_v4": 0.39}
# T-324 (Studio Lead, run 998e, 2026-12-04): scored_l4 0.67 -> 0.58 (spent 0.5721, L4 finished) and tuning_v4 0.30 -> 0.39 for v2 vs v5 at k=2; total unchanged.
# T-229 L4 reserve decision (Studio Lead, 2026-12-04, run ed1a): the finished tuning groups are closed at their spend rounded up to the cent
# (tuning_v3 0.45 -> 0.44, tuning_v32 0.25 -> 0.23, tuning_v34 0.15 -> 0.13, tuning_v35 0.40 -> 0.38) and the freed 0.07 goes to scored_l4
# (0.90 -> 0.97); sealed_m3 stays open at 0.45 (live sealed probes may still follow). Total stays 6.00.
# T-323 (Studio Lead, run b256, 2026-12-04): scored_l4 0.97 -> 0.82 and a tuning_v4 group of 0.15 (phase T9); total unchanged.
# T-323 re-work 1 (review C2): scored_l4 0.82 -> 0.67 and tuning_v4 0.15 -> 0.30; total unchanged.
# A closed group refuses every live hold (Ledger.reserve), whatever its cap. This is the set that must be closed in budget.json.
APPROVED_CLOSED = frozenset({"tuning", "scored", "recording", "scored_l3", "tuning_v3", "tuning_v32", "tuning_v34", "tuning_v35"})
# scored_l4 preflight (decision above): the reserve is PREFLIGHT_FACTOR x the measured L3 spend of the same phase, not the worst case.
SCORED_L4_PHASES = ("L4E2", "L4E3", "L4E4")
# T-340: approvals other than Q-19, each pinned in code like Q-19 (an edited budget file cannot loosen them) and each with its OWN
# config and ledger file, so Q-19's remaining dollars and checks are untouched. Q-23 answer B: about $0.50 for one sealed test
# of a claim-check change that catches added wording (eval/budget_q23.json, eval/ledger_q23.jsonl, group sealed_t340, phase T10).
APPROVALS = {
    "Q-19": {"answer": "A", "total": APPROVED_TOTAL, "groups": APPROVED_GROUPS, "closed": APPROVED_CLOSED,
              "ledger": "ledger.jsonl"},
    "Q-23": {"answer": "B", "total": 0.50, "groups": {"sealed_t340": 0.50},
              # T-342 (review T-340 L2): Q-23 approved ONE sealed run, which is done, so the group is closed. A T-341 run needs a fresh approval.
              "closed": frozenset({"sealed_t340"}), "ledger": "ledger_q23.jsonl"},
    # T-341 (Q-24 answer A, 2026-12-10): ONE blind full-draft test (group sealed_t341, phase T11) inside what is left of Q-23's $0.50.
    # Design: the SAME ledger file as Q-23 (ledger_q23.jsonl), so Q-23's settled spend and this run's spend are summed by the same
    # code. The total cap is Q-23's $0.50 and Ledger.reserve checks it over EVERY row of the file (all groups), so no hold can take the
    # two approvals together past $0.50 whatever the sub-caps say. The sub-caps are pinned from the settled figure: sealed_t340 spent
    # $0.135676 (240 rows, 120 settled holds, none open), so it is closed at $0.136 and sealed_t341 gets the rest, $0.364.
    # The two caps add up to the total (load_budget_config checks this). A Q-23 config cannot open T11 (phase not in its groups).
    # T-377 (2026-12-11): T-341's one run is done, so sealed_t341 is closed too (both groups closed: this approval buys no more calls).
    # S4 (T-341 review): the phase of each group is pinned below in APPROVAL_PHASES, so an edited budget file cannot move a phase.
    "Q-24": {"answer": "A", "total": 0.50, "groups": {"sealed_t340": 0.136, "sealed_t341": 0.364},
              "closed": frozenset({"sealed_t340", "sealed_t341"}), "ledger": "ledger_q23.jsonl"},
}
# T-377 (T-341 review S4): which phases each group of the non-Q-19 approvals may hold, pinned in code like the caps.
# T-378: Q-19 is pinned too, from the committed eval/budget.json (which also matches the T-xxx comments above), so its phases cannot be moved.
Q19_PHASES = {"tuning": ("T1", "T2", "T3"), "scored": ("E1", "E2", "E3", "E4"), "recording": ("R1", "R2"), "scored_l3": ("L3E2", "L3E3", "L3E4"),
              "scored_l4": SCORED_L4_PHASES, "recording_l3": ("L3R1", "L3R2"), "tuning_v3": ("T4",), "tuning_v32": ("T5",),
              "tuning_v34": ("T6",), "tuning_v35": ("T7",), "sealed_m3": ("T8",), "tuning_v4": ("T9",)}
APPROVAL_PHASES = {"Q-19": Q19_PHASES, "Q-23": {"sealed_t340": ("T10",)}, "Q-24": {"sealed_t340": ("T10",), "sealed_t341": ("T11",)}}


# T-222 S2: a reply from a model other than the approved one (or naming none) is charged at this blended USD per million tokens,
# the dearest price in app/aicost.py (gpt-5.4-pro, output), never at gpt-5-mini rates; the larger of that and the hold's worst case.
UNAPPROVED_USD_PER_MILLION = 180.0


class ModelMismatch(RuntimeError):
    """The provider reported a model other than the approved one: the run stops (DESIGN 8.5)."""


@dataclass(frozen=True)
class BudgetConfig:
    approved_by: str
    model: str
    price_in: float
    price_out: float
    total_cap: float
    group_caps: dict
    phase_group: dict
    scored_preflight_worst: float
    headroom: int
    scored_l3_preflight_worst: float = 0.0
    scored_l4_preflight_worst: float = 0.0
    closed_groups: frozenset = frozenset()
    scored_l4_expected: dict = field(default_factory=dict)      # measured L3 spend per L4 phase (USD), read only by preflight_scored
    scored_l4_factor: float = 1.5

    def group_of(self, phase: str) -> str:
        if phase not in self.phase_group:
            raise BudgetConfigError(f"phase {phase!r} is not in any budget group")
        return self.phase_group[phase]


def find_questions_file(start: Path = HERE) -> Path | None:
    for parent in [start, *start.parents]:
        candidate = parent / "state" / "QUESTIONS.md"
        if candidate.is_file():
            return candidate
    return None


def question_answered(qid: str, answer: str, questions_text: str) -> bool:
    """True when `## Q-19 (status: answered A ...` exists. Only the header line of that question is read."""
    for line in questions_text.splitlines():
        m = re.match(rf"^##\s+{re.escape(qid)}\s*\(status:\s*answered\s+([A-Z])\b", line)
        if m:
            return m.group(1) == answer
    return False


def load_budget_config(path: Path | str = DEFAULT_CONFIG, questions_file: Path | str | None = None) -> BudgetConfig:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    qid, answer = raw.get("approved_by"), raw.get("answer")
    if not qid or not answer:
        raise BudgetConfigError("budget.json must name the approving question (approved_by) and the answer")
    if qid not in APPROVALS:
        raise BudgetConfigError(f"{qid!r} has no approval pinned in ledger.APPROVALS: no spend is allowed")
    appr = APPROVALS[qid]
    if answer != appr["answer"]:
        raise BudgetConfigError(f"{qid} is approved only for answer {appr['answer']}, not {answer!r}")
    qf = Path(questions_file) if questions_file else find_questions_file()
    if qf is None or not qf.is_file():
        raise BudgetConfigError("state/QUESTIONS.md not found: cannot confirm the approving question exists")
    if not question_answered(qid, answer, qf.read_text(encoding="utf-8")):
        raise BudgetConfigError(f"{qid} is not recorded as answered {answer} in {qf.name}: no spend is allowed")
    model = raw["model"]
    if model != APPROVED_MODEL:
        raise BudgetConfigError(f"model must be {APPROVED_MODEL!r} ({qid} {answer}), not {model!r}")
    price = raw["prices_usd_per_million"][model]
    for k in ("input", "output"):
        p = float(price[k])
        if not math.isfinite(p) or p <= 0:
            raise BudgetConfigError(f"the {k} price must be finite and above 0")
    total = float(raw["total_cap_usd"])
    if not math.isfinite(total) or total <= 0:
        raise BudgetConfigError("total_cap_usd must be finite and above 0")
    if abs(total - appr["total"]) > 1e-9:
        raise BudgetConfigError(f"total_cap_usd must be {appr['total']} ({qid} {answer})")
    groups, phase_group, closed = {}, {}, set()
    for name, g in raw["groups"].items():
        if "closed" in g and not isinstance(g["closed"], bool):
            raise BudgetConfigError(f"group {name}: closed must be true or false")
        if g.get("closed"):
            closed.add(name)
        groups[name] = float(g["cap_usd"])
        if not math.isfinite(groups[name]) or groups[name] <= 0:
            raise BudgetConfigError(f"group {name} cap must be finite and above 0")
        for phase in g["phases"]:
            if phase in phase_group:
                raise BudgetConfigError(f"phase {phase} is in two groups")
            phase_group[phase] = name
    if set(groups) != set(appr["groups"]) or any(abs(groups[n] - c) > 1e-9 for n, c in appr["groups"].items()):
        raise BudgetConfigError(f"group caps must be {appr['groups']} ({qid} {answer})")
    if qid in APPROVAL_PHASES:
        pinned_phases = {g: tuple(sorted(ph for ph, gn in phase_group.items() if gn == g)) for g in groups}
        if pinned_phases != {g: tuple(sorted(v)) for g, v in APPROVAL_PHASES[qid].items()}:
            raise BudgetConfigError(f"group phases must be {APPROVAL_PHASES[qid]} ({qid} {answer})")
    if abs(sum(groups.values()) - total) > 1e-9:
        raise BudgetConfigError("group caps add up to more than the total cap")
    if closed != set(appr["closed"]):
        raise BudgetConfigError(f"closed groups must be {sorted(appr['closed'])}, not {sorted(closed)}")
    expected, factor = {}, 1.5
    if qid == "Q-19":              # the L4 preflight figures exist only in the Q-19 config
        expected = raw.get("scored_l4_preflight_expected_usd")
        if not isinstance(expected, dict) or set(expected) != set(SCORED_L4_PHASES):
            raise BudgetConfigError(f"scored_l4_preflight_expected_usd must give exactly {list(SCORED_L4_PHASES)}")
        expected = {k: float(v) for k, v in expected.items()}
        if any(not math.isfinite(v) or v <= 0 for v in expected.values()):
            raise BudgetConfigError("scored_l4_preflight_expected_usd values must be finite and above 0")
        factor = raw.get("scored_l4_preflight_factor")
        if isinstance(factor, bool) or not isinstance(factor, (int, float)) or not math.isfinite(float(factor)) or float(factor) < 1.0:
            raise BudgetConfigError("scored_l4_preflight_factor must be a finite number of at least 1")
    headroom = int(raw.get("reasoning_headroom", 0))
    if headroom != 0:
        raise BudgetConfigError("reasoning_headroom must be 0 in the harness (the worst case is the cap sent)")
    return BudgetConfig(qid, model, float(price["input"]), float(price["output"]), total, groups, phase_group,
                        float(raw["scored_preflight_worst_usd"] if qid == "Q-19" else raw.get("scored_preflight_worst_usd", 0.0)), headroom,
                        float(raw.get("scored_l3_preflight_worst_usd", 0.0)),
                        float(raw.get("scored_l4_preflight_worst_usd", 0.0)),
                        frozenset(closed), expected, float(factor))


class Ledger:
    """Append-only JSONL, fsynced per row. Spend is recomputed from tokens, never read from the stored usd.

    Row kinds: `hold` (a call is about to be made: worst-case dollars, `hold_id`) and settle rows (no `kind`, or `settle`;
    a settle row may carry the `hold_id` it closes). An unsettled hold counts at its worst case."""

    def __init__(self, path: Path | str, cfg: BudgetConfig, *, dry_run: bool = False):
        self.path, self.cfg, self.dry_run = Path(path), cfg, dry_run
        # T-342 (review T-340 L1): a live ledger belongs to ONE approval. Its file name must be that approval's, so a Q-23 config
        # cannot be pointed at the Q-19 ledger (or the reverse) or at a fresh path (a new budget). Dry ledgers write nothing and are
        # exempt. Tests that need a temporary live ledger put it in a temp DIRECTORY under the approval's own file name
        # (APPROVALS[qid]["ledger"]); the name is still enforced.
        want = APPROVALS.get(cfg.approved_by, {}).get("ledger")
        if not dry_run:
            if want is None:
                raise BudgetConfigError(f"no ledger file is pinned for approval {cfg.approved_by!r} in ledger.APPROVALS: refused")
            if self.path.name != want:
                raise BudgetConfigError(f"a {cfg.approved_by} ledger must be a file named {want!r}, not {self.path.name!r}: refused")
            # T-343 (review T-342 L1): the name alone let a copy in another directory start a fresh budget. A live ledger must be the
            # committed file itself (resolved, so symlinks and ".." cannot dodge it). Tests set _TEST_ALLOW_ANYWHERE to use temp dirs.
            if _TEST_ALLOW_ANYWHERE is not True and self.path.resolve() != (HERE / want).resolve():
                raise BudgetConfigError(f"a {cfg.approved_by} ledger must be the committed file {str(HERE / want)!r}, "
                                        f"not {str(self.path)!r}: refused")
        self._lock = threading.Lock()

    def usd(self, input_tokens: int, output_tokens: int, model: str) -> float:
        if model == DRY_MODEL and self.dry_run:
            return 0.0
        if model != self.cfg.model and not model.startswith(self.cfg.model + "-"):
            raise ModelMismatch(f"model {model!r} is not the approved {self.cfg.model!r}")
        return input_tokens * self.cfg.price_in / 1e6 + output_tokens * self.cfg.price_out / 1e6

    def rows(self) -> list[dict]:
        if not self.path.exists():
            return []
        with self._lock, open(self.path, "r", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_SH)             # never see a half-written line from a concurrent writer
            try:
                return [json.loads(line) for line in f.read().splitlines() if line.strip()]
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    @staticmethod
    def _spent_in(rows: list[dict], cfg: BudgetConfig, dry_run: bool, group: str | None, phase: str | None) -> float:
        settled = {r["hold_id"] for r in rows if r.get("kind") != "hold" and r.get("hold_id")}
        total = 0.0
        for e in rows:
            if (group is not None and cfg.phase_group.get(e["phase"]) != group) or (phase is not None and e["phase"] != phase):
                continue
            if e.get("kind") == "hold":
                if e["hold_id"] not in settled:
                    total += float(e["worst_usd"])
            elif not (dry_run and e["model"] == DRY_MODEL):
                total += e["input_tokens"] * cfg.price_in / 1e6 + e["output_tokens"] * cfg.price_out / 1e6
        return total

    def spent(self, group: str | None = None, phase: str | None = None) -> float:
        return self._spent_in(self.rows(), self.cfg, self.dry_run, group, phase)

    def append(self, entry: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self.path, "a", encoding="utf-8") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                try:
                    f.write(json.dumps(entry, sort_keys=True) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                finally:
                    fcntl.flock(f, fcntl.LOCK_UN)

    def reserve(self, phase: str, task: str, label: str, worst: float) -> str:
        """Check the caps and durably append a hold row, both under one file lock. Returns the hold id."""
        group = self.cfg.group_of(phase)
        if group in self.cfg.closed_groups:
            raise BudgetExceeded(f"{phase}/{task}: group {group} is closed (finished at its spend); call refused")
        hold_id = uuid.uuid4().hex
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self.path, "a+", encoding="utf-8") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                try:
                    f.seek(0)
                    rows = [json.loads(line) for line in f.read().splitlines() if line.strip()]
                    gs = self._spent_in(rows, self.cfg, self.dry_run, group, None)
                    ts = self._spent_in(rows, self.cfg, self.dry_run, None, None)
                    if gs + worst > self.cfg.group_caps[group] + 1e-9:
                        raise BudgetExceeded(f"{phase}/{task}: worst case ${worst:.4f} on ${gs:.4f} spent could pass "
                                             f"the {group} sub-cap ${self.cfg.group_caps[group]:.2f}; call refused")
                    if ts + worst > self.cfg.total_cap + 1e-9:
                        raise BudgetExceeded(f"{phase}/{task}: worst case ${worst:.4f} on ${ts:.4f} spent could pass "
                                             f"the total cap ${self.cfg.total_cap:.2f}; call refused")
                    f.seek(0, os.SEEK_END)
                    f.write(json.dumps({"kind": "hold", "hold_id": hold_id, "phase": phase, "task": task, "label": label,
                                        "model": self.cfg.model, "worst_usd": worst}, sort_keys=True) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                finally:
                    fcntl.flock(f, fcntl.LOCK_UN)
        return hold_id


class LedgerBudget:
    """One per (phase, task). `output_cap` is the task's max_output_tokens; the double-cap truncation retry is allowed,
    so a single hold may be priced for up to twice that as output."""

    def __init__(self, ledger: Ledger, phase: str, task: str, output_cap: int, *, label: str = ""):
        self.ledger, self.cfg, self.phase, self.task, self.label = ledger, ledger.cfg, phase, task, label
        self.group = self.cfg.group_of(phase)
        self.output_cap = int(output_cap)
        self._n = 0
        self._holds: dict[int, tuple[float, str | None, int]] = {}
        self._lock = threading.Lock()

    def worst_usd(self, estimate: int) -> float:
        """Upper bound for a call whose hold is `estimate` tokens (input estimate + output cap + headroom 0). The split is
        unknown here, so as much as the (doubled) output cap allows is priced as output and the rest as input: that
        never prices below the true worst case, because output costs more per token than input."""
        out = min(int(estimate), self.output_cap * 2)
        return (int(estimate) - out) * self.cfg.price_in / 1e6 + out * self.cfg.price_out / 1e6

    def hold(self, estimate: int) -> int:
        worst = self.worst_usd(estimate)
        hold_id = None if self.ledger.dry_run else self.ledger.reserve(self.phase, self.task, self.label, worst)
        with self._lock:
            self._n += 1
            self._holds[self._n] = (worst, hold_id, int(estimate))
            return self._n

    def settle(self, handle: int, input_tokens: int, output_tokens: int, model: str, failed: bool = False) -> None:
        with self._lock:
            worst, hold_id, estimate = self._holds.pop(handle, (0.0, None, 0))
        charged_worst = failed and input_tokens + output_tokens == 0 and not self.ledger.dry_run
        approved = model == self.cfg.model or model.startswith(self.cfg.model + "-")
        dry = model == DRY_MODEL and self.ledger.dry_run
        # A model that is not the approved one is never priced at the approved model's rates: charge the larger of the hold's worst
        # case and every token (the hold's whole token estimate when none were reported) at UNAPPROVED_USD_PER_MILLION, an upper bound
        # within the aicost table, recorded as output tokens so spent() prices it right. Only a failed call that reported no model
        # at all ("unknown") keeps the usual handling: worst case at the approved price, no mismatch (T-222 review M1).
        unpriced = not approved and not dry and not (failed and model == "unknown")
        if unpriced and not self.ledger.dry_run:
            tokens = input_tokens + output_tokens or estimate
            charge = max(worst, tokens * UNAPPROVED_USD_PER_MILLION / 1e6)
            input_tokens, output_tokens = 0, math.ceil(charge * 1e6 / self.cfg.price_out - 1e-9)
        elif charged_worst:
            # The request may have run and billed: charge the worst case, as 'output tokens at the output price'.
            model = self.cfg.model
            input_tokens, output_tokens = 0, math.ceil(worst * 1e6 / self.cfg.price_out - 1e-9)
        entry = {"kind": "settle", "phase": self.phase, "task": self.task, "label": self.label, "model": model,
                 "input_tokens": int(input_tokens), "output_tokens": int(output_tokens), "failed": bool(failed),
                 "charged_worst": charged_worst, "unpriced": bool(unpriced and not self.ledger.dry_run)}
        if hold_id:
            entry["hold_id"] = hold_id
        entry["usd"] = 0.0 if dry else round(
            input_tokens * self.cfg.price_in / 1e6 + output_tokens * self.cfg.price_out / 1e6, 6)
        self.ledger.append(entry)
        # A successful reply that reports no model ("unknown") also stops the run: only a failed call may lack a model name.
        if unpriced:
            raise ModelMismatch(f"provider reported model {model!r}; only {self.cfg.model!r} is approved: run stopped")


def preflight_scored(ledger: Ledger, phase: str, scored_phases: list[tuple[str, float]],
                     complete: frozenset[str] | set[str] = frozenset()) -> None:
    """DESIGN 8.5: the remaining scored reserve must cover the residual risk of the work still to do: this phase and the later
    scored phases (`scored_phases`: [(name, worst_usd)] in run order). Each counts its worst case less what it has already spent
    (never below 0). A later phase named in `complete` (the caller has checked its results file holds every planned item) counts
    0, since it will not run again (T-229: L3E4 ran first and its unspent worst case blocked L3E2). Fail-closed: a phase not named
    in `complete` keeps a residual risk. Before E1, with nothing spent, that is the whole scored worst case. Scoring is unaffected."""
    if ledger.dry_run:
        return
    names = [n for n, _ in scored_phases]
    if phase not in names:
        raise BudgetConfigError(f"{phase!r} is not a scored phase")
    cfg = ledger.cfg
    group = cfg.group_of(phase)          # "scored" (L2, closed) or "scored_l3": only this group's cap is counted
    if any(cfg.group_of(n) != group for n in names):
        raise BudgetConfigError("scored_phases must all belong to the group of the phase")
    worst = dict(scored_phases)
    if group == "scored_l4":
        # Studio Lead 2026-12-04: the L4 reserve is factor x the measured L3 spend of each phase (the per-call holds still use worst cases).
        if any(n not in cfg.scored_l4_expected for n in names):
            raise BudgetConfigError("scored_l4_preflight_expected_usd has no figure for every L4 phase")
        worst = {n: cfg.scored_l4_factor * cfg.scored_l4_expected[n] for n in names}
    needed = max(worst[phase] - ledger.spent(phase=phase), 0.0)
    for n in names[names.index(phase) + 1:]:
        if n not in complete:
            needed += max(worst[n] - ledger.spent(phase=n), 0.0)
    remaining = cfg.group_caps[group] - ledger.spent(group)
    if remaining + 1e-9 < needed:
        raise BudgetExceeded(f"{group} reserve ${remaining:.2f} is below the reserve still needed from {phase}: ${needed:.2f}")
