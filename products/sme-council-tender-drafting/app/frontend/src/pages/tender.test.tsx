import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { makeMe, reply, stubFetch } from "../test-utils";
import { ApiError } from "../api";
import { draftModelLabel, SampleBanner, SAMPLE_BANNER, ChecklistPage, CoveragePage, DraftPage, EvidencePage, uploadWait, PackPage, PacksPage, POLL_MAX_TICKS, usePoll, AnswerText, failedTaskText, aiErrorText, aiHeld, undraftedCount, checkDescribedBy, OWNER_ONLY_SIGNOFF, OWNER_ONLY_REOPEN, ATTEST_WARNING, PREVIOUSLY_ATTESTED, ATTEST_DRAFT_CHANGED, attestNoteProblem, cleanAttestNote, ATTEST_NOTE_HELP } from "./tender";
import { renderHook } from "@testing-library/react";

const PID = "11111111-1111-4111-8111-111111111111";
const RID = "22222222-2222-4222-8222-222222222222";
const at = (url: string) => window.history.replaceState({}, "", url);
const pack = (over = {}) => ({ id: PID, title: "Cleaning tender", buyer: "Leeds Council", status: "uploaded", deadline: null, created_at: "2026-11-01T00:00:00Z", ...over });
const req = (over = {}) => ({ id: RID, pack_id: PID, seq: 1, ref: "Q1", kind: "question", text: "Describe your quality system", word_limit: 300, marks: 10,
  source_page: 2, source_quote: "Describe your quality system", quote_verified: true, origin: "model", status: "proposed", flags: [], edited: false, ...over });

type Handler = (init: RequestInit) => Response | Promise<Response>;
/** Route-table fetch: "GET /api/x" -> handler or body. Unknown calls fail the test. */
function serve(table: Record<string, Handler | Record<string, unknown>>) {
  const mock = stubFetch();
  mock.mockImplementation(async (path: string, init: RequestInit = {}) => {
    const key = `${init.method ?? "GET"} ${path}`;
    if (!(key in table)) throw new Error(`unexpected call ${key}`);
    const h = table[key];
    return typeof h === "function" ? (h as Handler)(init) : reply(200, h);
  });
  return mock;
}
const calls = (mock: ReturnType<typeof stubFetch>, key: string) =>
  mock.mock.calls.filter(([p, i]) => `${(i as RequestInit | undefined)?.method ?? "GET"} ${p}` === key).length;
afterEach(() => { vi.useRealTimers(); });

describe("packs list and upload", () => {
  it("lists packs with links to /pack?id=", async () => {
    serve({ "GET /api/packs": { packs: [pack()] } });
    render(<PacksPage />);
    const link = await screen.findByRole("link", { name: "Cleaning tender" });
    expect(link.getAttribute("href")).toBe(`/pack?id=${PID}`);
    expect(screen.getByText("Uploaded")).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/£|price|plan/i);
  });

  it("creates a pack, uploads the file as multipart and opens the pack", async () => {
    const m = serve({
      "GET /api/packs": { packs: [] },
      "POST /api/packs": (init) => { expect(JSON.parse(init.body as string)).toEqual({ title: "T", buyer: "B" }); return reply(201, pack()); },
      [`POST /api/packs/${PID}/documents`]: (init) => {
        expect(init.body).toBeInstanceOf(FormData);
        expect((init.headers as Record<string, string>)["Content-Type"]).toBeUndefined(); // the browser sets the boundary
        return reply(201, {});
      },
    });
    render(<PacksPage />);
    fireEvent.change(await screen.findByLabelText("Pack title"), { target: { value: "T" } });
    fireEvent.change(screen.getByLabelText("Buyer (council)"), { target: { value: "B" } });
    fireEvent.change(screen.getByLabelText(/Tender document/), { target: { files: [new File(["x"], "t.pdf")] } });
    fireEvent.click(screen.getByRole("button", { name: "Create pack" }));
    await waitFor(() => expect(window.location.pathname + window.location.search).toBe(`/pack?id=${PID}`));
    expect(calls(m, `POST /api/packs/${PID}/documents`)).toBe(1);
  });

  it("shows the server's hourly upload message when the tender file is refused with 429", async () => {
    const msg = "You've reached the limit of 10 tender uploads an hour. Try again in about 7 minutes.";
    serve({ "GET /api/packs": { packs: [] }, "POST /api/packs": () => reply(201, pack()),
      [`POST /api/packs/${PID}/documents`]: () => reply(429, { error: "upload_rate_limited", message: msg }) });
    render(<PacksPage />);
    fireEvent.change(await screen.findByLabelText("Pack title"), { target: { value: "T" } });
    fireEvent.change(screen.getByLabelText("Buyer (council)"), { target: { value: "B" } });
    fireEvent.change(screen.getByLabelText(/Tender document/), { target: { files: [new File(["x"], "t.pdf")] } });
    fireEvent.click(screen.getByRole("button", { name: "Create pack" }));
    expect((await screen.findByRole("alert")).textContent).toContain(msg);
  });

  it("shows the server's error when creation fails", async () => {
    serve({ "GET /api/packs": { packs: [] }, "POST /api/packs": () => reply(422, { error: "invalid_input", message: "Title is required." }) });
    render(<PacksPage />);
    fireEvent.change(await screen.findByLabelText("Pack title"), { target: { value: "T" } });
    fireEvent.click(screen.getByRole("button", { name: "Create pack" }));
    expect((await screen.findByRole("alert")).textContent).toContain("Title is required.");
  });
});

describe("pack page and status polling", () => {
  const status = (st: string, task?: string) => ({ pack: pack({ status: st }), tasks: task ? [{ id: "t", kind: "extract", status: task, error_code: null, attempts: 1 }] : [] });
  const base = { [`GET /api/packs/${PID}`]: pack(), [`GET /api/packs/${PID}/documents`]: { documents: [{ id: "d", kind: "tender", filename: "tender.pdf", category: null, page_count: 3, created_at: "x" }] },
    [`GET /api/packs/${PID}/requirements`]: { requirements: [] } };

  it("polls while a task runs and stops on a terminal state, at a steady pace", async () => {
    at(`/pack?id=${PID}`);
    vi.useFakeTimers();
    let n = 0;
    const m = serve({ ...base, [`GET /api/packs/${PID}/status`]: () => reply(200, ++n < 3 ? status("extracting", "running") : status("review", "succeeded")) });
    render(<PackPage />);
    await act(async () => { await vi.advanceTimersByTimeAsync(100); });
    expect(screen.getByText(/Finding requirements…/)).toBeTruthy();
    await act(async () => { await vi.advanceTimersByTimeAsync(3000); });
    expect(calls(m, `GET /api/packs/${PID}/status`)).toBe(2);   // one request per pause, never a tight loop
    await act(async () => { await vi.advanceTimersByTimeAsync(3000); });
    expect(calls(m, `GET /api/packs/${PID}/status`)).toBe(3);
    expect(screen.queryByText(/Finding requirements…/)).toBeNull();
    await act(async () => { await vi.advanceTimersByTimeAsync(60_000); });
    expect(calls(m, `GET /api/packs/${PID}/status`)).toBe(3);   // terminal: no more polling
  });

  it("starts the extraction and shows progress", async () => {
    at(`/pack?id=${PID}`);
    let queued = false;
    serve({ ...base,
      [`GET /api/packs/${PID}/status`]: () => reply(200, queued ? status("extracting", "queued") : status("uploaded")),
      [`POST /api/packs/${PID}/extract`]: () => { queued = true; return reply(202, { id: "t", kind: "extract", status: "queued", error_code: null, attempts: 0 }); } });
    render(<PackPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Find the requirements" }));
    expect(await screen.findByText(/Finding requirements…/)).toBeTruthy();
  });

  it("shows a failed task and keeps the button available", async () => {
    at(`/pack?id=${PID}`);
    serve({ ...base, [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "review" }), tasks: [{ id: "t", kind: "extract", status: "failed", error_code: "ai_failed", attempts: 2 }] } });
    render(<PackPage />);
    expect((await screen.findByRole("alert")).textContent).not.toContain("ai_failed"); // B-3: no raw codes
    expect(screen.getByRole("button", { name: "Find the requirements" })).toBeTruthy();
  });

  it("asks for an id when the query is missing or not an id", async () => {
    at("/pack?id=../../x");
    const m = stubFetch();
    render(<PackPage />);
    expect(screen.getByText(/nothing selected/i)).toBeTruthy();
    expect(m).not.toHaveBeenCalled();
  });
});

describe("usePoll", () => {
  it("backs off after failures and gives up after the cap", async () => {
    vi.useFakeTimers();
    const step = vi.fn().mockRejectedValue(new Error("down"));
    renderHook(() => usePoll(step, true));
    await act(async () => { await vi.advanceTimersByTimeAsync(3000); });
    expect(step).toHaveBeenCalledTimes(1);
    await act(async () => { await vi.advanceTimersByTimeAsync(6000); });
    expect(step).toHaveBeenCalledTimes(2);   // 3 s, then 6 s: doubling
    await act(async () => { await vi.advanceTimersByTimeAsync(24 * 3600_000); });
    expect(step.mock.calls.length).toBe(POLL_MAX_TICKS);
  });
  it("stops on a 4xx but keeps backing off on a network error", async () => {
    vi.useFakeTimers();
    const gone = vi.fn().mockRejectedValue(new ApiError(404, "not_found", "gone"));
    renderHook(() => usePoll(gone, true));
    await act(async () => { await vi.advanceTimersByTimeAsync(60_000); });
    expect(gone).toHaveBeenCalledTimes(1);
  });
  it("does nothing while inactive and stops on unmount", async () => {
    vi.useFakeTimers();
    const step = vi.fn().mockResolvedValue(true);
    const { unmount, rerender } = renderHook(({ on }) => usePoll(step, on), { initialProps: { on: false } });
    await act(async () => { await vi.advanceTimersByTimeAsync(30_000); });
    expect(step).not.toHaveBeenCalled();
    rerender({ on: true });
    await act(async () => { await vi.advanceTimersByTimeAsync(3000); });
    expect(step).toHaveBeenCalledTimes(1);
    unmount();
    await act(async () => { await vi.advanceTimersByTimeAsync(30_000); });
    expect(step).toHaveBeenCalledTimes(1);
  });
});

