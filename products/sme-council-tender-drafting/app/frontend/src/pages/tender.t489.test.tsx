// T-489: B-488-1 (editor word count equals the server's on every Python str.split() whitespace character), B-488-2 (Save on a pack signed off elsewhere).
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import cases from "../../../test-shared/word_count_cases.json";
import { reply, stubFetch } from "../test-utils";
import { countWords, DraftPage } from "./tender";

const PID = "11111111-1111-4111-8111-111111111111";
const RID = "22222222-2222-4222-8222-222222222222";
const pack = (status: string) => ({ id: PID, title: "T", buyer: "B", status, deadline: null, created_at: "x" });
const req = { id: RID, pack_id: PID, seq: 2, ref: "Q2", kind: "question", text: "Describe", word_limit: 150, marks: 10, source_page: 2, source_quote: "q", quote_verified: true, origin: "model", status: "proposed", flags: [], edited: false };
const draft = { id: "dr", requirement_id: RID, version: 1, text: "old answer", word_count: 2, word_limit: 150, retrieved_ids: [], cited_ids: [], outside_ids: [], gap_count: 0, flags: [], author: "ai", status: "ok", model: "m", created_at: "x" };
const cov = { pack: pack("review"), rows: [], export: { allowed: false, reasons: [] }, statement: { version: "1", text: "s" }, signoff: null, notice: "" };

afterEach(() => { vi.restoreAllMocks(); });

describe("countWords equals the server count (B-488-1)", () => {
  // Shared fixture: backend/tests/test_tender_word_count_parity.py asserts the same counts against gate.count_words and draft.count_words.
  it.each(cases as { name: string; text: string; count: number }[])("$name", ({ text, count }) => {
    expect(countWords(text)).toBe(count);
  });
  it("U+FEFF is not a separator, U+0085 and U+001C-U+001F are", () => {
    expect(countWords("a﻿b")).toBe(1);
    expect(countWords("a\u0085b")).toBe(2);
    for (let c = 0x1c; c <= 0x1f; c++) expect(countWords(`a${String.fromCharCode(c)}b`)).toBe(2);
  });
});

describe("Save on a pack signed off elsewhere (B-488-2)", () => {
  it("closes the editor, keeps the text, refreshes the pack so the buttons go", async () => {
    window.history.replaceState({}, "", `/draft?id=${RID}`);
    let signed = false;
    const m = stubFetch();
    m.mockImplementation((async (path: string, init?: RequestInit) => {
      if (path === `/api/packs/${PID}/status`) return reply(200, { pack: pack(signed ? "signed" : "review"), tasks: [] });
      if (path === `/api/requirements/${RID}/draft` && init?.method === "PUT") { signed = true; return reply(409, { error: "pack_locked", message: "This pack is already signed off." }); }
      const table: Record<string, unknown> = {
        [`/api/requirements/${RID}/draft`]: { requirement: req, draft, versions: [] },
        [`/api/requirements/${RID}/claims`]: { draft_version: 1, checked: true, claims: [] },
        [`/api/packs/${PID}/coverage`]: cov,
        [`/api/packs/${PID}`]: pack("review"),
        [`/api/packs/${PID}/documents`]: { documents: [] },
        [`/api/packs/${PID}/requirements`]: { requirements: [req] },
      };
      if (!(path in table)) throw new Error(`unexpected call ${path}`);
      return reply(200, table[path]);
    }) as never);
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
    fireEvent.change(screen.getByLabelText("Answer"), { target: { value: "my careful new text" } });
    fireEvent.click(screen.getByRole("button", { name: "Save as a new version" }));
    const box = (await screen.findByLabelText("Your unsaved text")) as HTMLTextAreaElement;
    expect(box.value).toBe("my careful new text");
    expect(box.readOnly).toBe(true);
    expect(screen.queryByRole("button", { name: "Save as a new version" })).toBeNull();
    expect(screen.getAllByText(/signed off elsewhere/).length).toBeGreaterThan(0);
    await waitFor(() => {
      expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
      expect(screen.queryByRole("button", { name: "Redraft" })).toBeNull();
      expect(screen.queryByRole("button", { name: "Check the claims" })).toBeNull();
    });
  });

  it("a one-click fix that hits pack_locked shows the fix text, not the editor text", async () => {
    window.history.replaceState({}, "", `/draft?id=${RID}`);
    const fixDraft = { ...draft, text: "We hold ISO 9001. We deliver on time.", word_count: 7 };
    const claimsBody = { draft_version: 1, checked: true, claims: [{ seq: 1, span: "We hold ISO 9001.", kind: "certification", cited_ids: [], verdict: "unsupported", evidence_quote: "", reason: "r" }] };
    const m = stubFetch();
    m.mockImplementation((async (path: string, init?: RequestInit) => {
      if (path === `/api/packs/${PID}/status`) return reply(200, { pack: pack("review"), tasks: [] });
      if (path === `/api/requirements/${RID}/draft` && init?.method === "PUT") return reply(409, { error: "pack_locked", message: "This pack is already signed off." });
      const table: Record<string, unknown> = {
        [`/api/requirements/${RID}/draft`]: { requirement: req, draft: fixDraft, versions: [] },
        [`/api/requirements/${RID}/claims`]: claimsBody,
        [`/api/packs/${PID}/coverage`]: cov, [`/api/packs/${PID}`]: pack("review"),
        [`/api/packs/${PID}/documents`]: { documents: [] }, [`/api/packs/${PID}/requirements`]: { requirements: [req] },
      };
      if (!(path in table)) throw new Error(`unexpected call ${path}`);
      return reply(200, table[path]);
    }) as never);
    render(<DraftPage />);
    const btn = await screen.findByRole("button", { name: /Remove this sentence/ });
    fireEvent.click(btn);
    const box = (await screen.findByLabelText("Your unsaved text")) as HTMLTextAreaElement;
    expect(box.value).toBe("We deliver on time.");
  });
});
