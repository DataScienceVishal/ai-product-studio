# Review: p/sme-council-tender-drafting/T-255 (head 0029ed5d)

Reviewer run, 2026-11-30. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-255` (8 files, +162/-6). Scope: security findings L6 and L7 from `reviews/T-248-security.md`.

## Verdict: PASS

L6 and L7 are closed as the finding describes. No critical issues. The suggestions below are hardening and can be follow-up tasks.

## Evidence

- `tests/test_tender_t255.py`: 6 passed.
- Full backend suite (Postgres 16, local): **2466 passed, 1 skipped, 2 xfailed** in 487 s.
- Frontend `vitest run`: **244 passed** (7 files). `tsc --noEmit`: clean.
- Probes I ran against `app.logs.safe_exception`:
  - `traceback.format_tb(tb)` prints only frames and source lines. It never prints the exception message, so the message tail is the only place a value can appear. `__cause__` and `__context__` are not printed at all. A chained `raise RuntimeError("wrap") from ValueError("<secret>")` logs only `RuntimeError: wrap`.
  - A dict-key validation error, `M.model_validate({"m": {"Jane Doe salary 90000": "x"}})`, logs `int_parsing@m.Jane Doe salary 90000`. The `loc` path can echo input keys (see S1).

## L6: does the redaction cover every path?

- Every `exc_info=True` and `log.exception` call goes through `JsonFormatter.format`, which calls `safe_exception`. That includes runner.py:74/121/152, main.py:159, health.py:30, ingest.py:106, billing.py and maintenance.py:125. `setup_logging` replaces the root handlers and routes uvicorn's loggers through the same handler.
- The stack text itself is safe, as shown above. Database errors keep only the type and SQLSTATE. ValidationError is logged without its inputs. Other messages are kept only when the type is exactly on the allow-list (`kind in`, so subclasses such as ConnectionRefusedError fall back to the length and quote check) or when the message is short and plain.
- Other leak routes I checked: the parse worker sends stderr to DEVNULL and returns only the type name. ai.py logs only `type(error).__name__` and status codes. No f-string log line interpolates an exception.

## L7: cache clearing and wording

- `clear_ai_cache` is tenant-scoped: it uses `row.tenant_id`, and the row comes from `get_scoped(me.tenant.id)`. The test shows that the other tenant's rows survive.
- A refused 409 delete raises before `clear_ai_cache` runs, so the cache stays. That is tested.
- I checked the wording against maintenance.py:
  - `ai_cache` is purged on `created_at < now - 90d`. `_cache_put` uses `on_conflict_do_nothing`, so a cache hit does not refresh the age, and "otherwise after 90 days" is accurate.
  - Evidence purge is `deleted_at < now - 90d` and is skipped while an exported pack cites the evidence. "Up to 90 days, longer while an exported pack cites it" is accurate.
  - Pack and tender-document deletes are hard deletes. "Removes it at once" is accurate for the live database. Backups (7-day PITR) are covered in DATA.md:49 but not in the notice; see S5.
- Evidence soft delete does not clear the cache. The finding scoped the fix to pack and tender-document deletes. Cache rows are always 90 days or less, which is no longer than the evidence text kept on soft delete, and the notice says so. Acceptable as written; see S4.

## Critical issues

None.

## Suggestions

- **S1 (Low), logs.py:86, `loc` can echo input keys.** For dict fields and `extra_forbidden` errors, `loc` holds the input's own key, which can be model-chosen or document text (probe above). No current output model has a dict field, and the llm.py:165 re-validate path only sees keys that were already validated. So this is latent, not live. **Fix:** reuse the `_safe_loc` rule from llm.py:171 (plain identifiers and ints only, otherwise `?`), ideally moved somewhere both modules can import, and add a test with a dict-key error.
- **S2 (Low), tender/service.py:46-50, two commits instead of one.** The row delete commits, then `clear_ai_cache` commits separately. If the second statement fails (connection drop or statement timeout), the pack is gone, the cache rows stay, and the client gets a 500 for a delete that succeeded. **Fix:** run `db.execute(delete(AICache)...)` before the single `db.commit()` in `delete_row`. An IntegrityError at commit then rolls both back, so the 409 test still holds.
- **S3 (Low), in-flight AI task race.** A task already waiting on the model when its pack or document is deleted still calls `_cache_put` (llm.py:253) afterwards. Its result is dropped, but the cache row derived from the deleted document survives for up to 90 days. That makes "cleared when you delete" slightly untrue for that window. **Fix (later):** key cache rows by `pack_id` so a delete can cascade, or check in `_cache_put` that the task still owns its row.
- **S4 (Info).** If a customer removes an evidence document because it named someone it shouldn't, cached drafts quoting it stay for up to 90 days. Consider clearing the tenant cache on evidence removal as well. It is cheap: the next run re-bills the tokens once.
- **S5 (Info), legal.tsx.** The notice does not mention the 7-day backup window that DATA.md:49 describes. Add a clause such as "backups hold deleted data for up to 7 days" before handover.
- **S6 (Info, pre-existing, out of scope), maintenance.py `main()`.** `main()` never calls `setup_logging`, so the `exc_info` line at maintenance.py:125, and any uncaught crash of the CLI, prints Python's default traceback, message included. The content is billing or database text, not documents. Call `setup_logging(settings.log_level)` at the top of `main()`.
- **Maintainability.** The tests check behaviour (the counts per tenant, the JSON log line). The one-line `_seed(db, mine); _seed(db, theirs)` statements are a style nit.