describe("checklist", () => {
  const list = (rows: unknown[]) => ({ [`GET /api/packs/${PID}/requirements`]: { requirements: rows }, [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "review" }), tasks: [] },
    [`GET /api/packs/${PID}`]: pack() });

  it("shows amber flags and an unverified quote, and confirms one item", async () => {
    at(`/checklist?id=${PID}`);
    const m = serve({ ...list([req({ flags: ["limit_conflict"], quote_verified: false })]),
      [`PATCH /api/requirements/${RID}`]: (init) => { expect(JSON.parse(init.body as string)).toEqual({ status: "confirmed" }); return reply(200, req({ status: "confirmed" })); } });
    render(<ChecklistPage />);
    expect(await screen.findByText("Limits disagree")).toBeTruthy();
    expect(screen.getByText("Limits disagree").className).toContain("amber");
    expect(screen.getByText("Quote not verified")).toBeTruthy();
    expect(screen.getByText(/1 item has an amber flag/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Confirm" }));
    await waitFor(() => expect(calls(m, `PATCH /api/requirements/${RID}`)).toBe(1));
  });

  it("quotes a PDF requirement source as a page and a Word or text one as a section (T-274)", async () => {
    at(`/checklist?id=${PID}`);
    serve({ ...list([req({ source_page_label: "page" }), req({ id: "33333333-3333-4333-8333-333333333333", seq: 2, source_page: 5, source_page_label: "section" })]) });
    render(<ChecklistPage />);
    expect(await screen.findByText(/\(page 2\)/)).toBeTruthy();
    expect(screen.getByText(/\(section 5\)/)).toBeTruthy();
  });

  it("quotes a requirement source as a section when source_page_label is missing (T-275)", async () => {
    at(`/checklist?id=${PID}`);
    serve({ ...list([req({ source_page_label: undefined })]) });
    render(<ChecklistPage />);
    expect(await screen.findByText(/\(section 2\)/)).toBeTruthy();
  });

  it("shows a pack-level note when the last extraction hit the cap, and not otherwise (T-261)", async () => {
    at(`/checklist?id=${PID}`);
    const task = (code: string | null) => ({ id: "t1", kind: "extract", status: "done", error_code: code, attempts: 1 });
    const table = (code: string | null) => ({ ...list([req(), req({ id: "33333333-3333-4333-8333-333333333333", seq: 2, status: "removed" })]),
      [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "review" }), tasks: [task(code)] } });
    serve(table("cap_reached"));
    const first = render(<ChecklistPage />);
    expect(await screen.findByText(/The checklist is full \(1 item\), so some items found in the tender were not added/)).toBeTruthy();
    first.unmount();
    serve(table(null));
    render(<ChecklistPage />);
    await screen.findAllByText(/Describe your quality system/);
    await act(async () => { await new Promise((r) => setTimeout(r, 50)); });
    expect(screen.queryByText(/The checklist is full/)).toBeNull();
  });

  it("shows a distinct message when the total-rows backstop dropped items (T-281)", async () => {
    at(`/checklist?id=${PID}`);
    serve({ ...list([req()]),
      [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "review" }),
        tasks: [{ id: "t1", kind: "extract", status: "done", error_code: "backstop_reached", attempts: 1 }] } });
    render(<ChecklistPage />);
    expect(await screen.findByText(/reached its limit of stored items, including removed ones.*Start a new pack for this tender/)).toBeTruthy();
    expect(screen.queryByText(/The checklist is full/)).toBeNull();
  });

  it("tells the user when an extraction finished after they confirmed the checklist (T-439 R1)", async () => {
    at(`/checklist?id=${PID}`);
    serve({ ...list([req()]),
      [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "drafting" }),
        tasks: [{ id: "t1", kind: "extract", status: "done", error_code: "pack_moved_on", attempts: 2 }] } });
    render(<ChecklistPage />);
    expect(await screen.findByText(/finished after you confirmed the checklist, so its suggestions were not added/)).toBeTruthy();
    expect(screen.queryByText(/The checklist is full/)).toBeNull();
  });

  it("hides the pack_moved_on notice once drafting has produced answers (T-446)", async () => {
    at(`/checklist?id=${PID}`);
    serve({ ...list([req({ status: "confirmed", drafted: true })]),
      [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "drafting" }),
        tasks: [{ id: "t1", kind: "extract", status: "done", error_code: "pack_moved_on", attempts: 2 }] } });
    render(<ChecklistPage />);
    await screen.findAllByText(/Describe your quality system/);
    await act(async () => { await new Promise((r) => setTimeout(r, 50)); });
    expect(screen.queryByText(/finished after you confirmed the checklist/)).toBeNull();
  });

  it("shows plain English for a pack_moved_on row flag, not the code (T-446, T-453)", async () => {
    at(`/checklist?id=${PID}`);
    serve(list([req({ flags: ["pack_moved_on"] })]));
    render(<ChecklistPage />);
    expect(await screen.findByText(/suggestions were not added/)).toBeTruthy();
    expect(screen.queryByText("pack moved on")).toBeNull();
  });

  it("falls back to plain words for an unknown row flag", async () => {
    at(`/checklist?id=${PID}`);
    serve(list([req({ flags: ["some_new_flag"] })]));
    render(<ChecklistPage />);
    expect(await screen.findByText("some new flag")).toBeTruthy();
  });

  it("shows plain text for the backstop_reached row flag, not the 'full' text (T-282)", async () => {
    at(`/checklist?id=${PID}`);
    serve(list([req({ flags: ["backstop_reached"] })]));
    render(<ChecklistPage />);
    expect(await screen.findByText(/overall item limit, so some items were not added/)).toBeTruthy();
    expect(screen.queryByText(/backstop reached/)).toBeNull();
    expect(screen.queryByText(/The checklist is full/)).toBeNull();
  });

  it("edits the text and word limit", async () => {
    at(`/checklist?id=${PID}`);
    serve({ ...list([req()]), [`PATCH /api/requirements/${RID}`]: (init) => {
      expect(JSON.parse(init.body as string)).toEqual({ text: "New text", kind: "question", word_limit: 250 });
      return reply(200, req({ text: "New text" })); } });
    render(<ChecklistPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
    const row = screen.getByTestId("req-1");
    fireEvent.change(within(row).getByLabelText("Requirement text"), { target: { value: "New text" } });
    fireEvent.change(within(row).getByLabelText("Word limit"), { target: { value: "250" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Save" })).toBeNull());
  });

  it("adds a requirement and confirms the checklist", async () => {
    at(`/checklist?id=${PID}`);
    const m = serve({ ...list([req()]),
      [`POST /api/packs/${PID}/requirements`]: (init) => { expect(JSON.parse(init.body as string)).toMatchObject({ text: "Provide insurance", kind: "mandatory", word_limit: null }); return reply(201, req()); },
      [`POST /api/packs/${PID}/confirm`]: { confirmed: 1, pack: pack({ status: "drafting" }) } });
    render(<ChecklistPage />);
    fireEvent.change(await screen.findByLabelText("Requirement text", { selector: "#new-text" }), { target: { value: "Provide insurance" } });
    fireEvent.change(screen.getByLabelText("Type", { selector: "#new-kind" }), { target: { value: "mandatory" } });
    fireEvent.click(screen.getByRole("button", { name: "Add requirement" }));
    await waitFor(() => expect(calls(m, `POST /api/packs/${PID}/requirements`)).toBe(1));
    fireEvent.click(screen.getByRole("button", { name: "Confirm the checklist" }));
    expect((await screen.findByRole("status")).textContent).toContain("Checklist confirmed");
  });

  it("shows a refused confirmation", async () => {
    at(`/checklist?id=${PID}`);
    serve({ ...list([req()]), [`POST /api/packs/${PID}/confirm`]: () => reply(409, { error: "not_ready", message: "Run the extraction first." }) });
    render(<ChecklistPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Confirm the checklist" }));
    expect((await screen.findByRole("alert")).textContent).toContain("Run the extraction first.");
  });
});

describe("sample pack banner", () => {
  it("shows only for the sample pack", () => {
    const { unmount } = render(<SampleBanner pack={pack({ sample: true })} />);
    expect(screen.getByText(SAMPLE_BANNER)).toBeTruthy();
    expect(SAMPLE_BANNER).toMatch(/not by live AI/);
    unmount();
    render(<SampleBanner pack={pack({ sample: false })} />);
    expect(screen.queryByText(SAMPLE_BANNER)).toBeNull();
  });
  it("is on the pack page", async () => {
    serve({ [`GET /api/packs/${PID}`]: pack({ sample: true }), [`GET /api/packs/${PID}/status`]: { pack: pack({ sample: true }), tasks: [] },
      [`GET /api/packs/${PID}/documents`]: { documents: [] }, [`GET /api/packs/${PID}/requirements`]: { requirements: [] } });
    at(`/pack?id=${PID}`);
    render(<PackPage />);
    expect(await screen.findByText(SAMPLE_BANNER)).toBeTruthy();
  });
});

describe("evidence library", () => {
  const doc = { id: "d1", kind: "evidence", filename: "quality.txt", category: "policy", page_count: 2, created_at: "x" };
  it("uploads with a category as multipart", async () => {
    let docs = [] as unknown[];
    const m = serve({ "GET /api/evidence/documents": () => reply(200, { documents: docs }),
      "POST /api/evidence/documents": (init) => { const f = init.body as FormData; expect(f.get("category")).toBe("accreditation"); expect((f.get("file") as File).name).toBe("a.txt"); docs = [doc]; return reply(201, { passages: 3 }); } });
    render(<EvidencePage />);
    fireEvent.change(await screen.findByLabelText("Category"), { target: { value: "accreditation" } });
    fireEvent.change(screen.getByLabelText(/^Files/), { target: { files: [new File(["x"], "a.txt")] } });
    fireEvent.click(screen.getByRole("button", { name: "Upload" }));
    expect((await screen.findByText(/3 passages are now available/))).toBeTruthy();
    expect(await screen.findByText("quality.txt")).toBeTruthy();
    expect(calls(m, "GET /api/evidence/documents")).toBe(2);
  });
  it("shows the server's hourly upload message for a 429 refusal, not the per-minute AI text", async () => {
    const msg = "You've reached the limit of 60 evidence uploads an hour. Try again in about 12 minutes.";
    serve({ "GET /api/evidence/documents": { documents: [] },
      "POST /api/evidence/documents": () => reply(429, { error: "upload_rate_limited", message: msg }) });
    render(<EvidencePage />);
    fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: [new File(["x"], "a.txt")] } });
    fireEvent.click(screen.getByRole("button", { name: "Upload" }));
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain(msg);
    expect(alert.textContent).not.toMatch(/Too many (AI )?(requests|attempts)/);
  });
  describe("many files at once (T-442)", () => {
    const names = (n: number) => Array.from({ length: n }, (_, i) => new File([`x${i}`], `doc${i}.md`));
    it("accepts several files and .md in the picker", async () => {
      serve({ "GET /api/evidence/documents": { documents: [] } });
      render(<EvidencePage />);
      const input = (await screen.findByLabelText(/^Files/)) as HTMLInputElement;
      expect(input.multiple).toBe(true);
      expect(input.accept).toBe(".pdf,.docx,.txt,.md");
    });
    it("uploads each chosen file in turn with the category and shows a result per file", async () => {
      const seen: string[] = [];
      let inflight = 0, maxInflight = 0;
      const m = serve({ "GET /api/evidence/documents": { documents: [] },
        "POST /api/evidence/documents": async (init) => {
          const f = init.body as FormData; seen.push(`${(f.get("file") as File).name}:${f.get("category")}`);
          inflight++; maxInflight = Math.max(maxInflight, inflight); await new Promise((r) => setTimeout(r, 5)); inflight--;
          const name = (f.get("file") as File).name;
          return name === "doc1.md" ? reply(409, { error: "duplicate_document", message: "You've already uploaded that file." }) : reply(201, { passages: 2 });
        } });
      render(<EvidencePage />);
      fireEvent.change(await screen.findByLabelText("Category"), { target: { value: "case_study" } });
      fireEvent.change(screen.getByLabelText(/^Files/), { target: { files: names(3) } });
      fireEvent.click(screen.getByRole("button", { name: "Upload" }));
      expect(await screen.findByText(/Added 2 of 3 files: 4 passages/)).toBeTruthy();
      expect(seen).toEqual(["doc0.md:case_study", "doc1.md:case_study", "doc2.md:case_study"]);
      expect(maxInflight).toBe(1);
      const list = within(screen.getByTestId("evidence-results"));
      expect(list.getByText("doc1.md").parentElement!.textContent).toContain("already uploaded");
      expect(list.getByText("doc0.md").parentElement!.textContent).toContain("Added (2 passages)");
      expect(list.getByText("doc2.md").parentElement!.textContent).toContain("Added (2 passages)");
      await waitFor(() => expect(calls(m, "GET /api/evidence/documents")).toBe(2));
    });
    it("a 429 stops the queue and says which files were not uploaded", async () => {
      const msg = "You've reached the limit of 60 evidence uploads an hour. Try again in about 12 minutes.";
      let n = 0;
      const m = serve({ "GET /api/evidence/documents": { documents: [] },
        "POST /api/evidence/documents": () => (++n === 2 ? reply(429, { error: "upload_rate_limited", message: msg }) : reply(201, { passages: 1 })) });
      render(<EvidencePage />);
      fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: names(4) } });
      fireEvent.click(screen.getByRole("button", { name: "Upload" }));
      const alert = await screen.findByRole("alert");
      expect(alert.textContent).toContain(msg);
      expect(alert.textContent).toContain("2 files were not uploaded");
      expect(calls(m, "POST /api/evidence/documents")).toBe(2);
      const list = within(screen.getByTestId("evidence-results"));
      expect(list.getByText("doc2.md").parentElement!.textContent).toContain("Not uploaded");
      expect(list.getByText("doc3.md").parentElement!.textContent).toContain("Not uploaded");
      expect(list.getByText("doc0.md").parentElement!.textContent).toContain("Added");
    });
    it("a too-large or unsupported file does not stop the others", async () => {
      const m = serve({ "GET /api/evidence/documents": { documents: [] },
        "POST /api/evidence/documents": (init) => (((init.body as FormData).get("file") as File).name === "big.pdf"
          ? reply(413, { error: "too_large", message: "That file is over the 20 MB limit." }) : reply(201, { passages: 1 })) });
      render(<EvidencePage />);
      fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: [new File(["a"], "a.txt"), new File(["b"], "big.pdf"), new File(["c"], "pic.png"), new File(["d"], "d.md")] } });
      fireEvent.click(screen.getByRole("button", { name: "Upload" }));
      expect(await screen.findByText(/Added 2 of 4 files/)).toBeTruthy();
      expect(calls(m, "POST /api/evidence/documents")).toBe(3); // pic.png never leaves the browser
      const list = within(screen.getByTestId("evidence-results"));
      expect(list.getByText("big.pdf").parentElement!.textContent).toContain("over the 20 MB limit");
      expect(list.getByText("pic.png").parentElement!.textContent).toContain("not supported");
    });
    it("says how many files were not added next to the green notice when some are refused", async () => {
      serve({ "GET /api/evidence/documents": { documents: [] },
        "POST /api/evidence/documents": (init) => (((init.body as FormData).get("file") as File).name === "doc1.md" ? reply(409, { error: "duplicate_document", message: "dup" }) : reply(201, { passages: 1 })) });
      render(<EvidencePage />);
      fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: names(3) } });
      fireEvent.click(screen.getByRole("button", { name: "Upload" }));
      expect(await screen.findByText(/Added 2 of 3 files.*1 file was not added \(see below\)/)).toBeTruthy();
    });
    it("describes the file input by the hint and announces how many files are chosen", async () => {
      serve({ "GET /api/evidence/documents": { documents: [] } });
      render(<EvidencePage />);
      const input = await screen.findByLabelText(/^Files/);
      const hint = document.getElementById(input.getAttribute("aria-describedby") ?? "");
      expect(hint?.textContent).toContain("Select several files");
      const live = screen.getByTestId("evidence-picked");
      expect(live.getAttribute("aria-live")).toBe("polite");
      expect(live.textContent).toBe("");
      fireEvent.change(input, { target: { files: names(1) } });
      expect(live.textContent).toBe("1 file chosen.");
      fireEvent.change(input, { target: { files: names(3) } });
      expect(live.textContent).toBe("3 files chosen.");
    });
    it("stops sending when the page is left mid-queue", async () => {
      let release!: () => void;
      const gate = new Promise<void>((r) => { release = r; });
      let finished!: () => void;
      const handled = new Promise<void>((r) => { finished = r; });
      const m = serve({ "GET /api/evidence/documents": { documents: [] },
        "POST /api/evidence/documents": async () => { await gate; finished(); return reply(201, { passages: 1 }); } });
      const { unmount } = render(<EvidencePage />);
      fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: names(3) } });
      fireEvent.click(screen.getByRole("button", { name: "Upload" }));
      await waitFor(() => expect(calls(m, "POST /api/evidence/documents")).toBe(1));
      unmount(); release();
      await handled; // the first upload has now returned; the queue would send the next file within a few microtask turns
      for (let i = 0; i < 50; i++) await Promise.resolve();
      await new Promise((r) => setTimeout(r, 0)); // also covers a send scheduled through a macrotask (e.g. a setTimeout(0) between files)
      expect(calls(m, "POST /api/evidence/documents")).toBe(1);
    });
    it("stops the queue on a 401 like on a 429", async () => {
      const m = serve({ "GET /api/evidence/documents": { documents: [] },
        "POST /api/evidence/documents": () => reply(401, { error: "unauthenticated", message: "Please sign in." }) });
      render(<EvidencePage />);
      fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: names(3) } });
      fireEvent.click(screen.getByRole("button", { name: "Upload" }));
      expect((await screen.findByRole("alert")).textContent).toContain("2 files were not uploaded");
      expect(calls(m, "POST /api/evidence/documents")).toBe(1);
    });
    describe("busy server", () => {
      const run = () => { uploadWait.scale = 0; };
      afterEach(() => { uploadWait.scale = 1; });
      it("waits and retries a file once on 503 tenant_busy", async () => {
        run();
        let n = 0;
        const m = serve({ "GET /api/evidence/documents": { documents: [] },
          "POST /api/evidence/documents": () => (++n === 1 ? reply(503, { error: "tenant_busy", message: "Still reading." }) : reply(201, { passages: 1 })) });
        render(<EvidencePage />);
        fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: names(2) } });
        fireEvent.click(screen.getByRole("button", { name: "Upload" }));
        expect(await screen.findByText(/Added 2 of 2 files/)).toBeTruthy();
        expect(calls(m, "POST /api/evidence/documents")).toBe(3);
      });
      it("stops the queue and lists the rest when it is still busy after the retry", async () => {
        run();
        const m = serve({ "GET /api/evidence/documents": { documents: [] },
          "POST /api/evidence/documents": () => reply(503, { error: "busy", message: "The server is busy." }) });
        render(<EvidencePage />);
        fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: names(3) } });
        fireEvent.click(screen.getByRole("button", { name: "Upload" }));
        expect((await screen.findByRole("alert")).textContent).toContain("2 files were not uploaded");
        expect(calls(m, "POST /api/evidence/documents")).toBe(2);
        expect(within(screen.getByTestId("evidence-results")).getByText("doc2.md").parentElement!.textContent).toContain("Not uploaded");
      });
    });
    it("prevents the browser from opening a file dropped outside the zone while the page is shown", async () => {
      serve({ "GET /api/evidence/documents": { documents: [] } });
      const { unmount } = render(<EvidencePage />);
      await screen.findByLabelText(/^Files/);
      const ev = () => { const e = new Event("drop", { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; };
      expect(ev()).toBe(true);
      unmount();
      expect(ev()).toBe(false);
    });
    it("takes files dropped on the evidence page and uploads them", async () => {
      const m = serve({ "GET /api/evidence/documents": { documents: [] }, "POST /api/evidence/documents": () => reply(201, { passages: 1 }) });
      render(<EvidencePage />);
      const zone = await screen.findByTestId("evidence-dropzone");
      fireEvent.dragOver(zone, { dataTransfer: { files: [] } });
      fireEvent.drop(zone, { dataTransfer: { files: names(3) } });
      expect((await screen.findByTestId("evidence-picked")).textContent).toContain("3 files chosen");
      fireEvent.click(screen.getByRole("button", { name: "Upload" }));
      expect(await screen.findByText(/Added 3 of 3 files/)).toBeTruthy();
      expect(calls(m, "POST /api/evidence/documents")).toBe(3);
    });
  });
  it("offers sample data on an empty library, calls the endpoint and opens the pack", async () => {
    const m = serve({ "GET /api/evidence/documents": { documents: [] },
      "POST /api/sample-data": () => reply(201, { pack_id: PID, evidence_documents: 32 }) });
    render(<EvidencePage me={makeMe()} />);
    fireEvent.click(await screen.findByRole("button", { name: "Try with sample data" }));
    await waitFor(() => expect(window.location.pathname + window.location.search).toBe(`/pack?id=${PID}`));
    expect(calls(m, "POST /api/sample-data")).toBe(1);
  });
  it("shows the server's refusal when the library is not empty, and hides the button for members and filled libraries", async () => {
    serve({ "GET /api/evidence/documents": { documents: [] },
      "POST /api/sample-data": () => reply(409, { error: "sample_data_exists", message: "Your evidence library already has documents, so sample data was not loaded." }) });
    const { unmount } = render(<EvidencePage me={makeMe()} />);
    fireEvent.click(await screen.findByRole("button", { name: "Try with sample data" }));
    expect((await screen.findByRole("alert")).textContent).toContain("already has documents");
    unmount();
    serve({ "GET /api/evidence/documents": { documents: [] } });
    const member = render(<EvidencePage me={makeMe({}, "member")} />);
    await screen.findByText("Nothing here yet.");
    expect(screen.queryByRole("button", { name: "Try with sample data" })).toBeNull();
    member.unmount();
    serve({ "GET /api/evidence/documents": { documents: [doc] } });
    render(<EvidencePage me={makeMe()} />);
    await screen.findByText("quality.txt");
    expect(screen.queryByRole("button", { name: "Try with sample data" })).toBeNull();
  });
  it("hides the sample button until the user is known to be an owner (T-393b)", async () => {
    serve({ "GET /api/evidence/documents": { documents: [] } });
    const { unmount } = render(<EvidencePage me={null} />);
    await screen.findByText("Nothing here yet.");
    expect(screen.queryByRole("button", { name: "Try with sample data" })).toBeNull();
    unmount();
    render(<EvidencePage />);
    await screen.findByText("Nothing here yet.");
    expect(screen.queryByRole("button", { name: "Try with sample data" })).toBeNull();
  });
  it("clears the upload notice when sample data is loaded from the Evidence page (T-393b)", async () => {
    const names = (n: number) => Array.from({ length: n }, (_, i) => new File([`x${i}`], `doc${i}.md`));
    uploadWait.scale = 0;
    try {
      serve({ "GET /api/evidence/documents": { documents: [] }, "POST /api/evidence/documents": () => reply(201, { passages: 1 }),
        "POST /api/sample-data": () => reply(409, { error: "sample_data_exists", message: "Your evidence library already has documents, so sample data was not loaded." }) });
      render(<EvidencePage me={makeMe()} />);
      fireEvent.change(await screen.findByLabelText(/^Files/), { target: { files: names(1) } });
      fireEvent.click(screen.getByRole("button", { name: "Upload" }));
      expect(await screen.findByText(/are now available to cite/)).toBeTruthy();
      fireEvent.click(screen.getByRole("button", { name: "Try with sample data" }));
      expect((await screen.findByRole("alert")).textContent).toContain("already has documents");
      expect(screen.queryByText(/are now available to cite/)).toBeNull();
    } finally { uploadWait.scale = 1; }
  });
  it("needs a file before uploading", async () => {
    serve({ "GET /api/evidence/documents": { documents: [] } });
    render(<EvidencePage />);
    fireEvent.click(await screen.findByRole("button", { name: "Upload" }));
    expect((await screen.findByRole("alert")).textContent).toContain("Choose a file");
  });
  it("soft-deletes only after a confirmation", async () => {
    let docs = [doc];
    const m = serve({ "GET /api/evidence/documents": () => reply(200, { documents: docs }),
      "DELETE /api/documents/d1": () => { docs = []; return reply(204); } });
    render(<EvidencePage />);
    fireEvent.click(await screen.findByRole("button", { name: "Remove quality.txt" }));
    expect(calls(m, "DELETE /api/documents/d1")).toBe(0);
    expect(document.body.textContent).toMatch(/kept for up to 90 days for the audit trail/);
    fireEvent.click(screen.getByRole("button", { name: "Keep" }));
    fireEvent.click(screen.getByRole("button", { name: "Remove quality.txt" }));
    fireEvent.click(screen.getByRole("button", { name: "Yes, remove" }));
    expect(await screen.findByText(/need checking again/)).toBeTruthy();
    expect(await screen.findByText("Nothing here yet.")).toBeTruthy();
  });
});

