# T-328 security gate: fail-closed wall-clock guard around apply_rules (T-321 L3)

- **Branch:** `p/sme-council-tender-drafting/T-328`, head 6a3d0e95, diff vs origin/main: `app/tender/claimcheck.py` (+91),
  `tests/test_tender_claimcheck_t328.py`, ADR 0002 note, build note.
- **Env:** Python 3.12.3 venv, 4-core sandbox. Probes: `reviews/T-328-security-probe.py` (timings),
  `reviews/T-328-security-conc.py` (concurrency, fds, reaping). Run from `app/backend` with `PYTHONPATH=.`.
- **Verdict: PASS.**

## 1. The guard bounds the T-321 adversarial inputs, and the result blocks (PASS)

Wall time, model-claims shape from T-321 (one `factual`/`supported` claim, span = whole draft, quote = span, passage = first
1,700 chars), through `apply_rules_guarded` with the default 10 s limit:

| shape | plain `apply_rules` | guarded | result |
|---|---|---|---|
| M1 `"\| 12" + 29,000 spaces + "x [E-1]."` | **12.04 s** | **10.65 s** (first call, includes forkserver start), 10.01 s warm | 1 claim, `unchecked`, blocking=True |
| M1 with 12 full-span claims | (> 12 s) | 10.01 s | blocking=True |
| L1, M2 (`£`, `-`), M3 (3,332 codes, 6 packed passages), L2 | 0.03 to 0.05 s on this host | 0.03 to 0.05 s | blocking=True (`unsupported`) |
| benign `We hold ISO 9001 [E-1].` | - | 0.02 s | `supported`, same as plain |

I reproduced M1 above the limit (the builder could not); the others did not reproduce slowly on this Python with my
reconstruction, but the guard is shape-agnostic: any input is cut at limit + about 0.01 s (terminate, kill after 1 s, join).
Upper bound per draft = pickle send + 10 s + 6 s join worst case. 40 drafts per task x ~10 s = ~430 s, under the 600 s lease,
and the parent thread now waits in `poll()` (GIL released), so the process no longer stalls during a slow check.

`check_draft(..., provider=None)` rules-only path (no cite, no fact trigger): 30 KB space run 0.82 s first call / ms warm,
`L2` 0.04 s, all blocking where plain blocks; outputs identical to plain `apply_rules`. The model-claim shapes (M1, M2) carry
a cite or fact trigger, so on the app path they always take the model branch, which is also guarded (both call sites changed).

## 2. No way to get a non-blocking result after a failure (PASS)

- Only success path: `poll()` true, then `recv()` yields `("ok", list)` whose every item `isinstance(..., CheckedClaim)`, or
  `("ok", [])`. Everything else (timeout, EOF from a dead child, truncated/garbled pickle raising `UnpicklingError`/`EOFError`,
  wrong kind, wrong type, start failure, `BrokenPipeError` on send) falls through to `_fail_closed`, which always returns at
  least one `unchecked` claim (also if the sentence splitter raises). Tests: crash, garbage, sleep, tiny limit all pass (11 passed).
- Partial output: the child pickles the whole result before writing, and `Connection.recv` reads one length-prefixed message;
  a child killed mid-write gives EOF/unpickling error -> fail closed. It cannot deliver half a list.
- Unpickling in the parent: the pipe is an anonymous `socketpair` between the parent and a child forked from our own forkserver;
  the child runs only our code on str/int/dataclass/pydantic inputs. A malicious pickle needs code execution in the child
  first, which is the same uid and privilege as the parent, so no escalation. The forkserver socket is a unix socket in a 0700
  temp dir (Python 3.12), so only the same uid can reach it. Acceptable.
- `[]` is accepted only because plain `apply_rules` returns `[]` for content-free drafts (e.g. 30 KB of `-`, `| ` runs, `. `):
  identical to main, not introduced here (info I1 below).
- `_target` is passed only by tests (grep: no production caller).

## 3. Resources: processes, fds, zombies (PASS)

- 300 sequential calls: parent fds 6 -> 6; direct children stay 2 (forkserver + resource_tracker).
- 32 concurrent M1 calls (limit 3 s): wall 3.37 s, 32/32 blocking, fds 6 -> 6, no extra direct children; the rules children
  are children of the forkserver, and after the run the forkserver had **0 children** (no zombies).
- Killing the forkserver (SIGKILL): the next calls restart it and return the correct `supported` result (no permanent
  fail-closed lockout). `resource_tracker` warns once and relaunches.
- Production concurrency is bounded by `ai_worker_threads` (0 to 4) per process, so at most 4 rules children per uvicorn
  process. Child RSS about 65 MB (mostly copy-on-write); forkserver about 78 MB extra per process that runs checks.

## 4. Logs (PASS)

The only new log lines are the guard warning (`kind, tenant id, draft_chars, limit_s, elapsed_s`) and the reap error (no fields).
Probe with marker strings in the draft and passage: 8 log lines captured at DEBUG, no draft, passage or quote text. The tenant id
is a UUID, same as other app logs.

## Info / follow-ups (non-blocking)

- **I1 (pre-existing):** punctuation-only drafts (`-`, `| `, `. ` runs) give `[]` claims, so `blocking()` is False. No factual
  content, so not a claim-check bypass, but a content gate elsewhere should reject an empty/punctuation draft. Same on main.
- **I2:** if `apply_rules` ever raised, `multiprocessing` prints the child traceback (with the exception message) to stderr.
  No `raise` in the rules path carries text today; keep it that way, or catch in `_rules_child` and exit non-zero silently.
- **I3:** `parent.send` of the inputs is outside the timer. Payload is bounded (30 KB draft, 6 x 1,700-char passages, claims
  under CHECK_CAP) and the child reads at once, so not attacker-controllable; noted only.
- **I4:** M1 to M3, L1, L2 remain as 10 s CPU burns per draft (ADR 0002). The guard caps them; fixing the regexes still saves CPU.
- Build note says forkserver re-runs `__main__` in children; with preload `[claimcheck]` only, Python 3.12 does not import
  `__main__` into the forkserver. Harmless either way; the Dockerfile `uvicorn` console script is guarded.
- Secret scan (`git grep` for key/token patterns) over the changed files: none.

Verdict: PASS
