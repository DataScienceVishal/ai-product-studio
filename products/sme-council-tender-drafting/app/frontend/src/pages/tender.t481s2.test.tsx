// T-481 slice 2: live word count and over-limit warning in the draft editor, hint in view mode, busy Retry.
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { reply, stubFetch } from "../test-utils";
import { countWords, DraftPage } from "./tender";

const PID = "11111111-1111-4111-8111-111111111111";
const RID = "22222222-2222-4222-8222-222222222222";
const at = (url: string) => window.history.replaceState({}, "", url);
const pack = (status: string) => ({ id: PID, title: "T", buyer: "B", status, deadline: null, created_at: "x" });
const req = { id: RID, pack_id: PID, seq: 2, ref: "Q2", kind: "question", text: "Describe", word_limit: 150, marks: 10, source_page: 2, source_quote: "q", quote_verified: true, origin: "model", status: "proposed", flags: [], edited: false };
const words = (n: number) => Array.from({ length: n }, () => "word").join(" ");
const mkDraft = (count: number) => ({ id: "dr", requirement_id: RID, version: 1, text: words(count), word_count: count, word_limit: 150, retrieved_ids: [], cited_ids: [], outside_ids: [], gap_count: 0, flags: [], author: "ai", status: "ok", model: "m", created_at: "x" });
const cov = { pack: pack("review"), rows: [], export: { allowed: false, reasons: [] }, statement: { version: "1", text: "s" }, signoff: null, notice: "" };

let m: ReturnType<typeof stubFetch>;
function serve(count: number, status: unknown = "review") {
  m = stubFetch();
  const table: Record<string, unknown> = {
    [`/api/requirements/${RID}/draft`]: { requirement: req, draft: mkDraft(count), versions: [] },
    [`/api/requirements/${RID}/claims`]: { draft_version: 1, checked: true, claims: [] },
    [`/api/packs/${PID}/coverage`]: cov,
    [`/api/packs/${PID}`]: pack("review"),
    [`/api/packs/${PID}/documents`]: { documents: [] },
    [`/api/packs/${PID}/requirements`]: { requirements: [req] },
  };
  m.mockImplementation((async (path: string) => {
    if (path === `/api/packs/${PID}/status`) return typeof status === "function" ? (status as () => unknown)() : reply(200, { pack: pack(String(status)), tasks: [] });
    if (!(path in table)) throw new Error(`unexpected call ${path}`);
    return reply(200, table[path]);
  }) as never);
}
afterEach(() => { vi.restoreAllMocks(); });

describe("countWords", () => {
  it("matches the server: markers dropped, punctuation-only tokens ignored", () => {
    expect(countWords("We hold ISO 9001 [E-1] and [E-2, E-3] - done.")).toBe(6);
    expect(countWords("  ")).toBe(0);
    expect(countWords("a [E-]")).toBe(2);
  });
});

describe("draft editor word count (T-481 s2)", () => {
  async function edit(count: number) {
    at(`/draft?id=${RID}`); serve(count);
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
    return screen.getByLabelText("Answer") as HTMLTextAreaElement;
  }
  it("updates live as the text changes", async () => {
    const ta = await edit(10);
    expect(screen.getByTestId("edit-count").textContent).toMatch(/^10 words of 150/);
    fireEvent.change(ta, { target: { value: "one two three" } });
    expect(screen.getByTestId("edit-count").textContent).toMatch(/^3 words of 150/);
    expect(ta.getAttribute("aria-describedby")).toBe("draft-text-count");
  });
  it("warns at 151 words and not at 150", async () => {
    const ta = await edit(10);
    fireEvent.change(ta, { target: { value: words(150) } });
    expect(screen.queryByTestId("over-limit-warning")).toBeNull();
    fireEvent.change(ta, { target: { value: words(151) } });
    const w = screen.getByTestId("over-limit-warning");
    expect(w.textContent).toMatch(/Over the 150-word limit by 1/);
    expect(w.textContent).toMatch(/You can save, but the pack cannot be exported/);
    expect(screen.getByTestId("edit-count").textContent).toContain("151 words");
    expect(screen.getByTestId("edit-count").getAttribute("role")).toBeNull();
    expect(screen.getByRole("status").textContent).toMatch(/Over the 150-word limit by 1/);
  });
});

describe("over-limit hint in view mode (T-481 s2)", () => {
  it("shows when over the limit", async () => {
    at(`/draft?id=${RID}`); serve(151);
    render(<DraftPage />);
    expect((await screen.findByTestId("over-limit-hint")).textContent).toBe("Trim this answer to 150 words or fewer before export.");
  });
  it("is absent at the limit", async () => {
    at(`/draft?id=${RID}`); serve(150);
    render(<DraftPage />);
    await screen.findByText(/150 words of 150/);
    expect(screen.queryByTestId("over-limit-hint")).toBeNull();
  });
});

describe("status Retry is busy while in flight (T-481 s2)", () => {
  it("disables the button and sends one request", async () => {
    at(`/draft?id=${RID}`);
    let n = 0; let release!: () => void;
    serve(10, () => {
      n += 1;
      if (n === 1) return reply(500, { error: "boom" });
      return new Promise((res) => { release = () => res(reply(200, { pack: pack("review"), tasks: [] })); });
    });
    render(<DraftPage />);
    await screen.findByText(/Could not load the pack status/);
    const btn = screen.getByRole("button", { name: "Retry" }) as HTMLButtonElement;
    fireEvent.click(btn); fireEvent.click(btn);
    await waitFor(() => expect((screen.getByRole("button", { name: /Working/ }) as HTMLButtonElement).disabled).toBe(true));
    expect(n).toBe(2);
    release();
    expect(await screen.findByRole("button", { name: "Edit" })).toBeTruthy();
  });
});