describe("draft with source passages and claims", () => {
  const draft = { id: "dr", requirement_id: RID, version: 2, text: "We hold ISO 9001 [E-4]. We cleaned 500 schools.", word_count: 9, word_limit: 5, retrieved_ids: [4], cited_ids: [4],
    outside_ids: [], gap_count: 1, flags: [], author: "ai", status: "blocked", model: "m", created_at: "x" };
  const claims = [
    { seq: 1, span: "We hold ISO 9001 [E-4].", kind: "accreditation", cited_ids: [4], verdict: "supported", evidence_quote: "hold ISO 9001 certification", reason: "", decided_by: "model" },
    { seq: 2, span: "We cleaned 500 schools.", kind: "number", cited_ids: [], verdict: "unsupported", evidence_quote: "", reason: "No evidence for 500", decided_by: "rule" },
    { seq: 3, span: "Maybe this", kind: "fact", cited_ids: [], verdict: "unchecked", evidence_quote: "", reason: "A digit", decided_by: "rule" },
  ];
  const table = (over: Record<string, Handler | Record<string, unknown>> = {}) => ({
    [`GET /api/requirements/${RID}/draft`]: { requirement: req({ status: "confirmed" }), draft, versions: [{ version: 2, author: "ai", word_count: 9 }] },
    [`GET /api/requirements/${RID}/claims`]: { draft_version: 2, checked: true, claims },
    "GET /api/evidence/passages?ids=4": { passages: [{ display_no: 4, label: "E-4", document: "quality.txt", page_from: 1, page_to: 1, page_label: "page", heading: null, removed: false, text: "We hold ISO 9001 certification across all sites." }] },
    [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "drafting" }), tasks: [] }, ...over });

  it("labels a Word or text source as a section and a PDF source as a page (T-272)", async () => {
    at(`/draft?id=${RID}`);
    const p = { display_no: 4, label: "E-4", document: "quality.txt", page_from: 2, page_to: 3, heading: null, removed: false, text: "We hold ISO 9001 certification across all sites." };
    serve(table({ "GET /api/evidence/passages?ids=4": { passages: [{ ...p, page_label: "section" }] } }));
    render(<DraftPage />);
    expect(within(await screen.findByTestId("passage-4")).getByText(/E-4 · quality.txt, section 2-3/)).toBeTruthy();
  });

  it("falls back to section, not page, when page_label is missing (T-275)", async () => {
    at(`/draft?id=${RID}`);
    const p = { display_no: 4, label: "E-4", document: "quality.docx", page_from: 2, page_to: 2, heading: null, removed: false, text: "We hold ISO 9001 certification across all sites." };
    serve(table({ "GET /api/evidence/passages?ids=4": { passages: [p] } }));
    render(<DraftPage />);
    expect(within(await screen.findByTestId("passage-4")).getByText(/E-4 · quality.docx, section 2/)).toBeTruthy();
  });

  it("shows a PDF passage as a page", async () => {
    at(`/draft?id=${RID}`);
    const p = { display_no: 4, label: "E-4", document: "policy.pdf", page_from: 2, page_to: 2, page_label: "page", heading: null, removed: false, text: "We hold ISO 9001 certification across all sites." };
    serve(table({ "GET /api/evidence/passages?ids=4": { passages: [p] } }));
    render(<DraftPage />);
    expect(within(await screen.findByTestId("passage-4")).getByText(/E-4 · policy.pdf, page 2/)).toBeTruthy();
  });

  it("shows the cited passage beside the draft and highlights non-supported claims", async () => {
    at(`/draft?id=${RID}`);
    serve(table());
    render(<DraftPage />);
    const passage = await screen.findByTestId("passage-4");
    expect(within(passage).getByText(/E-4 · quality.txt, page 1/)).toBeTruthy();
    expect(within(passage).getByText(/ISO 9001 certification across all sites/)).toBeTruthy();
    const marks = document.querySelectorAll("mark");
    expect([...marks].map((m) => [m.getAttribute("data-verdict"), m.textContent])).toEqual([["unsupported", "We cleaned 500 schools."]]);
    const rows = await screen.findAllByRole("row");
    expect(rows.filter((r) => r.getAttribute("data-verdict") === "unsupported")[0].className).toContain("red");
    expect(rows.filter((r) => r.getAttribute("data-verdict") === "unchecked")[0].className).toContain("amber");
    expect(screen.getByText("Over the limit")).toBeTruthy();
    expect(screen.getByText("1 gap to fill")).toBeTruthy();
    expect(screen.getByText(/2 claims are not supported/)).toBeTruthy();
  });

  it("shows an opinion claim in amber and does not count it as unsupported (T-291)", async () => {
    at(`/draft?id=${RID}`);
    const op = { seq: 4, span: "We care about quality.", kind: "opinion", cited_ids: [], verdict: "opinion", evidence_quote: "", reason: "Opinion with no checkable fact", decided_by: "rule" };
    serve(table({ [`GET /api/requirements/${RID}/claims`]: { draft_version: 2, checked: true, claims: [claims[0], op] } }));
    render(<DraftPage />);
    expect(await screen.findByText("Opinion — not checked")).toBeTruthy();
    const rows = await screen.findAllByRole("row");
    expect(rows.filter((r) => r.getAttribute("data-verdict") === "opinion")[0].className).toContain("amber");
    expect(screen.queryByText(/not supported by your evidence/)).toBeNull();
  });

  it("flags a removed passage and saves an edit against the shown version", async () => {
    at(`/draft?id=${RID}`);
    const m = serve(table({
      "GET /api/evidence/passages?ids=4": { passages: [{ display_no: 4, label: "E-4", document: "quality.txt", page_from: 1, page_to: 1, heading: null, removed: true, text: "" }] },
      [`PUT /api/requirements/${RID}/draft`]: (init) => { expect(JSON.parse(init.body as string)).toEqual({ text: "Short.", base_version: 2 }); return reply(201, draft); } }));
    render(<DraftPage />);
    expect(await screen.findByText(/This evidence was removed/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    fireEvent.change(screen.getByLabelText("Answer"), { target: { value: "Short." } });
    fireEvent.click(screen.getByRole("button", { name: "Save as a new version" }));
    await waitFor(() => expect(calls(m, `PUT /api/requirements/${RID}/draft`)).toBe(1));
  });

  it("offers no editing once the pack is signed off", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "signed" }), tasks: [] } }));
    render(<DraftPage />);
    await screen.findByTestId("passage-4");
    await waitFor(() => expect(screen.queryByRole("button", { name: "Edit" })).toBeNull());
  });

  it("says so when nothing has been drafted", async () => {
    at(`/draft?id=${RID}`);
    serve({ [`GET /api/requirements/${RID}/draft`]: { requirement: req(), draft: null, versions: [] }, [`GET /api/requirements/${RID}/claims`]: { draft_version: null, checked: false, claims: [] },
      [`GET /api/packs/${PID}/status`]: { pack: pack(), tasks: [] } });
    render(<DraftPage />);
    expect(await screen.findByText(/No answer has been drafted yet/)).toBeTruthy();
  });

  it("AnswerText never renders markup from the text", () => {
    render(<AnswerText text={'<img src=x onerror=alert(1)> [E-1]'} claims={[]} />);
    expect(document.querySelector("img")).toBeNull();
    expect(screen.getByText("[E-1]")).toBeTruthy();
  });

  it("AnswerText shows a multi-id bracket as one chip", () => {
    render(<AnswerText text={"We hold ISO 9001 [E-17,E-4] and more [E-3; E-5]."} claims={[]} />);
    expect(screen.getByText("[E-17,E-4]").className).toContain("bg-blue-100");
    expect(screen.getByText("[E-3; E-5]").className).toContain("bg-blue-100");
  });
});

