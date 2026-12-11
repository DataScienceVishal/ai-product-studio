import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { reply, stubFetch } from "../test-utils";
import { ChecklistPage, DraftPage } from "./tender";

const PID = "11111111-1111-4111-8111-111111111111";
const RID = "22222222-2222-4222-8222-222222222222";
const URDU = "ہماری حفاظتی پالیسی";
const pack = { id: PID, title: "Pack", buyer: "B", status: "review", deadline: null, created_at: "2026-11-01T00:00:00Z" };
const req = { id: RID, pack_id: PID, seq: 1, ref: "Q1", kind: "question", text: URDU, word_limit: 300, marks: 10, source_page: 2,
  source_quote: URDU, quote_verified: true, origin: "model", status: "confirmed", flags: [], edited: false };
const draft = { id: "dr", requirement_id: RID, version: 1, text: `${URDU} [E-4].`, word_count: 4, word_limit: 300, retrieved_ids: [4], cited_ids: [4],
  outside_ids: [], gap_count: 0, flags: [], author: "ai", status: "ok", model: "m", created_at: "x" };
const claim = { seq: 1, span: `${URDU} [E-4].`, kind: "fact", cited_ids: [4], verdict: "supported", evidence_quote: URDU, reason: "", decided_by: "model" };
const passage = { display_no: 4, label: "E-4", document: "e.txt", page_from: 1, page_to: 1, page_label: "page", heading: null, removed: false, text: URDU };

function serve(table: Record<string, unknown>) {
  stubFetch().mockImplementation(async (path: string, init: RequestInit = {}) => {
    const key = `${init.method ?? "GET"} ${path}`;
    if (!(key in table)) throw new Error(`unexpected call ${key}`);
    return reply(200, table[key]);
  });
}
afterEach(() => { vi.useRealTimers(); });

describe("dir=auto on free-text elements (L5)", () => {
  it("checklist: question text, source quote and the edit textarea", async () => {
    window.history.replaceState({}, "", `/checklist?id=${PID}`);
    serve({ [`GET /api/packs/${PID}/requirements`]: { requirements: [req] }, [`GET /api/packs/${PID}/status`]: { pack, tasks: [] }, [`GET /api/packs/${PID}`]: pack });
    const { container } = render(<ChecklistPage />);
    const item = await screen.findByTestId("req-1");
    expect(within(item).getAllByText(URDU)[0].getAttribute("dir")).toBe("auto");
    expect(container.querySelector("blockquote")?.getAttribute("dir")).toBe("auto");
    fireEvent.click(within(item).getByRole("button", { name: "Edit" }));
    expect(within(item).getByLabelText("Requirement text").getAttribute("dir")).toBe("auto");
  });

  it("draft page: question, answer view, edit textarea, passage and claim quote", async () => {
    window.history.replaceState({}, "", `/draft?id=${RID}`);
    serve({ [`GET /api/requirements/${RID}/draft`]: { requirement: req, draft, versions: [{ version: 1, author: "ai", word_count: 4 }] },
      [`GET /api/requirements/${RID}/claims`]: { draft_version: 1, checked: true, claims: [claim] },
      "GET /api/evidence/passages?ids=4": { passages: [passage] }, [`GET /api/packs/${PID}/status`]: { pack, tasks: [] } });
    const { container } = render(<DraftPage />);
    const p4 = await screen.findByTestId("passage-4");
    expect(within(p4).getByText(URDU).getAttribute("dir")).toBe("auto");
    expect(screen.getByTestId("answer-text").getAttribute("dir")).toBe("auto");
    expect(container.querySelector("q")?.getAttribute("dir")).toBe("auto");
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    expect(screen.getByLabelText("Answer").getAttribute("dir")).toBe("auto");
  });
});
