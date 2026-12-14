// T-481 (B-479-1): edit controls stay hidden until the pack status has loaded, then follow the pack status.
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { reply, stubFetch } from "../test-utils";
import { ChecklistPage, DraftPage } from "./tender";

const PID = "11111111-1111-4111-8111-111111111111";
const RID = "22222222-2222-4222-8222-222222222222";
const at = (url: string) => window.history.replaceState({}, "", url);
const pack = (status: string) => ({ id: PID, title: "Cleaning tender", buyer: "Leeds Council", status, deadline: null, created_at: "x" });
const req = { id: RID, pack_id: PID, seq: 2, ref: "Q2", kind: "question", text: "Describe your quality system", word_limit: 300, marks: 10, source_page: 2, source_quote: "q", quote_verified: true, origin: "model", status: "proposed", flags: [], edited: false };
const draft = { id: "dr", requirement_id: RID, version: 1, text: "We hold ISO 9001.", word_count: 4, word_limit: 300, retrieved_ids: [], cited_ids: [], outside_ids: [], gap_count: 0, flags: [], author: "ai", status: "ok", model: "m", created_at: "x" };
const cov = { pack: pack("review"), rows: [], export: { allowed: false, reasons: [] }, statement: { version: "1", text: "s" }, signoff: null, notice: "" };

/** The status request stays pending unless `status` is given. */
function serve(status?: string) {
  const m = stubFetch();
  const table: Record<string, unknown> = {
    [`/api/requirements/${RID}/draft`]: { requirement: req, draft, versions: [] },
    [`/api/requirements/${RID}/claims`]: { draft_version: 1, checked: true, claims: [] },
    [`/api/packs/${PID}/coverage`]: cov,
    [`/api/packs/${PID}`]: pack(status ?? "review"),
    [`/api/packs/${PID}/documents`]: { documents: [] },
    [`/api/packs/${PID}/requirements`]: { requirements: [req] },
  };
  m.mockImplementation((async (path: string) => {
    if (path === `/api/packs/${PID}/status`) return status ? reply(200, { pack: pack(status), tasks: [] }) : new Promise(() => {});
    if (!(path in table)) throw new Error(`unexpected call ${path}`);
    return reply(200, table[path]);
  }) as never);
}
afterEach(() => { vi.restoreAllMocks(); });

const draftControls = () => ["Edit", "Redraft", "Check the claims"].map((n) => screen.queryByRole("button", { name: n }));
const listControls = () => ["Confirm the checklist", "Edit"].map((n) => screen.queryByRole("button", { name: new RegExp(n) }));

describe("answer page edit controls vs pack status (T-481)", () => {
  it("shows none while the status request is pending", async () => {
    at(`/draft?id=${RID}`); serve();
    render(<DraftPage />);
    expect(await screen.findByText(/We hold ISO 9001/)).toBeTruthy();
    expect(draftControls().every((b) => b === null)).toBe(true);
  });
  it("shows them once the pack is open", async () => {
    at(`/draft?id=${RID}`); serve("review");
    render(<DraftPage />);
    expect(await screen.findByRole("button", { name: "Edit" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Redraft" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Check the claims" })).toBeTruthy();
  });
  it("shows none on a signed pack", async () => {
    at(`/draft?id=${RID}`); serve("signed");
    render(<DraftPage />);
    expect(await screen.findByText(/We hold ISO 9001/)).toBeTruthy();
    await new Promise((r) => setTimeout(r, 50));
    expect(draftControls().every((b) => b === null)).toBe(true);
  });
});

describe("checklist page edit controls vs pack status (T-481)", () => {
  it("shows none while the status request is pending", async () => {
    at(`/checklist?id=${PID}`); serve();
    render(<ChecklistPage />);
    expect(await screen.findByText(/Describe your quality system/)).toBeTruthy();
    expect(listControls().every((b) => b === null)).toBe(true);
  });
  it("shows them once the pack is open", async () => {
    at(`/checklist?id=${PID}`); serve("review");
    render(<ChecklistPage />);
    expect(await screen.findByRole("button", { name: /Confirm the checklist/ })).toBeTruthy();
    expect(screen.getAllByRole("button", { name: /Edit/ }).length).toBeGreaterThan(0);
  });
  it("shows none on a signed pack", async () => {
    at(`/checklist?id=${PID}`); serve("signed");
    render(<ChecklistPage />);
    expect(await screen.findByText(/Describe your quality system/)).toBeTruthy();
    await new Promise((r) => setTimeout(r, 50));
    expect(listControls().every((b) => b === null)).toBe(true);
  });
});