describe("coverage and sign-off", () => {
  const row = { requirement_id: RID, seq: 1, ref: "Q1", kind: "question", text: "Quality", answered: true, words: 120, word_limit: 300, within_limit: true, gaps: 0, checked: true, claims: { supported: 2 }, covered: true };
  const cov = (over = {}) => ({ pack: pack({ status: "ready" }), rows: [row], export: { allowed: false, reasons: ["no_signoff: the pack has not been signed off"] },
    statement: { version: "v1", text: "My firm is responsible for every statement." }, signoff: null, notice: "This is a checklist. It does not say the bid is compliant.", ...over });
  const tbl = (c: Record<string, unknown>, extra: Record<string, Handler | Record<string, unknown>> = {}) => ({ [`GET /api/packs/${PID}/coverage`]: c, [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "ready" }), tasks: [] }, ...extra });

  it("lists every opinion sentence for the signer, labelled as not checked (T-291)", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({ rows: [{ ...row, claims: { supported: 2, opinion: 1 } }], opinions: [{ requirement_id: RID, ref: "Q1", seq: 1, span: "We care about quality.", reason: "Opinion" }],
      export: { allowed: true, reasons: [] } })));
    render(<CoveragePage />);
    const list = await screen.findByTestId("opinion-list");
    expect(within(list).getByText(/We care about quality\./)).toBeTruthy();
    expect(screen.getByText("Opinion sentences, not evidence-checked")).toBeTruthy();
    expect(screen.getByText(/1 opinion — not checked/)).toBeTruthy();
  });

  it("a member sees why they cannot sign off, with no sign-off form (T-254)", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov()));
    render(<CoveragePage me={makeMe({}, "member")} />);
    expect(await screen.findByTestId("owner-only-signoff")).toBeTruthy();
    expect(screen.getByText(/Only the account owner can sign off/)).toBeTruthy();
    expect(OWNER_ONLY_SIGNOFF).toMatch(/account owner/);
    expect(screen.queryByRole("button", { name: "Sign off this pack" })).toBeNull();
    expect(screen.queryByLabelText("Your full name")).toBeNull();
  });

  it("a member does not see Reopen for edits on a signed pack, an owner does (T-264)", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(signedCov()));
    const { unmount } = render(<CoveragePage me={makeMe({}, "member")} />);
    expect(await screen.findByRole("button", { name: "Export Word document" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Reopen for edits" })).toBeNull();
    expect(screen.getByTestId("owner-only-reopen").textContent).toContain(OWNER_ONLY_REOPEN); // T-265: says why
    unmount();
    render(<CoveragePage me={makeMe({}, "owner")} />);
    expect(await screen.findByRole("button", { name: "Reopen for edits" })).toBeTruthy();
  });

  it("the sign-off screen tells the owner their email is printed in the export (T-264)", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov()));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    expect(await screen.findByTestId("email-in-export")).toBeTruthy();
    expect(screen.getByText(/account email will be printed in the header of the exported Word file/)).toBeTruthy();
  });

  it("an owner still gets the sign-off form (T-254)", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov()));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    expect(await screen.findByRole("button", { name: "Sign off this pack" })).toBeTruthy();
    expect(screen.queryByTestId("owner-only-signoff")).toBeNull();
  });

  it("a 403 from sign-off is shown to the user (T-254)", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({ export: { allowed: true, reasons: [] } }), { [`POST /api/packs/${PID}/signoff`]: () => reply(403, { error: "forbidden", message: "Only the account owner can do that." }) }));
    render(<CoveragePage />);
    fireEvent.change(await screen.findByLabelText("Your full name"), { target: { value: "Ann Lee" } });
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "Sign off this pack" }));
    expect(await screen.findByText("Only the account owner can do that.")).toBeTruthy();
  });

  it("shows the checklist banner, the statement and signs off with name and tick", async () => {
    at(`/coverage?id=${PID}`);
    let signed = false;
    const m = serve(tbl(cov(), {}));
    m.mockImplementation(async (path: string, init: RequestInit = {}) => {
      const key = `${init.method ?? "GET"} ${path}`;
      if (key === `GET /api/packs/${PID}/coverage`) return reply(200, signed ? cov({ pack: pack({ status: "signed" }), signoff: { reviewer_name: "Ann Lee", signed_at: "2026-11-27T10:00:00Z" } }) : cov());
      if (key === `GET /api/packs/${PID}/status`) return reply(200, { pack: pack({ status: "ready" }), tasks: [] });
      if (key === `POST /api/packs/${PID}/signoff`) { expect(JSON.parse(init.body as string)).toEqual({ reviewer_name: "Ann Lee", accept_statement: true, statement_version: "v1" }); signed = true; return reply(201, {}); }
      throw new Error(key);
    });
    render(<CoveragePage />);
    expect(await screen.findByText(/does not say the bid is compliant/)).toBeTruthy();
    expect(screen.getByLabelText("Responsibility statement").textContent).toBe("My firm is responsible for every statement.");
    const button = screen.getByRole("button", { name: "Sign off this pack" }) as HTMLButtonElement;
    expect(button.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText("Your full name"), { target: { value: "Ann Lee" } });
    expect(button.disabled).toBe(true);  // still needs the tick
    fireEvent.click(screen.getByRole("checkbox"));
    expect(button.disabled).toBe(false);
    fireEvent.click(button);
    expect(await screen.findByText(/Signed off by Ann Lee/)).toBeTruthy();
  });

  const signedCov = () => cov({ pack: pack({ status: "signed" }), signoff: { reviewer_name: "Ann Lee", signed_at: "2026-11-27T10:00:00Z" }, export: { allowed: true, reasons: [] } });

  it("exports the Word document through a blob download when signed", async () => {
    at(`/coverage?id=${PID}`);
    const create = vi.fn(() => "blob:x"), revoke = vi.fn();
    Object.assign(URL, { createObjectURL: create, revokeObjectURL: revoke });
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    const m = serve(tbl(signedCov(), { [`GET /api/packs/${PID}/export`]: () => new Response("x", { status: 200, headers: { "Content-Disposition": 'attachment; filename="Cleaning-draft.docx"' } }) }));
    render(<CoveragePage />);
    fireEvent.click(await screen.findByRole("button", { name: "Export Word document" }));
    await screen.findByText(/Word document was downloaded/);
    expect(calls(m, `GET /api/packs/${PID}/export`)).toBe(1);
    expect(create).toHaveBeenCalledTimes(1);
    expect(click).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(revoke).toHaveBeenCalledWith("blob:x"), { timeout: 3000 });
    expect(document.body.textContent).not.toMatch(/£|price/i);
    click.mockRestore();
  });

  it("shows the server's refusal when the export is blocked", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(signedCov(), { [`GET /api/packs/${PID}/export`]: () => reply(409, { error: "export_blocked", message: "Export is blocked: Evidence was removed after sign-off.", codes: ["evidence_removed"] }) }));
    render(<CoveragePage />);
    fireEvent.click(await screen.findByRole("button", { name: "Export Word document" }));
    expect(await screen.findByText(/Export is blocked: Evidence was removed after sign-off\./)).toBeTruthy();
    expect(document.body.textContent).not.toContain("evidence_removed");
  });

  it("reopens only after a confirm", async () => {
    at(`/coverage?id=${PID}`);
    let reopened = false;
    const m = serve(tbl(signedCov()));
    m.mockImplementation(async (path: string, init: RequestInit = {}) => {
      const key = `${init.method ?? "GET"} ${path}`;
      if (key === `GET /api/packs/${PID}/coverage`) return reply(200, reopened ? cov() : signedCov());
      if (key === `GET /api/packs/${PID}/status`) return reply(200, { pack: pack({ status: "ready" }), tasks: [] });
      if (key === `POST /api/packs/${PID}/reopen`) { reopened = true; return reply(200, {}); }
      throw new Error(key);
    });
    const confirm = vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
    render(<CoveragePage />);
    const btn = await screen.findByRole("button", { name: "Reopen for edits" });
    fireEvent.click(btn);
    expect(calls(m, `POST /api/packs/${PID}/reopen`)).toBe(0);
    fireEvent.click(btn);
    expect(await screen.findByRole("button", { name: "Sign off this pack" })).toBeTruthy();
    expect(calls(m, `POST /api/packs/${PID}/reopen`)).toBe(1);
    confirm.mockRestore();
  });

  it("lists what blocks sign-off and keeps the button off", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({ export: { allowed: false, reasons: ["claims_blocked: 1 claim(s) in question x are not supported by evidence", "no_signoff: none"] } })));
    render(<CoveragePage />);
    expect(await screen.findByText(/1 claim\(s\) in question x are not supported/)).toBeTruthy();
    expect((screen.getByRole("button", { name: "Sign off this pack" }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("shows a blocker by question number and title, not an id", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({ export: { allowed: false, reasons: ['missing_draft: question 4.4(b) ("Health and safety") has no draft'] } })));
    render(<CoveragePage />);
    expect(await screen.findByText('question 4.4(b) ("Health and safety") has no draft')).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/[0-9a-f]{8}-[0-9a-f]{4}-/);
  });

  it("scrolls the coverage table sideways inside a labelled wrapper", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({})));
    render(<CoveragePage />);
    const w = await screen.findByTestId("coverage-scroll");
    expect(w.className).toContain("overflow-x-auto");
    expect(w.querySelector("table")).toBeTruthy();
    expect(screen.getByTestId("coverage-scroll-hint")).toBeTruthy();
  });

  it("shows the server's refusal", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov(), { [`POST /api/packs/${PID}/signoff`]: () => reply(409, { error: "export_blocked", message: "Sign-off is not possible yet: Evidence was removed after sign-off.", codes: ["evidence_removed"] }) }));
    render(<CoveragePage />);
    fireEvent.change(await screen.findByLabelText("Your full name"), { target: { value: "Ann" } });
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "Sign off this pack" }));
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Evidence was removed after sign-off.");
    expect(alert.textContent).not.toContain("evidence_removed");
  });

  it("marks unanswered and over-limit rows", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({ rows: [{ ...row, answered: false, words: 400, within_limit: false, checked: false, gaps: 2, claims: { unsupported: 1 } }] })));
    render(<CoveragePage />);
    const r = await screen.findByTestId("cov-1");
    expect(within(r).getByText("Over")).toBeTruthy();
    expect(within(r).getByText("1 unsupported")).toBeTruthy();
    expect(within(r).getAllByText("No").length).toBe(2);
  });
});

