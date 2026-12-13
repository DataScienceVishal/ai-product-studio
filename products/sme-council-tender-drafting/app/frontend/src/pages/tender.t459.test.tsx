import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { stubFetch } from "../test-utils";
import { ChecklistPage, CoveragePage, PackPage } from "./tender";

// T-459: PackPage, ChecklistPage and CoveragePage are keyed by ?id=, so moving to another pack remounts the view:
// a fresh fetch for the new id, and nothing of the old pack's state is shown while it loads.
const A = "11111111-1111-4111-8111-111111111111";
const B = "33333333-3333-4333-8333-333333333333";
const at = (url: string) => window.history.replaceState({}, "", url);
const pack = (id: string, over = {}) => ({ id, title: `Tender ${id[0]}`, buyer: "Leeds Council", status: "review", deadline: null, created_at: "2026-11-01T00:00:00Z", ...over });
const req = (id: string, over = {}) => ({ id: "22222222-2222-4222-8222-222222222222", pack_id: id, seq: 1, ref: "Q1", kind: "question", text: "Describe your quality system",
  word_limit: 300, marks: 10, source_page: 2, source_quote: "q", quote_verified: true, origin: "model", status: "proposed", flags: [], edited: false, ...over });
const cov = (id: string) => ({ pack: pack(id, { status: "ready" }), rows: [{ requirement_id: "r", seq: 1, ref: "Q1", kind: "question", text: "Quality", answered: true, words: 1,
  word_limit: 300, within_limit: true, gaps: 0, checked: true, claims: { supported: 1 }, covered: true }], export: { allowed: false, reasons: [] },
  statement: { version: "v1", text: "My firm is responsible for every statement." }, signoff: null, notice: "n" });

const json = (body: unknown) => ({ ok: true, status: 200, text: async () => JSON.stringify(body), json: async () => body, headers: new Headers({ "content-type": "application/json" }) });
/** Pack A answers; pack B never answers (so only a fresh mount can explain A's data being gone). */
function serve() {
  const m = stubFetch();
  const table = (id: string): Record<string, unknown> => ({
    [`/api/packs/${id}`]: pack(id), [`/api/packs/${id}/documents`]: { documents: [] }, [`/api/packs/${id}/requirements`]: { requirements: [req(id)] },
    [`/api/packs/${id}/status`]: { pack: pack(id), tasks: [] }, [`/api/packs/${id}/coverage`]: cov(id),
  });
  m.mockImplementation(((path: string) => {
    if (path.startsWith(`/api/packs/${B}`)) return new Promise(() => {});
    const body = table(A)[path];
    if (body === undefined) return Promise.reject(new Error(`unexpected call ${path}`));
    return Promise.resolve(json(body));
  }) as never);
  return m;
}
const paths = (m: ReturnType<typeof stubFetch>) => m.mock.calls.map(([p]) => String(p));
afterEach(() => { vi.restoreAllMocks(); });

const pages = [
  { name: "PackPage", route: "pack", Page: PackPage, shows: /Tender 1/ },
  { name: "ChecklistPage", route: "checklist", Page: ChecklistPage, shows: /Describe your quality system/ },
  { name: "CoveragePage", route: "coverage", Page: CoveragePage, shows: /My firm is responsible for every statement/ },
];

describe("key={id} remount on pack pages (T-459)", () => {
  it.each(pages)("$name: a different ?id= fetches afresh and drops the previous pack's state", async ({ route, Page, shows }) => {
    at(`/${route}?id=${A}`);
    const m = serve();
    const { rerender } = render(<Page />);
    expect((await screen.findAllByText(shows)).length).toBeGreaterThan(0);
    expect(paths(m).some((p) => p.includes(A))).toBe(true);
    expect(paths(m).some((p) => p.includes(B))).toBe(false);

    at(`/${route}?id=${B}`);
    rerender(<Page />);
    await vi.waitFor(() => expect(paths(m).some((p) => p.startsWith(`/api/packs/${B}`))).toBe(true));
    expect(screen.queryAllByText(shows)).toHaveLength(0);   // pack A's data is gone while pack B loads
  });
});
