# T-397 security gate

**Verdict: PASS**

Branch `p/sme-council-tender-drafting/T-397`, head `e222161d`, compared with `origin/main`. Scope: only the diff (13 files, +220/-20). Code read by hand; no code changed.

## 1. Upload refusals and the new `filename` argument: PASS
- `ingest.parse_upload` calls `sniff(data, ...)` first, so the file type still comes from the bytes. The new check (`kind != "pdf" and filename.lower().endswith(".pdf")`) runs after `sniff` and can only add a refusal (`not_a_pdf`). It never changes `kind` or lets anything through. A spoofed name can't skip the type check: `.pdf` on non-PDF bytes is refused, and any other name changes nothing.
- The raw `file.filename` is only lowercased and suffix-matched. It never reaches a path, a subprocess argument, a log line or a response. The stored name still goes through `ingest.clean_filename` (routes/tender.py:247, unchanged). The refusal log records only `code` and `kind`.
- The check runs before the per-tenant parse lock and before the parser subprocess starts. So a mislabelled file is refused more cheaply than before, and the parser gets no new kind of untrusted input.
- `no_text`: whitespace-only text is now refused with its own code, and NUL bytes still give `unsupported_type`. Both cases are refused before parsing. The `no_text` result for non-PDF files after parsing just renames the old `image_only` refusal. The minimum-text threshold is the same.
- Both new messages are fixed strings and echo nothing the user sent.

## 2. errors.py validation messages: PASS
- `FIELD_LABELS` and the fallback `name.replace('_',' ').capitalize()` only build text for `string_too_long` errors. Those come from model fields with a `max_length`, so `name` is a schema attribute name. Field names were already returned before this change in the `field` key. No new reflection.
- `limit` comes from pydantic `ctx.max_length`, a schema constant. The submitted `input` value is still never returned, and nor are pydantic URLs or internal types.
- The response is JSON, and the frontend renders `problem` as React text. There is no `dangerouslySetInnerHTML` or `innerHTML` anywhere in `frontend/src`. The new dedup code only removes repeated problems.

## 3. 401 redirect to `/login?reason=session-ended`: PASS
- App.tsx navigates to a fixed literal path. The redirect target never comes from user input, so it can't become an open redirect.
- auth.tsx compares `reason` exactly with `=== "session-ended"` and then shows a fixed message. The query value is never rendered. A crafted link can at most show the harmless "Your session ended" notice.
- The `safeNext()` guard on `?next=` is unchanged.

## 4. PackPage on another tenant's pack (404): PASS
- Backend: packs are loaded through `scoped(TenderPack, tenant_id)` (for example `_lock_pack`, routes/tender.py:389-391). A pack that doesn't exist and another tenant's pack give the same 404 "That tender pack doesn't exist.", so the response gives nothing away.
- Frontend: when `pack.error && !p`, the page shows only the title, the server's fixed error text (as React text) and the "All packs" link. It hides the upload, checklist and coverage actions, so no further requests go out for the other tenant's pack ID. Test B-7 in tender.test.tsx covers this.
- `failedTaskText` no longer shows raw internal error codes (B-3), which removes a small information leak.

## Notes (no action needed)
- The ChecklistPage `confirming` guard is client-side only. A replayed confirm request is still safe because of the server's pack lock (`_lock_pack` FOR UPDATE).
- The session-ended redirect drops any `?next=`. That is a usability point, not a security one.
- Nothing here is exposed or urgent. No secrets appear in the diff.