describe("T-397 low bugs from the bug hunt", () => {
  it("B-3: a timed-out or unreachable AI task says it took too long, never the code", () => {
    for (const code of ["timeout", "ai_unavailable"]) {
      const text = failedTaskText("draft", code);
      expect(text).toBe("The last step (Drafting answers) did not finish: the AI service took too long to answer. You can run it again.");
    }
  });

  it("T-405 S-1: an internal failure says something went wrong on our side, not that the AI was slow", () => {
    const text = failedTaskText("draft", "internal");
    expect(text).toBe("The last step (Drafting answers) did not finish: something went wrong on our side. Please try again; if it keeps happening, contact support.");
    expect(text).not.toContain("took too long");
    expect(text).not.toContain("(internal)");
  });

  it("B-6: a too-long title shows the named field problem and the inputs carry maxLength", async () => {
    serve({ "GET /api/packs": { packs: [] }, "POST /api/packs": () => reply(422, { error: "invalid_input", message: "Some fields need fixing.",
      fields: [{ field: "title", problem: "Pack title is too long (at most 200 characters)." }] }) });
    render(<PacksPage />);
    const title = await screen.findByLabelText("Pack title");
    expect(title.getAttribute("maxlength")).toBe("200");
    expect(screen.getByLabelText("Buyer (council)").getAttribute("maxlength")).toBe("200");
    fireEvent.change(title, { target: { value: "T" } });
    fireEvent.click(screen.getByRole("button", { name: "Create pack" }));
    const text = (await screen.findByRole("alert")).textContent ?? "";
    expect(text).toContain("Pack title is too long (at most 200 characters).");
    expect(text).not.toContain("Some fields need fixing");
  });

  it("B-7: a pack that failed to load shows only the error and the way back", async () => {
    at(`/pack?id=${PID}`);
    serve({ [`GET /api/packs/${PID}`]: () => reply(404, { error: "not_found", message: "That tender pack doesn't exist." }),
      [`GET /api/packs/${PID}/documents`]: () => reply(404, { error: "not_found", message: "That tender pack doesn't exist." }),
      [`GET /api/packs/${PID}/requirements`]: () => reply(404, { error: "not_found", message: "That tender pack doesn't exist." }),
      [`GET /api/packs/${PID}/status`]: () => reply(404, { error: "not_found", message: "That tender pack doesn't exist." }) });
    render(<PackPage />);
    expect((await screen.findByRole("alert")).textContent).toContain("doesn't exist");
    expect(screen.getByRole("link", { name: /All packs/ })).toBeTruthy();
    expect(screen.queryByLabelText("Add a tender document")).toBeNull();
    expect(screen.queryByRole("link", { name: "Review the checklist" })).toBeNull();
    expect(screen.queryByRole("link", { name: "Coverage and sign-off" })).toBeNull();
  });

  it("B-10: a double click on Confirm the checklist sends one request", async () => {
    at(`/checklist?id=${PID}`);
    let release: () => void = () => {};
    const gate = new Promise<void>((r) => { release = r; });
    const m = serve({ [`GET /api/packs/${PID}/requirements`]: { requirements: [req()] }, [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "review" }), tasks: [] },
      [`POST /api/packs/${PID}/confirm`]: async () => { await gate; return reply(200, { confirmed: 1, pack: pack({ status: "drafting" }) }); } });
    render(<ChecklistPage />);
    const button = await screen.findByRole("button", { name: "Confirm the checklist" });
    fireEvent.click(button);
    fireEvent.click(button);
    await act(async () => { release(); await gate; });
    expect(await screen.findByText(/Checklist confirmed/)).toBeTruthy();
    expect(calls(m, `POST /api/packs/${PID}/confirm`)).toBe(1);
  });
});

describe("T-405 S-2: confirm guard works within one tick", () => {
  it("two clicks before React re-renders still send one request", async () => {
    at(`/checklist?id=${PID}`);
    let release: () => void = () => {};
    const gate = new Promise<void>((r) => { release = r; });
    const m = serve({ [`GET /api/packs/${PID}/requirements`]: { requirements: [req()] }, [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "review" }), tasks: [] },
      [`POST /api/packs/${PID}/confirm`]: async () => { await gate; return reply(200, { confirmed: 1, pack: pack({ status: "drafting" }) }); } });
    render(<ChecklistPage />);
    const button = await screen.findByRole("button", { name: "Confirm the checklist" });
    act(() => { button.click(); button.click(); }); // one batch: the button is not disabled between the clicks
    await act(async () => { release(); await gate; });
    expect(await screen.findByText(/Checklist confirmed/)).toBeTruthy();
    expect(calls(m, `POST /api/packs/${PID}/confirm`)).toBe(1);
  });

  it("the guard resets after a failure, so the user can try again", async () => {
    at(`/checklist?id=${PID}`);
    let n = 0;
    const m = serve({ [`GET /api/packs/${PID}/requirements`]: { requirements: [req()] }, [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "review" }), tasks: [] },
      [`POST /api/packs/${PID}/confirm`]: () => (++n === 1 ? reply(500, { error: "internal", message: "Boom." }) : reply(200, { confirmed: 1, pack: pack({ status: "drafting" }) })) });
    render(<ChecklistPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Confirm the checklist" }));
    expect((await screen.findByRole("alert")).textContent).toContain("Boom.");
    fireEvent.click(await screen.findByRole("button", { name: "Confirm the checklist" }));
    expect(await screen.findByText(/Checklist confirmed/)).toBeTruthy();
    expect(calls(m, `POST /api/packs/${PID}/confirm`)).toBe(2);
  });
});

describe("failedTaskText AI allowance codes (T-468 F-2)", () => {
  it.each(["ai_daily_cap_reached", "ai_cap_reached", "ai_trial_pool_reached", "ai_budget_reached"])("%s stops early and says the work is kept for a draft task", (code) => {
    const text = failedTaskText("draft", code);
    expect(text).toMatch(/stopped early/);
    expect(text).toMatch(/Answers already written are kept\.$/);
    expect(text).not.toMatch(/ai_|You can run it again\.$/);
    expect(text).not.toBe(failedTaskText("draft", "something_else"));
  });
  it.each(["extract", "claimcheck"])("a failed %s task does not claim answers are kept", (kind) => {
    for (const code of ["ai_daily_cap_reached", "ai_cap_reached", "ai_trial_pool_reached", "ai_budget_reached"]) {
      expect(failedTaskText(kind, code)).not.toMatch(/kept/);
    }
  });
  it("the budget message is neutral: no promise of tomorrow", () => {
    const text = failedTaskText("draft", "ai_budget_reached");
    expect(text).toMatch(/paused/);
    expect(text).toMatch(/contact support/);
    expect(text).not.toMatch(/tomorrow|resets/i);
  });
  it("the monthly message says UTC", () => {
    expect(failedTaskText("draft", "ai_cap_reached")).toContain("1st (UTC)");
  });
});

describe("failedTaskText", () => {
  it("explains refusal codes in plain words", () => {
    expect(failedTaskText("claimcheck", "email_not_verified")).toBe("The last step (Checking claims) did not run. Confirm your email address, then run it again.");
    expect(failedTaskText("draft", "plan_required")).toContain("Choose a plan");
    expect(failedTaskText("extract", "rate_limited")).toContain("Wait a minute");
    expect(failedTaskText("draft", "too_many_versions")).toContain("did not save a new draft");
  });
  it("keeps the generic text for other codes and for none", () => {
    expect(failedTaskText("draft", "weird_code")).toBe("The last step (Drafting answers) did not finish. You can run it again.");
    expect(failedTaskText("draft", null)).toBe("The last step (Drafting answers) did not finish. You can run it again.");
  });
});

describe("unverified trial users and AI refusals (T-258)", () => {
  const unverified = () => { const m = makeMe(); m.user.email_verified = false; return m; };
  const docs = [{ id: "d", kind: "tender", filename: "tender.pdf", category: null, page_count: 3, created_at: "x" }];
  const packTable = (st: string, extra: Record<string, Handler | Record<string, unknown>> = {}) => ({
    [`GET /api/packs/${PID}`]: pack({ status: st }), [`GET /api/packs/${PID}/documents`]: { documents: docs },
    [`GET /api/packs/${PID}/requirements`]: { requirements: [] },
    [`GET /api/packs/${PID}/status`]: { pack: pack({ status: st }), tasks: [] }, ...extra });
  const draftTable = (extra: Record<string, Handler | Record<string, unknown>> = {}) => ({
    [`GET /api/requirements/${RID}/draft`]: { requirement: req({ status: "confirmed" }), draft: { id: "dr", requirement_id: RID, version: 1, text: "Answer", word_count: 1, word_limit: 5,
      retrieved_ids: [], cited_ids: [], outside_ids: [], gap_count: 0, flags: [], author: "ai", status: "ok", model: "m", created_at: "x" }, versions: [] },
    [`GET /api/requirements/${RID}/claims`]: { draft_version: 1, checked: false, claims: [] },
    [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "drafting" }), tasks: [] }, ...extra });
  const disabled = (name: string) => (screen.getByRole("button", { name }) as HTMLButtonElement).disabled;

  it("aiHeld mirrors the server rule", () => {
    expect(aiHeld(unverified())).toBe(true);
    expect(aiHeld(makeMe())).toBe(false);
    expect(aiHeld(makeMe({ status: "active" }))).toBe(false);
    expect(aiHeld(undefined)).toBe(false);
    const member = makeMe({}, "member"); member.user.email_verified = false;
    expect(aiHeld(member)).toBe(true);  // role is not part of the rule
    const verifiedMember = makeMe({}, "member");
    expect(aiHeld(verifiedMember)).toBe(false);
    const off = unverified(); off.user.email_verification_required = false;
    expect(aiHeld(off)).toBe(false);
  });

  it("pack page: shows the banner and hint and disables the AI buttons", async () => {
    at(`/pack?id=${PID}`);
    const m = serve(packTable("review"));
    render(<PackPage me={unverified()} />);
    expect(await screen.findByText(/Please confirm your email address/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Send it again" })).toBeTruthy();
    expect(screen.getByTestId("ai-hint").textContent).toBe("Verify your email to use AI drafting.");
    await waitFor(() => expect(disabled("Find the requirements")).toBe(true));
    fireEvent.click(screen.getByRole("button", { name: "Find the requirements" }));
    expect(calls(m, `POST /api/packs/${PID}/extract`)).toBe(0);
  });

  it("pack page: disables draft and check too, and the banner's resend works", async () => {
    at(`/pack?id=${PID}`);
    const m = serve(packTable("drafting", { "POST /api/auth/verify-email/resend": { status: "sent" } }));
    render(<PackPage me={unverified()} />);
    await screen.findByText(/Please confirm your email address/);
    expect(disabled("Draft the answers")).toBe(true);
    expect(disabled("Check the claims")).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Send it again" }));
    await waitFor(() => expect(calls(m, "POST /api/auth/verify-email/resend")).toBe(1));
  });

  it("pack page: a verified user sees no banner, no hint and enabled buttons", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("review"));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(disabled("Find the requirements")).toBe(false));
    expect(screen.queryByText(/Please confirm your email address/)).toBeNull();
    expect(screen.queryByTestId("ai-hint")).toBeNull();
  });

  it("evidence page: shows the banner for an unverified user and not for a verified one", async () => {
    at("/evidence");
    serve({ "GET /api/evidence/documents": { documents: [] } });
    const { unmount } = render(<EvidencePage me={unverified()} />);
    expect(await screen.findByText(/Please confirm your email address/)).toBeTruthy();
    unmount();
    render(<EvidencePage me={makeMe()} />);
    await screen.findByText("Nothing here yet.");
    expect(screen.queryByText(/Please confirm your email address/)).toBeNull();
  });

  it("draft page: banner, hint and disabled Redraft and Check for an unverified user", async () => {
    at(`/draft?id=${RID}`);
    serve(draftTable());
    render(<DraftPage me={unverified()} />);
    expect(await screen.findByText(/Please confirm your email address/)).toBeTruthy();
    await waitFor(() => expect(disabled("Redraft")).toBe(true));
    expect(disabled("Check the claims")).toBe(true);
    expect(screen.getByTestId("ai-hint")).toBeTruthy();
  });

  it("403 email_not_verified becomes a plain-English message on the pack page", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("review", { [`POST /api/packs/${PID}/extract`]: () => reply(403, { error: "email_not_verified", message: "Confirm your email address to use the AI during your free trial." }) }));
    render(<PackPage me={makeMe()} />);  // e.g. the page's copy of /me is stale
    fireEvent.click(await screen.findByRole("button", { name: "Find the requirements" }));
    expect(await screen.findByText(/Verify your email to use AI drafting/)).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/403|email_not_verified/);
  });

  it("429 shows the per-minute message on the pack page and the draft page", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting", { [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "drafting" }), tasks: [{ id: "d1", kind: "draft", status: "done", error_code: null, attempts: 1 }] },
      [`POST /api/packs/${PID}/check`]: () => reply(429, { error: "rate_limited", message: "Too many attempts. Please wait a moment and try again." }) }));
    const { unmount } = render(<PackPage me={makeMe()} />);
    fireEvent.click(await screen.findByRole("button", { name: "Check the claims" }));
    expect(await screen.findByText("Too many AI requests in the last minute, try again shortly.")).toBeTruthy();
    unmount();
    at(`/draft?id=${RID}`);
    serve(draftTable({ [`POST /api/requirements/${RID}/redraft`]: () => reply(429, { error: "rate_limited", message: "x" }) }));
    render(<DraftPage me={makeMe()} />);
    fireEvent.click(await screen.findByRole("button", { name: "Redraft" }));
    expect(await screen.findByText("Too many AI requests in the last minute, try again shortly.")).toBeTruthy();
  });

  const draftTask = (status: string) => ({ id: "d1", kind: "draft", status, error_code: status === "failed" ? "internal" : null, attempts: 1 });
  const stat = (st: string, tasks: unknown[]) => ({ [`GET /api/packs/${PID}/status`]: { pack: pack({ status: st }), tasks } });

  it("T-443 F-7: the next steps are numbered 1, 2, 3 in order", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting", stat("drafting", [draftTask("done")])));
    render(<PackPage me={makeMe()} />);
    const list = await screen.findByRole("list", { name: "Steps, in order" });
    const items = Array.from(list.querySelectorAll("li")).map((li) => li.textContent);
    expect(items).toEqual(["1.Draft the answers", "2.Check the claims", "3.Coverage and sign-off"]);
  });

  it("T-443 F-7: Check the claims waits, with a visible reason, only while a draft task runs", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting", stat("drafting", [draftTask("running")])));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(screen.getByTestId("check-hint").textContent).toMatch(/still running/));
    const check = screen.getByRole("button", { name: "Check the claims" });
    expect((check as HTMLButtonElement).disabled).toBe(true);
    expect(check.getAttribute("aria-describedby")).toBe(screen.getByTestId("check-hint").id);
  });

  it.each([["no draft task at all", []], ["the latest draft task failed", [draftTask("failed")]], ["the latest draft task is done", [draftTask("done")]]])(
    "T-443 C-1: Check the claims is enabled with no reason when %s", async (_n, tasks) => {
      at(`/pack?id=${PID}`);
      serve(packTable("drafting", stat("drafting", tasks as unknown[])));
      render(<PackPage me={makeMe()} />);
      await waitFor(() => expect(disabled("Check the claims")).toBe(false));
      expect(screen.queryByTestId("check-hint")).toBeNull();
    });

  it("T-447 S2: Check the claims waits, with a visible reason, while a confirmed question has no draft", async () => {
    at(`/pack?id=${PID}`);
    const q = (id: string, drafted: boolean) => req({ id, kind: "question", status: "confirmed", drafted } as never);
    serve(packTable("drafting", { ...stat("drafting", [draftTask("done")]),
      [`GET /api/packs/${PID}/requirements`]: { requirements: [q("a", true), q("b", false), q("c", false)] } }));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(screen.getByTestId("check-hint").textContent).toMatch(/2 confirmed questions have no draft yet/));
    const check = screen.getByRole("button", { name: "Check the claims" });
    expect((check as HTMLButtonElement).disabled).toBe(true);
    expect(check.getAttribute("aria-describedby")).toBe(screen.getByTestId("check-hint").id);
  });

  it("T-449: a draft task that is never seen busy still refreshes the drafted flags after the draft POST", async () => {
    at(`/pack?id=${PID}`);
    const q = (drafted: boolean) => req({ id: "a", kind: "question", status: "confirmed", drafted } as never);
    let posted = false;
    const m = serve(packTable("drafting", { ...stat("drafting", [draftTask("done")]),
      [`POST /api/packs/${PID}/draft`]: () => { posted = true; return reply(200, { status: "queued" }); },
      [`GET /api/packs/${PID}/requirements`]: () => reply(200, { requirements: [q(posted)] }) }));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(screen.getByTestId("check-hint").textContent).toMatch(/1 confirmed question has no draft yet/));
    fireEvent.click(screen.getByRole("button", { name: "Draft the answers" }));
    await waitFor(() => expect(calls(m, `POST /api/packs/${PID}/draft`)).toBe(1));
    await waitFor(() => expect(disabled("Check the claims")).toBe(false)); // status never showed a busy task
    expect(screen.queryByTestId("check-hint")).toBeNull();
  });

  it("T-449 N2: a change of the latest task's id or status reloads the requirements with no POST; the same key does not", async () => {
    at(`/pack?id=${PID}`);
    let statusTask = draftTask("done"); // d1:done, never busy
    const q = req({ id: "a", kind: "question", status: "confirmed", drafted: true } as never);
    const m = serve(packTable("drafting", {
      [`GET /api/packs/${PID}/status`]: () => reply(200, { pack: pack({ status: "drafting" }), tasks: [statusTask] }),
      [`POST /api/packs/${PID}/check`]: () => reply(200, { status: "queued" }),
      [`GET /api/packs/${PID}/requirements`]: { requirements: [q] } }));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(calls(m, `GET /api/packs/${PID}/requirements`)).toBe(1));
    const click = async (n: number) => { fireEvent.click(screen.getByRole("button", { name: "Check the claims" })); await waitFor(() => expect(calls(m, `POST /api/packs/${PID}/check`)).toBe(n)); await new Promise((r) => setTimeout(r, 30)); };
    await click(1); // status refetched with the same key d1:done: no reload (act() reloads only after a draft POST)
    expect(calls(m, `GET /api/packs/${PID}/requirements`)).toBe(1);
    statusTask = { ...draftTask("done"), id: "d2" }; // a new task, never seen busy
    await click(2);
    await waitFor(() => expect(calls(m, `GET /api/packs/${PID}/requirements`)).toBe(2));
  });

  it("T-447 S2: undraftedCount counts only confirmed questions that are explicitly undrafted", () => {
    const r = (o: object) => req(o as never);
    expect(undraftedCount(undefined)).toBe(0);
    expect(undraftedCount([r({ kind: "question", status: "confirmed", drafted: false }), r({ kind: "question", status: "proposed", drafted: false }),
      r({ kind: "pass_fail", status: "confirmed", drafted: false }), r({ kind: "question", status: "confirmed", drafted: true }),
      r({ kind: "question", status: "confirmed" })])).toBe(1);
  });

  it("T-447 S2: Check the claims is enabled when every confirmed question has a draft", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting", { ...stat("drafting", [draftTask("done")]),
      [`GET /api/packs/${PID}/requirements`]: { requirements: [req({ kind: "question", status: "confirmed", drafted: true } as never)] } }));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(disabled("Check the claims")).toBe(false));
    expect(screen.queryByTestId("check-hint")).toBeNull();
  });

  it("T-443 F-7: Check the claims is enabled, with no reason shown, once drafting is done or the pack is ready", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting", stat("drafting", [draftTask("done")])));
    const { unmount } = render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(disabled("Check the claims")).toBe(false));
    expect(screen.queryByTestId("check-hint")).toBeNull();
    unmount();
    serve(packTable("ready", stat("ready", [])));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(disabled("Check the claims")).toBe(false));
  });

  it("T-443 F-5: a 409 from the server (drafting not finished) is shown in plain words", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting", { ...stat("drafting", [draftTask("done")]),
      [`POST /api/packs/${PID}/check`]: () => reply(409, { error: "drafting_incomplete", message: "Drafting has not finished: draft the answers again first. 2 questions still have no draft." }) }));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(disabled("Check the claims")).toBe(false));
    fireEvent.click(screen.getByRole("button", { name: "Check the claims" }));
    expect(await screen.findByText(/Drafting has not finished: draft the answers again first/)).toBeTruthy();
  });

  it("pack page: the disabled AI buttons point at the hint with aria-describedby", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting"));
    render(<PackPage me={unverified()} />);
    const hint = await screen.findByTestId("ai-hint");
    expect(hint.id).toBeTruthy();
    for (const name of ["Draft the answers", "Check the claims"]) {
      expect(screen.getByRole("button", { name }).getAttribute("aria-describedby")).toBe(hint.id);
    }
  });

  it("T-445 F-3: while the AI hold and the wait-for-step-1 hint both show, the check button is described by both", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting", stat("drafting", [draftTask("running")])));
    render(<PackPage me={unverified()} />);
    const ai = await screen.findByTestId("ai-hint");
    const wait = await screen.findByTestId("check-hint");
    expect(screen.getByRole("button", { name: "Check the claims" }).getAttribute("aria-describedby")).toBe(`${ai.id} ${wait.id}`);
    expect(screen.getByRole("button", { name: "Draft the answers" }).getAttribute("aria-describedby")).toBe(ai.id);
  });

  it("T-445 F-3: checkDescribedBy names only the hints that are visible", () => {
    expect(checkDescribedBy(false, true)).toBeUndefined();
    expect(checkDescribedBy(true, true)).toBe("ai-hint");
    expect(checkDescribedBy(false, false)).toBe("check-hint");
    expect(checkDescribedBy(true, false)).toBe("ai-hint check-hint");
  });

  it("T-445 F-4: the steps list and the questions list keep list semantics (preflight removes list-style) and show written numbers", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting"));
    render(<PackPage me={makeMe()} />);
    const steps = await screen.findByRole("list", { name: "Steps, in order" });
    expect(steps.getAttribute("role")).toBe("list");
    expect(steps.textContent).toMatch(/1\..*2\..*3\./);
  });

  it("pack page: verified users get no aria-describedby on the AI buttons", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("drafting"));
    render(<PackPage me={makeMe()} />);
    await waitFor(() => expect(disabled("Draft the answers")).toBe(false));
    expect(screen.getByRole("button", { name: "Draft the answers" }).hasAttribute("aria-describedby")).toBe(false);
  });

  it.each(["checking", "signed", "exported"])("pack page: no hint in the %s state, where no AI button is shown", async (st) => {
    at(`/pack?id=${PID}`);
    serve(packTable(st));
    render(<PackPage me={unverified()} />);
    await screen.findByText(/Please confirm your email address/);
    await waitFor(() => expect(screen.getByRole("button", { name: "Send it again" })).toBeTruthy());
    expect(screen.queryByRole("button", { name: "Draft the answers" })).toBeNull();
    expect(screen.queryByTestId("ai-hint")).toBeNull();
  });

  it("draft page: Redraft and Check point at the hint", async () => {
    at(`/draft?id=${RID}`);
    serve(draftTable());
    render(<DraftPage me={unverified()} />);
    const hint = await screen.findByTestId("ai-hint");
    expect(screen.getByRole("button", { name: "Redraft" }).getAttribute("aria-describedby")).toBe(hint.id);
    expect(screen.getByRole("button", { name: "Check the claims" }).getAttribute("aria-describedby")).toBe(hint.id);
  });

  it("pack page: a member who is unverified is held too", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("review"));
    const m = makeMe({}, "member"); m.user.email_verified = false;
    render(<PackPage me={m} />);
    await waitFor(() => expect(disabled("Find the requirements")).toBe(true));
    expect(screen.getByTestId("ai-hint")).toBeTruthy();
  });

  it("pack page: a 403 email_not_verified asks the app to refetch /me", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable("review", { [`POST /api/packs/${PID}/extract`]: () => reply(403, { error: "email_not_verified", message: "x" }) }));
    const stale = vi.fn();
    render(<PackPage me={makeMe()} onMeStale={stale} />);
    fireEvent.click(await screen.findByRole("button", { name: "Find the requirements" }));
    await screen.findByText(/Verify your email to use AI drafting\./);
    expect(stale).toHaveBeenCalledTimes(1);
  });

  it("draft page: a 403 email_not_verified asks the app to refetch /me, a 429 does not", async () => {
    at(`/draft?id=${RID}`);
    serve(draftTable({ [`POST /api/requirements/${RID}/redraft`]: () => reply(403, { error: "email_not_verified", message: "x" }),
      [`POST /api/packs/${PID}/check`]: () => reply(429, { error: "rate_limited", message: "x" }) }));
    const stale = vi.fn();
    render(<DraftPage me={makeMe()} onMeStale={stale} />);
    fireEvent.click(await screen.findByRole("button", { name: "Check the claims" }));
    await screen.findByText(/Too many AI requests/);
    expect(stale).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Redraft" }));
    await waitFor(() => expect(stale).toHaveBeenCalledTimes(1));
  });

  it("copy: the 403 text no longer points at a banner that may not be on screen, and ends with full stops", () => {
    const t = aiErrorText(new ApiError(403, "email_not_verified", "x"));
    expect(t).toBe("Verify your email to use AI drafting. Check your inbox for the link we sent.");
    expect(t).not.toMatch(/top of the page/);
  });

  it("aiErrorText: maps 403/429, leaves 402 and other errors as the server said", () => {
    expect(aiErrorText(new ApiError(403, "email_not_verified", "x"))).toMatch(/^Verify your email to use AI drafting/);
    expect(aiErrorText(new ApiError(429, "rate_limited", "x"))).toBe("Too many AI requests in the last minute, try again shortly.");
    expect(aiErrorText(new ApiError(402, "plan_required", "Your trial or plan has ended."))).toBe("Your trial or plan has ended.");
    expect(aiErrorText(new ApiError(403, "forbidden", "Only the owner."))).toBe("Only the owner.");
    expect(aiErrorText(new Error("boom"))).toBe("Something went wrong. Please try again.");
  });
});

describe("re-check and redraft warn about attestations (T-314b S7)", () => {
  const A = (n: number, req = RID) => ({ id: `a${n}`, claim_id: `c${n}`, requirement_id: req, span: "s", note: "n", signer_email: "o@x.test", created_at: "2026-12-01T10:00:00Z" });
  const covWith = (atts: unknown[]) => ({ pack: pack({ status: "drafting" }), rows: [], attestable: [], attestations: atts, export: { allowed: false, reasons: [] }, statement: { version: "v1", text: "S" }, signoff: null, notice: "n" });
  const table = (atts: unknown[]) => ({
    [`GET /api/requirements/${RID}/draft`]: { requirement: req({ status: "confirmed" }), draft: { id: "dr", requirement_id: RID, version: 1, text: "Answer", word_count: 1, word_limit: 5,
      retrieved_ids: [], cited_ids: [], outside_ids: [], gap_count: 0, flags: [], author: "ai", status: "ok", model: "m", created_at: "x" }, versions: [] },
    [`GET /api/requirements/${RID}/claims`]: { draft_version: 1, checked: true, claims: [] },
    [`GET /api/packs/${PID}/coverage`]: covWith(atts),
    [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "drafting" }), tasks: [] },
    [`POST /api/packs/${PID}/check`]: {}, [`POST /api/requirements/${RID}/redraft`]: {} });
  const OTHER = "77777777-7777-4777-8777-777777777777";

  it("Check the claims does not prompt even with attestations (a re-check voids none)", async () => {
    at(`/draft?id=${RID}`);
    const m = serve(table([A(1), A(2, OTHER)]));
    const conf = vi.spyOn(window, "confirm").mockReturnValue(false);
    render(<DraftPage me={makeMe()} />);
    await waitFor(() => expect(calls(m, `GET /api/packs/${PID}/coverage`)).toBe(1));
    fireEvent.click(await screen.findByRole("button", { name: "Check the claims" }));
    await waitFor(() => expect(calls(m, `POST /api/packs/${PID}/check`)).toBe(1));
    expect(conf).not.toHaveBeenCalled();
    conf.mockRestore();
  });

  it("Redraft counts only this answer's attestations", async () => {
    at(`/draft?id=${RID}`);
    const m = serve(table([A(1), A(2, OTHER)]));
    const conf = vi.spyOn(window, "confirm").mockReturnValue(true);
    render(<DraftPage me={makeMe()} />);
    await waitFor(() => expect(calls(m, `GET /api/packs/${PID}/coverage`)).toBe(1));
    fireEvent.click(await screen.findByRole("button", { name: "Redraft" }));
    expect(conf.mock.calls[0][0]).toMatch(/^1 attestation will need redoing after this redraft\./);
    await waitFor(() => expect(calls(m, `POST /api/requirements/${RID}/redraft`)).toBe(1));
    conf.mockRestore();
  });

  it("the draft page claims table isolates span and reason with <bdi> (T-314b S3)", async () => {
    at(`/draft?id=${RID}`);
    const rlo = "We hold \u202eISO 9001\u202c certification.";
    const t = table([]) as Record<string, Record<string, unknown>>;
    t[`GET /api/requirements/${RID}/claims`] = { draft_version: 1, checked: true, claims: [{ seq: 1, span: rlo, verdict: "supported", cited_ids: [1], evidence_quote: "q", reason: "why \u202e" }] };
    serve(t);
    render(<DraftPage me={makeMe()} />);
    const tr = (await screen.findAllByText((_c, el) => el?.tagName === "BDI" && el.textContent === rlo))[0].closest("tr")!;
    expect(tr.querySelectorAll("bdi").length).toBe(2);
    expect(tr.querySelector("td bdi")!.textContent).toBe(rlo);
  });

  it("no prompt when there are no attestations", async () => {
    at(`/draft?id=${RID}`);
    const m = serve(table([]));
    const conf = vi.spyOn(window, "confirm").mockReturnValue(false);
    render(<DraftPage me={makeMe()} />);
    await waitFor(() => expect(calls(m, `GET /api/packs/${PID}/coverage`)).toBe(1));
    fireEvent.click(await screen.findByRole("button", { name: "Check the claims" }));
    await waitFor(() => expect(calls(m, `POST /api/packs/${PID}/check`)).toBe(1));
    expect(conf).not.toHaveBeenCalled();
    conf.mockRestore();
  });
});

describe("attestation of unsupported claims (T-312 slice 2)", () => {
  const CID = "33333333-3333-4333-8333-333333333333";
  const AID = "44444444-4444-4444-8444-444444444444";
  const row = { requirement_id: RID, seq: 1, ref: "Q1", kind: "question", text: "Quality", answered: true, words: 120, word_limit: 300, within_limit: true, gaps: 0, checked: true, claims: { unsupported: 1 }, covered: true };
  const item = (over = {}) => ({ claim_id: CID, requirement_id: RID, ref: "Q1", seq: 1, span: "We employ 40 staff.", draft_text_sha256: "a".repeat(64), attestation_id: null, ...over });
  const att = (over = {}) => ({ id: AID, claim_id: CID, requirement_id: RID, span: "We employ 40 staff.", note: "Payroll export Nov 2026", signer_email: "owner@acme.test", created_at: "2026-12-01T10:00:00Z", ...over });
  const cov = (over = {}) => ({ pack: pack({ status: "drafting" }), rows: [row], attestable: [item()], attestations: [], attestation_enabled: true,
    export: { allowed: false, reasons: ["claims_blocked: 1 claim"] }, statement: { version: "v1", text: "Statement." }, signoff: null, notice: "Checklist.", ...over });
  const tbl = (c: Record<string, unknown>, extra: Record<string, Handler | Record<string, unknown>> = {}) =>
    ({ [`GET /api/packs/${PID}/coverage`]: c, [`GET /api/packs/${PID}/status`]: { pack: pack(), tasks: [] }, ...extra });
  const ATT = `POST /api/packs/${PID}/claims/${CID}/attest`;
  const open = async () => { fireEvent.click(await screen.findByRole("button", { name: "Attest" })); return screen.findByLabelText("Where does this fact come from?"); };

  it("owner opens the form, a short note is refused on the client without a call", async () => {
    at(`/coverage?id=${PID}`);
    const m = serve(tbl(cov()));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    fireEvent.change(await open(), { target: { value: "too short" } });
    fireEvent.click(screen.getByRole("button", { name: "Attest this sentence" }));
    expect(await screen.findByText(/in 12 to 500 characters/, { selector: '[role="alert"], [role="alert"] *' })).toBeTruthy();
    expect(calls(m, ATT)).toBe(0);
  });

  it("submits the trimmed note with the text hash and reloads to show the attestation with a Withdraw button", async () => {
    at(`/coverage?id=${PID}`);
    let done = false;
    let body: Record<string, string> = {};
    serve({ [`GET /api/packs/${PID}/coverage`]: () => reply(200, done ? cov({ attestable: [item({ attestation_id: AID })], attestations: [att()] }) : cov()),
      [`GET /api/packs/${PID}/status`]: { pack: pack(), tasks: [] },
      [ATT]: (init) => { body = JSON.parse(init.body as string); done = true; return reply(201, { id: AID }); } });
    render(<CoveragePage me={makeMe({}, "owner")} />);
    fireEvent.change(await open(), { target: { value: "  Payroll export Nov 2026  " } });
    fireEvent.click(screen.getByRole("button", { name: "Attest this sentence" }));
    expect(await screen.findByTestId("att-note")).toBeTruthy();
    expect(body).toEqual({ note: "Payroll export Nov 2026", draft_text_sha256: "a".repeat(64) });
    expect(screen.getByTestId("att-signer").textContent).toBe("owner@acme.test");
    expect(screen.getByRole("button", { name: "Withdraw" })).toBeTruthy();
    expect(screen.queryByTestId("att-previous")).toBeNull();
  });
  it("T-474: sends the note without variation selectors, so selector padding never reaches the server's raw 2000-char cap", async () => {
    at(`/coverage?id=${PID}`);
    let body: Record<string, string> = {};
    const m = serve({ [`GET /api/packs/${PID}/coverage`]: () => reply(200, cov()),
      [`GET /api/packs/${PID}/status`]: { pack: pack(), tasks: [] },
      [ATT]: (init) => { body = JSON.parse(init.body as string); return reply(201, { id: AID }); } });
    render(<CoveragePage me={makeMe({}, "owner")} />);
    const visible = "Payroll export Nov 2026 " + "x".repeat(466);   // 490 visible characters
    const padded = " " + [...visible].map((c, i) => (i < 160 ? c + "\ufe0f".repeat(10) : c)).join("") + "\u{e0100} ";   // > 1600 selectors
    expect(padded.length).toBeGreaterThan(2000);
    fireEvent.change(await open(), { target: { value: padded } });
    fireEvent.click(screen.getByRole("button", { name: "Attest this sentence" }));
    await waitFor(() => expect(calls(m, ATT)).toBe(1));
    expect(body.note).toBe(visible);
    expect(body.note.length).toBeLessThanOrEqual(2000);
  });

  it.each([[422, "invalid_note", "Say where the fact comes from, server text."], [409, "claim_not_attestable", "That sentence can no longer be attested."],
    [404, "not_found", "That claim doesn't exist."], [403, "forbidden", "Only the account owner can do that."]])("shows a %i from the server clearly", async (status, error, message) => {
    at(`/coverage?id=${PID}`);
    const m = serve(tbl(cov(), { [ATT]: () => reply(status, { error, message }) }));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    fireEvent.change(await open(), { target: { value: "Payroll export Nov 2026" } });
    fireEvent.click(screen.getByRole("button", { name: "Attest this sentence" }));
    const text = status === 403 ? /Only the account owner can attest/ : new RegExp(message.slice(0, 20));
    expect(await screen.findByText(text)).toBeTruthy();
    if (status === 404 || status === 409) await waitFor(() => expect(calls(m, `GET /api/packs/${PID}/coverage`)).toBe(2)); // reloaded
  });

  it("a member sees attestations read-only: no Attest, no Withdraw", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({ attestable: [item({ attestation_id: AID }), item({ claim_id: "55555555-5555-4555-8555-555555555555" })], attestations: [att()] })));
    render(<CoveragePage me={makeMe({}, "member")} />);
    expect(await screen.findByTestId("att-note")).toBeTruthy();
    expect(screen.getByTestId("owner-only-attest")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Attest" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Withdraw" })).toBeNull();
  });

  it("an attestation already there on load carries the previously-attested hint", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({ attestable: [item({ attestation_id: AID })], attestations: [att()] })));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    expect(await screen.findByTestId("att-previous")).toBeTruthy();
  });

  it("withdraw asks first, calls DELETE and reloads", async () => {
    at(`/coverage?id=${PID}`);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    let gone = false;
    const m = serve({ [`GET /api/packs/${PID}/coverage`]: () => reply(200, gone ? cov() : cov({ attestable: [item({ attestation_id: AID })], attestations: [att()] })),
      [`GET /api/packs/${PID}/status`]: { pack: pack(), tasks: [] },
      [`DELETE /api/packs/${PID}/attestations/${AID}`]: () => { gone = true; return reply(200, {}); } });
    render(<CoveragePage me={makeMe({}, "owner")} />);
    fireEvent.click(await screen.findByRole("button", { name: "Withdraw" }));
    expect(await screen.findByRole("button", { name: "Attest" })).toBeTruthy();
    expect(calls(m, `DELETE /api/packs/${PID}/attestations/${AID}`)).toBe(1);
  });

  it("isolates the claim span with <bdi> so a bidi override cannot reorder the rest of the line (T-314 Sec N1)", async () => {
    at(`/coverage?id=${PID}`);
    const rlo = "We hold \u202eISO 9001\u202c certification.";
    serve(tbl(cov({ attestable: [item({ span: rlo, attestation_id: AID })], attestations: [att({ span: rlo })] })));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    const spans = await screen.findAllByTestId("att-span");
    expect(spans.length).toBeGreaterThan(0);
    for (const el of spans) { expect(el.tagName).toBe("BDI"); expect(el.textContent).toBe(rlo); }
  });

  it("isolates the span in the opinion list with <bdi> (T-314b S3)", async () => {
    at(`/coverage?id=${PID}`);
    const rlo = "We are \u202ethe best\u202c firm.";
    serve(tbl(cov({ attestable: [], opinions: [{ requirement_id: RID, ref: "Q1", seq: 1, span: rlo, reason: "opinion" }] })));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    const li = (await screen.findByTestId("opinion-list")).querySelector("li")!;
    const el = li.querySelector("bdi");
    expect(el).not.toBeNull();
    expect(el!.textContent).toBe(rlo);
  });

  it.each(["draft_changed", "draft_not_latest"])("a 409 %s keeps a card-level message after the reload drops the claim (T-314b R-S1)", async (code) => {
    at(`/coverage?id=${PID}`);
    let gone = false;
    const m = serve({ [`GET /api/packs/${PID}/coverage`]: () => reply(200, gone ? cov({ attestable: [item({ claim_id: "99999999-9999-4999-8999-999999999999" })] }) : cov()),
      [`GET /api/packs/${PID}/status`]: { pack: pack(), tasks: [] },
      [ATT]: () => { gone = true; return reply(409, { error: code, message: "server text" }); } });
    render(<CoveragePage me={makeMe({}, "owner")} />);
    fireEvent.change(await open(), { target: { value: "Payroll export Nov 2026" } });
    fireEvent.click(screen.getByRole("button", { name: "Attest this sentence" }));
    const card = await screen.findByTestId("attest-card-error");
    expect(card.textContent).toContain(ATTEST_DRAFT_CHANGED);
    await waitFor(() => expect(calls(m, `GET /api/packs/${PID}/coverage`)).toBe(2));
    expect(screen.queryByTestId(`attestable-${CID}`)).toBeNull(); // the claim the error was about is gone
    expect(screen.getByTestId("attest-card-error")).toBeTruthy(); // the message is still there
  });

  it("a 404 keeps a card-level message even when the reload leaves nothing to list (T-314b R-S1)", async () => {
    at(`/coverage?id=${PID}`);
    let gone = false;
    serve({ [`GET /api/packs/${PID}/coverage`]: () => reply(200, gone ? cov({ attestable: [], attestations: [] }) : cov()),
      [`GET /api/packs/${PID}/status`]: { pack: pack(), tasks: [] },
      [ATT]: () => { gone = true; return reply(404, { error: "not_found", message: "That claim doesn't exist." }); } });
    render(<CoveragePage me={makeMe({}, "owner")} />);
    fireEvent.change(await open(), { target: { value: "Payroll export Nov 2026" } });
    fireEvent.click(screen.getByRole("button", { name: "Attest this sentence" }));
    expect((await screen.findByTestId("attest-card-error")).textContent).toMatch(/That claim doesn't exist\. The list below is up to date\./);
    await waitFor(() => expect(screen.queryByTestId(`attestable-${CID}`)).toBeNull());
    expect(screen.getByTestId("attest-card-error")).toBeTruthy();
  });

  it("warning names the account email, and the earlier-attested hint does not say it 'counts again' (T-314 Sec N2, S2)", () => {
    expect(ATTEST_WARNING).toMatch(/account email/);
    expect(ATTEST_WARNING).toMatch(/redrafting the answer cancels/);
    expect(ATTEST_WARNING).not.toMatch(/running the check/);
    expect(PREVIOUSLY_ATTESTED).toMatch(/Check the note still holds/);
    expect(ATTEST_WARNING).not.toMatch(/Your name/);
    expect(PREVIOUSLY_ATTESTED).not.toMatch(/counts again/);
  });

  it("renders note, claim span and signer strictly as text", async () => {
    at(`/coverage?id=${PID}`);
    const evil = '<img src=x onerror=alert(1)><b>bold</b>';
    serve(tbl(cov({ attestable: [item({ span: evil, attestation_id: AID })], attestations: [att({ note: evil + " note", signer_email: evil, span: evil })] })));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    expect((await screen.findByTestId("att-note")).textContent).toBe(evil + " note");
    expect(screen.getByTestId("att-span").textContent).toBe(evil);
    expect(screen.getByTestId("att-signer").textContent).toBe(evil);
    expect(document.querySelector("img")).toBeNull();
    expect(document.querySelector("b")).toBeNull();
  });

  it("shows nothing when there is nothing to attest", async () => {
    at(`/coverage?id=${PID}`);
    serve(tbl(cov({ attestable: [], attestations: [] })));
    render(<CoveragePage me={makeMe({}, "owner")} />);
    await screen.findByText("Checklist.");
    expect(screen.queryByText("Sentences the check could not support")).toBeNull();
  });
});

describe("first-run empty states (T-383)", () => {
  it("empty Packs page gives a first task and links to the sample-data start", async () => {
    serve({ "GET /api/packs": { packs: [] } });
    render(<PacksPage />);
    const box = await screen.findByTestId("packs-empty");
    expect(within(box).getByRole("heading", { name: "Your first task" })).toBeTruthy();
    expect(box.querySelectorAll("ol > li").length).toBe(2);
    expect(box.textContent).toMatch(/Upload a tender document/);
    expect(box.textContent).toContain("Try with sample data");
    expect(box.textContent).toMatch(/account owner/);
    expect(within(box).getAllByRole("link", { name: /Evidence library/ })[0].getAttribute("href")).toBe("/evidence");
  });

  it("empty evidence library says what to upload and why", async () => {
    serve({ "GET /api/evidence/documents": { documents: [] } });
    render(<EvidencePage me={makeMe()} />);
    const box = await screen.findByTestId("evidence-empty");
    expect(box.textContent).toMatch(/policies, case studies, accreditations/);
    expect(box.textContent).toMatch(/NEEDS FIRM INPUT/);
    expect(screen.getByRole("button", { name: "Try with sample data" })).toBeTruthy();
  });

  it("empty checklist explains how to get one", async () => {
    at(`/checklist?id=${PID}`);
    serve({ [`GET /api/packs/${PID}/requirements`]: { requirements: [] }, [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "uploaded" }), tasks: [] }, [`GET /api/packs/${PID}`]: pack() });
    render(<ChecklistPage />);
    const box = await screen.findByTestId("checklist-empty");
    expect(box.textContent).toMatch(/Find the requirements/);
  });

  const covBase = { pack: pack({ status: "ready" }), export: { allowed: false, reasons: [] }, statement: { version: "v1", text: "x" }, signoff: null, notice: "n" };
  const covTable = (rows: unknown[]) => ({ [`GET /api/packs/${PID}/coverage`]: { ...covBase, rows }, [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "ready" }), tasks: [] } });

  it("coverage with no rows and with no drafts shows the matching empty message", async () => {
    at(`/coverage?id=${PID}`);
    serve(covTable([]));
    const first = render(<CoveragePage me={makeMe()} />);
    expect(await screen.findByTestId("coverage-empty-checklist")).toBeTruthy();
    first.unmount();
    const row = { requirement_id: RID, seq: 1, ref: "Q1", kind: "question", text: "Quality", answered: false, words: null, word_limit: 300, within_limit: null, gaps: 0, checked: false, claims: {}, covered: false };
    serve(covTable([row]));
    render(<CoveragePage me={makeMe()} />);
    const msg = await screen.findByTestId("coverage-empty-drafts");
    expect(msg.textContent).toMatch(/Draft the answers/);
    expect(screen.queryByTestId("coverage-empty-checklist")).toBeNull();
  });

  it("no empty message once an answer exists", async () => {
    at(`/coverage?id=${PID}`);
    const row = { requirement_id: RID, seq: 1, ref: "Q1", kind: "question", text: "Quality", answered: true, words: 100, word_limit: 300, within_limit: true, gaps: 0, checked: true, claims: { supported: 1 }, covered: true };
    serve(covTable([row]));
    render(<CoveragePage me={makeMe()} />);
    await screen.findByTestId("cov-1");
    expect(screen.queryByTestId("coverage-empty-drafts")).toBeNull();
  });
});

describe("T-393 sample data on the empty Packs page and the draft model label", () => {
  it("empty Packs page offers Try with sample data to an owner, calls the endpoint and opens the pack", async () => {
    const m = serve({ "GET /api/packs": { packs: [] }, "POST /api/sample-data": () => reply(201, { pack_id: PID }) });
    render(<PacksPage me={makeMe()} />);
    fireEvent.click(await screen.findByRole("button", { name: "Try with sample data" }));
    await waitFor(() => expect(window.location.pathname + window.location.search).toBe(`/pack?id=${PID}`));
    expect(calls(m, "POST /api/sample-data")).toBe(1);
  });

  it("shows the server's message when the empty Packs page sample load is refused", async () => {
    serve({ "GET /api/packs": { packs: [] }, "POST /api/sample-data": () => reply(409, { error: "sample_data_exists", message: "Your evidence library already has documents, so sample data was not loaded." }) });
    render(<PacksPage me={makeMe()} />);
    fireEvent.click(await screen.findByRole("button", { name: "Try with sample data" }));
    expect(await screen.findByText(/already has documents/)).toBeTruthy();
  });

  it("hides the sample button on the Packs page from a non-owner and when packs exist", async () => {
    const member = makeMe(); member.user.role = "member";
    serve({ "GET /api/packs": { packs: [] } });
    const { unmount } = render(<PacksPage me={member} />);
    await screen.findByTestId("packs-empty");
    expect(screen.queryByRole("button", { name: "Try with sample data" })).toBeNull();
    unmount();
    serve({ "GET /api/packs": { packs: [pack()] } });
    render(<PacksPage me={makeMe()} />);
    await screen.findByRole("link", { name: "Cleaning tender" });
    expect(screen.queryByRole("button", { name: "Try with sample data" })).toBeNull();
  });

  it("draftModelLabel is honest about scripted, offline and live drafts and says nothing for a human edit", () => {
    expect(draftModelLabel({ author: "ai", model: "scripted-demo (offline, not a live AI run)" })).toBe("Recorded sample draft: written by an offline scripted stand-in, not by live AI.");
    expect(draftModelLabel({ author: "ai", model: "fake" })).toBe("Offline stand-in draft: not written by live AI.");
    expect(draftModelLabel({ author: "ai", model: "gpt-5-mini" })).toBe("Drafted by model: gpt-5-mini.");
    expect(draftModelLabel({ author: "user", model: "gpt-5-mini" })).toBeNull();
    expect(draftModelLabel({ author: "ai", model: null })).toBeNull();
  });

  it("renders the model label on the Draft page", async () => {
    at(`/draft?id=${RID}`);
    const d = { id: "dr", requirement_id: RID, version: 1, text: "We hold ISO 9001 [E-4].", word_count: 5, word_limit: 300, retrieved_ids: [4], cited_ids: [4],
      outside_ids: [], gap_count: 0, flags: [], author: "ai", status: "checked_ok", model: "scripted-demo (offline, not a live AI run)", created_at: "x" };
    serve({ [`GET /api/requirements/${RID}/draft`]: { requirement: req({ status: "confirmed" }), draft: d, versions: [{ version: 1, author: "ai", word_count: 5 }] },
      [`GET /api/requirements/${RID}/claims`]: { draft_version: 1, checked: true, claims: [] },
      "GET /api/evidence/passages?ids=4": { passages: [] },
      [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "drafting", sample: true }), tasks: [] } });
    render(<DraftPage />);
    const label = await screen.findByTestId("draft-model");
    expect(label.textContent).toMatch(/Recorded sample draft/);
    expect(label.textContent).toMatch(/not by live AI/);
  });
});

describe("attestNoteProblem T-472 mirror", () => {
  const bad = [
    [..."abcdef"].map((c) => c + "\u034f").join(""),
    [..."abcdef"].map((c) => c + "\ufe0f".repeat(40)).join(""),   // T-473: selector padding counts zero
    "\ufe0f".repeat(30),
    [..."abcdef"].map((c) => c + "\u{e0100}".repeat(40)).join(""),
    [..."abcdef"].map((c) => c + "\u180b").join(""),
    [..."abcdef"].map((c) => c + "\u17b4").join(""),
    "abcdefghijkl" + "\u0301".repeat(488),
    "Payroll export Nov 2026" + "\u0301".repeat(4),
  ];
  it.each(bad.map((b, i) => [i, b]))("refuses attack string %s", (_i, note) => {
    expect(attestNoteProblem(note as string)).toBe(ATTEST_NOTE_HELP);
  });
  it.each(["Café résumé Nov 2026", "Payroll export Nov 2026", "บัญชีเงินเดือน", "वेतन निर्यात नवंबर", "abcdefghije\u0323\u0302\u0301"])(
    "accepts %s", (note) => { expect(attestNoteProblem(note)).toBeNull(); });
});

describe("attestNoteProblem T-473 variation selectors", () => {
  it("T-474: cleanAttestNote removes selectors then trims, and the check uses the same string", () => {
    expect(cleanAttestNote(" \ufe0f Payroll export Nov 2026 \u2705\ufe0f \u{e0100}")).toBe("Payroll export Nov 2026 \u2705");
    expect(cleanAttestNote("\u7530\u{e0100}\u4e2d")).toBe("\u7530\u4e2d");
  });
  it("accepts emoji + VS16 and an IVS name", () => {
    expect(attestNoteProblem("Payroll export Nov 2026 \u2705\ufe0f")).toBeNull();
    expect(attestNoteProblem("\u7530\u{e0100}\u4e2d\u592a\u90ce payroll export")).toBeNull();
  });
  it("refuses the Hangul filler padding the server refuses", () => {
    expect(attestNoteProblem("\u3164".repeat(12) + "abc")).toBe(ATTEST_NOTE_HELP);
  });
  it("mentions hidden characters in the help text", () => {
    expect(ATTEST_NOTE_HELP).toMatch(/no hidden characters/);
  });
});
