// T-443 F-9: flag-first review with one-click fixes.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { reply, stubFetch } from "../test-utils";
import { attestedCounts, blockingCount, DraftPage, flaggedRows, locateSentence, nextToReview, PackPage, removeSentence, replaceSentence, sentenceAround } from "./tender";

const PID = "11111111-1111-4111-8111-111111111111";
const RID = "22222222-2222-4222-8222-222222222222";
const R2 = "33333333-3333-4333-8333-333333333333";
const R3 = "44444444-4444-4444-8444-444444444444";
const at = (url: string) => window.history.replaceState({}, "", url);
afterEach(() => { vi.useRealTimers(); });

describe("sentenceAround / removeSentence / replaceSentence", () => {
  const t = "We hold ISO 9001 [E-4]. We cleaned 500 schools. Our staff are vetted [E-2].";
  it("removes a sentence at the start", () => {
    expect(removeSentence(t, "We hold ISO 9001")).toBe("We cleaned 500 schools. Our staff are vetted [E-2].");
  });
  it("removes a sentence in the middle", () => {
    expect(removeSentence(t, "500 schools")).toBe("We hold ISO 9001 [E-4]. Our staff are vetted [E-2].");
  });
  it("removes a sentence at the end, with its citation marker", () => {
    expect(removeSentence(t, "Our staff are vetted")).toBe("We hold ISO 9001 [E-4]. We cleaned 500 schools.");
  });
  it("takes the citation markers that follow the full stop", () => {
    expect(removeSentence("First one. Second one. [E-3] Third one.", "Second one.")).toBe("First one. Third one.");
    expect(removeSentence("First one. Second one. [E-3, E-4] Third one.", "Second")).toBe("First one. Third one.");
  });
  it("keeps the marker that sits before the full stop inside the sentence", () => {
    expect(sentenceAround("A b c [E-1]. D e.", "b c")).toEqual({ start: 0, end: 12 });
  });
  it("only touches the paragraph that holds the sentence", () => {
    const p = "Para one is fine. Keep it.\n\nPara two is bad. Para two ok.\n\nPara three.";
    expect(removeSentence(p, "is bad")).toBe("Para one is fine. Keep it.\n\nPara two ok.\n\nPara three.");
  });
  it("removes a whole paragraph without leaving a blank gap", () => {
    expect(removeSentence("One.\n\nBad sentence.\n\nThree.", "Bad sentence")).toBe("One.\n\nThree.");
    expect(removeSentence("Bad sentence.\n\nTwo.", "Bad")).toBe("Two.");
    expect(removeSentence("One.\n\nBad sentence.", "Bad")).toBe("One.");
  });
  it("a newline ends a sentence even without a full stop (bullet lists)", () => {
    expect(removeSentence("- first item\n- bad item\n- last item", "bad")).toBe("- first item\n- last item");
  });
  it("returns the empty string when the span is the whole text", () => {
    const whole = "We cleaned 500 schools.";
    expect(removeSentence(whole, whole)).toBe("");
    expect(sentenceAround(whole, whole)).toEqual({ start: 0, end: whole.length });
  });
  it("returns null when the span is not in the text or is empty", () => {
    expect(removeSentence(t, "never said this")).toBeNull();
    expect(sentenceAround(t, "")).toBeNull();
    expect(replaceSentence(t, "never said this", "x")).toBeNull();
  });
  it("does not split at common abbreviations or decimals", () => {
    expect(removeSentence("We work with e.g. schools and Ltd. firms. Bad claim here. Last.", "Bad claim")).toBe("We work with e.g. schools and Ltd. firms. Last.");
    expect(removeSentence("Rated 4.5 stars by Dr. Smith. Bad one. End.", "Bad one")).toBe("Rated 4.5 stars by Dr. Smith. End.");
    expect(removeSentence("Founded by J. Smith in 1999, we grow. Bad one.", "Bad one")).toBe("Founded by J. Smith in 1999, we grow.");
  });
  it("B1: a label or a sentence-final abbreviation ends the sentence (reviewer's probe table)", () => {
    expect(removeSentence("See Appendix A. We hold ISO 9001 [E-1]. Staff are vetted [E-2].", "ISO 9001")).toBe("See Appendix A. Staff are vetted [E-2].");
    expect(removeSentence("We serve Plan B. Our 40 staff [E-2] help. End.", "40 staff")).toBe("We serve Plan B. End.");
    expect(removeSentence("We respond within 30 min. We have 40 staff [E-3]. Founded 2010 [E-1].", "within 30 min")).toBe("We have 40 staff [E-3]. Founded 2010 [E-1].");
    expect(removeSentence("We answered no. We have 40 staff [E-3].", "answered no")).toBe("We have 40 staff [E-3].");
    expect(removeSentence("Up to 5 max. We have 40 staff [E-3].", "Up to 5 max")).toBe("We have 40 staff [E-3].");
    expect(removeSentence("Lot C. Bad one here. Ok.", "Bad one")).toBe("Lot C. Ok.");
    expect(removeSentence("Part of Acme Ltd. We hold ISO 9001 [E-1].", "ISO 9001")).toBe("Part of Acme Ltd.");
  });
  it("B1: a soft abbreviation followed by a lower-case word or number is still not a sentence end", () => {
    expect(removeSentence("See no. 5 for details. Bad one. End.", "Bad one")).toBe("See no. 5 for details. End.");
    expect(removeSentence("Our staff, eg. cleaners etc. and drivers, are vetted. Bad one.", "Bad one")).toBe("Our staff, eg. cleaners etc. and drivers, are vetted.");
  });
  it("T-450: a label after another capitalised word is flagged as doubtful, not split or merged silently", () => {
    for (const t of ["Region B. Our 40 staff [E-2] help. End.", "We cover Sector E. Our 40 staff help.", "Zone 3 B. Our 40 staff help.", "Smith, J. Brown has 40 staff."]) {
      expect(locateSentence(t, "40 staff")?.doubt).toBe(true);
    }
    // a label word from the list is a sure stop; so is an initial after a lower-case word
    expect(locateSentence("See Appendix A. Our 40 staff help.", "40 staff")).toMatchObject({ doubt: false });
    expect(locateSentence("Founded by J. Smith in 1999. We hold ISO 9001.", "ISO 9001")).toMatchObject({ doubt: false });
    // the reviewer's probe table and abbreviations: never doubtful
    for (const [t, sp] of [["Founded in 2010 by J. Smith, we grow. Bad one.", "Bad one"], ["Acme Ltd. is based in Leeds. Bad one.", "Bad one"], ["Cost approx. 2m. Bad one.", "Bad one"], ["No. 5 depot is ours. Bad one.", "Bad one"], ["We answered no. We have 40 staff.", "40 staff"], ["Plan B. Our 40 staff help.", "40 staff"]] as const) {
      expect(locateSentence(t, sp)?.doubt).toBe(false);
    }
  });
  it("T-450 B1: a whole-sentence span that starts right after an initial or label is classified against the full text", () => {
    expect(locateSentence("Contact John J. Smith who has 20 years. End.", "Smith who has 20 years.")?.doubt).toBe(true);
    expect(locateSentence("Contact Smith, J. Brown has 40 staff.", "Brown has 40 staff.")?.doubt).toBe(true);
    expect(locateSentence("We cover Region B. Our 40 staff [E-1] help.", "Our 40 staff [E-1] help.")?.doubt).toBe(true);
    expect(removeSentence("Contact John J. Smith who has 20 years. End.", "Smith who has 20 years.")).toBe("End."); // doubtful, but the pure helper still merges: the card is what withholds
    // an initial after a lower-case word is part of the sentence, so the sentence starts before it
    expect(locateSentence("Founded by J. Smith has 40 staff. End.", "Smith has 40 staff.")).toMatchObject({ start: 0, doubt: false });
    // an honest sure end still works
    expect(locateSentence("We hold ISO 9001. Our staff are vetted.", "Our staff are vetted.")).toEqual({ start: 18, end: 39, doubt: false });
    expect(locateSentence("See Appendix A. Our 40 staff help.", "Our 40 staff help.")).toMatchObject({ start: 16, doubt: false });
  });
  it("T-450: a doubt earlier in the text does not matter once a sure sentence start follows it", () => {
    expect(locateSentence("Region B. Our team. We hold ISO 9001.", "ISO 9001")?.doubt).toBe(false);
    expect(locateSentence("Region B. Our team.\nWe hold ISO 9001.", "ISO 9001")?.doubt).toBe(false);
  });
  it("handles a span that is only part of a long sentence and one with ! and ?", () => {
    expect(removeSentence("Ready? Yes, we cleaned 500 schools in Leeds, and more! Done.", "500 schools")).toBe("Ready? Done.");
  });
  it("handles RTL and non-ASCII text", () => {
    const ar = "نحن نحمل شهادة ISO. نظفنا ٥٠٠ مدرسة. موظفونا موثوقون.";
    expect(removeSentence(ar, "٥٠٠ مدرسة")).toBe("نحن نحمل شهادة ISO. موظفونا موثوقون.");
    expect(removeSentence("Café «Zoë» ouvre. Nous avons 500 écoles! Fin.", "500 écoles")).toBe("Café «Zoë» ouvre. Fin.");
    expect(removeSentence("我们有证书。我们清洁了500所学校。结束", "500所")).toBe("我们有证书。结束");
  });
  it("replaces the sentence in place and trims the replacement", () => {
    expect(replaceSentence(t, "500 schools", "  We cleaned 120 schools in 2025 [E-4].  ")).toBe("We hold ISO 9001 [E-4]. We cleaned 120 schools in 2025 [E-4]. Our staff are vetted [E-2].");
    expect(replaceSentence("A.\n\nBad one.\n\nC.", "Bad", "Better.")).toBe("A.\n\nBetter.\n\nC.");
  });
  it("does not leave doubled spaces", () => {
    expect(removeSentence("One.   Bad one.   Three.", "Bad")).toBe("One. Three.");
  });
});

describe("attested counts", () => {
  it("subtracts attested claims from the flagged counts and the queue", () => {
    const att = attestedCounts({ attestable: [
      { claim_id: "c1", requirement_id: "b", ref: "Q2", seq: 1, span: "x", draft_text_sha256: "h", attestation_id: "a1" },
      { claim_id: "c2", requirement_id: "d", ref: "Q4", seq: 1, span: "y", draft_text_sha256: "h", attestation_id: null },
    ] });
    expect(att).toEqual({ b: 1 });
    const rows = [{ requirement_id: "b", seq: 2, claims: { unsupported: 1 } }, { requirement_id: "d", seq: 4, claims: { unsupported: 1 } }];
    expect(blockingCount(rows[0], 1)).toBe(0);
    expect(flaggedRows(rows, att).map((r) => r.requirement_id)).toEqual(["d"]);
    expect(nextToReview(rows, "x", att)).toMatchObject({ row: { requirement_id: "d" }, left: 1 });
    expect(attestedCounts(null)).toEqual({});
  });
});

describe("nextToReview / flaggedRows / blockingCount", () => {
  const row = (id: string, seq: number, claims: Record<string, number>) => ({ requirement_id: id, seq, claims });
  const rows = [row("a", 1, { supported: 3 }), row("b", 2, { unsupported: 1, opinion: 2 }), row("c", 3, { opinion: 1 }), row("d", 4, { unchecked: 1, contradicted: 1 }), row("e", 5, {})];
  it("counts only blocking verdicts", () => {
    expect(blockingCount(rows[1])).toBe(1);
    expect(blockingCount(rows[2])).toBe(0);
    expect(blockingCount(rows[3])).toBe(2);
  });
  it("lists flagged rows in seq order", () => {
    expect(flaggedRows([rows[3], rows[1], rows[0]]).map((r) => r.seq)).toEqual([2, 4]);
  });
  it("picks the next flagged row after the current one and counts the others", () => {
    expect(nextToReview(rows, "a")).toMatchObject({ row: { requirement_id: "b" }, left: 2 });
    expect(nextToReview(rows, "b")).toMatchObject({ row: { requirement_id: "d" }, left: 1 });
  });
  it("wraps round to earlier rows", () => {
    expect(nextToReview(rows, "d")).toMatchObject({ row: { requirement_id: "b" }, left: 1 });
  });
  it("returns no row when no other answer is flagged", () => {
    expect(nextToReview([row("a", 1, { unsupported: 1 }), row("b", 2, {})], "a")).toEqual({ row: null, left: 0 });
    expect(nextToReview([], "a")).toEqual({ row: null, left: 0 });
  });
  it("still finds a row when the current answer is not in the table", () => {
    expect(nextToReview(rows, "zzz").row?.requirement_id).toBe("b");
  });
});

type Handler = (init: RequestInit) => Response | Promise<Response>;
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
const calls = (m: ReturnType<typeof stubFetch>, key: string) => m.mock.calls.filter(([p, i]) => `${(i as RequestInit | undefined)?.method ?? "GET"} ${p}` === key);
const pack = (over = {}) => ({ id: PID, title: "Cleaning tender", buyer: "Leeds Council", status: "drafting", deadline: null, created_at: "x", ...over });
const req = { id: RID, pack_id: PID, seq: 2, ref: "Q2", kind: "question", text: "Describe your quality system", word_limit: 300, marks: 10, source_page: 2, source_quote: "q", quote_verified: true, origin: "model", status: "confirmed", flags: [], edited: false };
const text = "We hold ISO 9001 [E-4]. We cleaned 500 schools. Our staff are vetted.";
const draft = (over = {}) => ({ id: "dr", requirement_id: RID, version: 2, text, word_count: 13, word_limit: 300, retrieved_ids: [4], cited_ids: [4], outside_ids: [], gap_count: 0, flags: [], author: "ai", status: "blocked", model: "m", created_at: "x", ...over });
const claim = (seq: number, span: string, verdict: string, reason = "No evidence") => ({ seq, span, kind: "number", cited_ids: [], verdict, evidence_quote: "", reason, decided_by: "rule" });
const claims = [
  { ...claim(1, "We hold ISO 9001 [E-4].", "supported", ""), cited_ids: [4], evidence_quote: "hold ISO 9001 certification" },
  { ...claim(2, "We cleaned 500 schools.", "unsupported", "No evidence for 500"), evidence_quote: "cleaned 50 schools" },
  claim(3, "Our staff are vetted.", "contradicted", "Evidence says otherwise"),
  claim(4, "We care.", "opinion", "Opinion"),
];
const covRow = (id: string, seq: number, cl: Record<string, number>) => ({ requirement_id: id, seq, ref: `Q${seq}`, kind: "question", text: "t", answered: true, words: 10, word_limit: 100, within_limit: true, gaps: 0, checked: true, claims: cl, covered: true });
const cov = (rows: unknown[]) => ({ pack: pack(), rows, export: { allowed: false, reasons: [] }, statement: { version: "1", text: "s" }, signoff: null, notice: "" });
const table = (over: Record<string, Handler | Record<string, unknown>> = {}) => ({
  [`GET /api/requirements/${RID}/draft`]: { requirement: req, draft: draft(), versions: [] },
  [`GET /api/requirements/${RID}/claims`]: { draft_version: 2, checked: true, claims },
  "GET /api/evidence/passages?ids=4": { passages: [{ display_no: 4, label: "E-4", document: "q.txt", page_from: 1, page_to: 1, page_label: "page", heading: null, removed: false, text: "We hold ISO 9001." }] },
  [`GET /api/packs/${PID}/status`]: { pack: pack(), tasks: [] },
  [`GET /api/packs/${PID}/coverage`]: cov([covRow(R2, 1, { unsupported: 1 }), covRow(RID, 2, { unsupported: 1, contradicted: 1 }), covRow(R3, 3, { unsupported: 2 })]),
  ...over,
});

describe("draft page: to-review card", () => {
  it("lists only blocking claims with sentence, verdict, reason and evidence quote", async () => {
    at(`/draft?id=${RID}`);
    serve(table());
    render(<DraftPage />);
    const card = await screen.findByTestId("review-card");
    expect(within(card).getByText("To review: 2 sentences")).toBeTruthy();
    const items = within(card).getAllByTestId("review-item");
    expect(items.map((i) => i.getAttribute("data-verdict"))).toEqual(["unsupported", "contradicted"]);
    expect(within(items[0]).getByTestId("review-sentence").textContent).toBe("We cleaned 500 schools.");
    expect(within(items[0]).getByText("Unsupported")).toBeTruthy();
    expect(within(items[0]).getByText("No evidence for 500")).toBeTruthy();
    expect(within(items[0]).getByText("cleaned 50 schools")).toBeTruthy();
    expect(within(card).queryByText(/We care/)).toBeNull();
    expect(card.compareDocumentPosition(await screen.findByTestId("passage-4")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy(); // above the grid
  });

  it("Remove this sentence saves the text without it against the shown version, then reloads", async () => {
    at(`/draft?id=${RID}`);
    let saved = false;
    const m = serve(table({
      [`PUT /api/requirements/${RID}/draft`]: (init) => { saved = true; expect(JSON.parse(init.body as string)).toEqual({ text: "We hold ISO 9001 [E-4]. Our staff are vetted.", base_version: 2 }); return reply(201, draft({ version: 3 })); },
      [`GET /api/requirements/${RID}/draft`]: () => reply(200, { requirement: req, draft: saved ? draft({ version: 3, text: "We hold ISO 9001 [E-4]. Our staff are vetted." }) : draft(), versions: [] }),
      [`GET /api/requirements/${RID}/claims`]: () => reply(200, saved ? { draft_version: 3, checked: false, claims: [] } : { draft_version: 2, checked: true, claims }),
    }));
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Remove this sentence: We cleaned 500 schools." }));
    await waitFor(() => expect(calls(m, `PUT /api/requirements/${RID}/draft`)).toHaveLength(1));
    expect(await screen.findByText("Fixed sentences are re-checked when you press Check the claims.")).toBeTruthy();
    // the other flagged sentence stays on screen while the new version is unchecked
    await waitFor(() => expect(screen.getByText("To review: 1 sentence")).toBeTruthy());
    expect(screen.getByTestId("review-sentence").textContent).toBe("Our staff are vetted.");
    expect(calls(m, `GET /api/requirements/${RID}/draft`).length).toBeGreaterThanOrEqual(2);
    expect(calls(m, `GET /api/requirements/${RID}/claims`).length).toBeGreaterThanOrEqual(2);
    await waitFor(() => expect(document.activeElement?.closest("[data-testid=review-card]")).toBeTruthy()); // focus did not fall to the page body
  });

  it("two Remove clicks in the same tick send exactly one PUT (T-470)", async () => {
    at(`/draft?id=${RID}`);
    const m = serve(table({ [`PUT /api/requirements/${RID}/draft`]: () => reply(201, draft({ version: 3 })) }));
    render(<DraftPage />);
    const btn = await screen.findByRole("button", { name: "Remove this sentence: We cleaned 500 schools." });
    act(() => { fireEvent.click(btn); fireEvent.click(btn); }); // one act(): React cannot re-render (and disable the button) between the clicks
    await waitFor(() => expect(calls(m, `PUT /api/requirements/${RID}/draft`)).toHaveLength(1));
    await new Promise((r) => setTimeout(r, 50));
    expect(calls(m, `PUT /api/requirements/${RID}/draft`)).toHaveLength(1);
  });

  it("Rewrite this sentence prefills the sentence, saves the new wording and can be cancelled", async () => {
    at(`/draft?id=${RID}`);
    const m = serve(table({
      [`PUT /api/requirements/${RID}/draft`]: (init) => { expect(JSON.parse(init.body as string)).toEqual({ text: "We hold ISO 9001 [E-4]. We cleaned 50 schools [E-4]. Our staff are vetted.", base_version: 2 }); return reply(201, draft({ version: 3 })); },
    }));
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Rewrite this sentence: We cleaned 500 schools." }));
    const field = screen.getByLabelText(/Your wording for: We cleaned 500 schools/) as HTMLTextAreaElement;
    expect(field.value).toBe("We cleaned 500 schools.");
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(screen.queryByLabelText(/Your wording for/)).toBeNull();
    expect(calls(m, `PUT /api/requirements/${RID}/draft`)).toHaveLength(0);
    fireEvent.click(screen.getByRole("button", { name: "Rewrite this sentence: We cleaned 500 schools." }));
    fireEvent.change(screen.getByLabelText(/Your wording for/), { target: { value: "We cleaned 50 schools [E-4]." } });
    fireEvent.click(screen.getByRole("button", { name: /Save the rewrite/ }));
    await waitFor(() => expect(calls(m, `PUT /api/requirements/${RID}/draft`)).toHaveLength(1));
  });

  it("shows the server's error when the save is refused and keeps the card", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`PUT /api/requirements/${RID}/draft`]: () => reply(409, { error: "stale_draft", message: "Someone saved a newer version. Reload." }) }));
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: We cleaned/ }));
    expect(await screen.findByText(/Someone saved a newer version/)).toBeTruthy();
    expect(screen.getByText("To review: 2 sentences")).toBeTruthy();
  });

  it("says the sentence could not be found and offers Edit, without calling the server", async () => {
    at(`/draft?id=${RID}`);
    const m = serve(table({ [`GET /api/requirements/${RID}/claims`]: { draft_version: 2, checked: true, claims: [claim(9, "Not in the text at all", "unsupported")] } }));
    render(<DraftPage />);
    expect(await screen.findByText(/could not be found in the current text/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Remove this sentence/ })).toBeNull();
    expect(calls(m, `PUT /api/requirements/${RID}/draft`)).toHaveLength(0);
  });

  it("hides the whole card when the pack is signed or exported", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/packs/${PID}/status`]: { pack: pack({ status: "signed" }), tasks: [] } }));
    render(<DraftPage />);
    await screen.findByTestId("passage-4");
    await waitFor(() => expect(screen.queryByTestId("review-card")).toBeNull());
    expect(screen.queryByRole("button", { name: /Remove this sentence/ })).toBeNull();
    expect(screen.queryByRole("button", { name: /Rewrite this sentence/ })).toBeNull();
  });

  it("hides the fix buttons while the whole draft is being edited", async () => {
    at(`/draft?id=${RID}`);
    serve(table());
    render(<DraftPage />);
    await screen.findByRole("button", { name: /Remove this sentence: We cleaned/ });
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    expect(screen.queryByRole("button", { name: /Remove this sentence/ })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(screen.getByRole("button", { name: /Remove this sentence: We cleaned/ })).toBeTruthy();
  });

  it("shows no card when nothing is flagged, and puts supported claims behind a details element", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/requirements/${RID}/claims`]: { draft_version: 2, checked: true, claims: [claims[0], claims[3]] } }));
    render(<DraftPage />);
    await screen.findByTestId("passage-4");
    expect(screen.queryByTestId("review-card")).toBeNull();
    const d = screen.getByTestId("supported-claims") as HTMLDetailsElement;
    expect(d.open).toBe(false);
    expect(within(d).getByText("1 supported claim (no action needed)")).toBeTruthy();
    expect(d.querySelector("tr[data-verdict=supported]")).toBeTruthy();
    expect(document.querySelectorAll("tr[data-verdict=opinion]")).toHaveLength(1); // opinion stays in the main table
  });

  it("keeps the flagged rows of the claims table outside the supported details", async () => {
    at(`/draft?id=${RID}`);
    serve(table());
    render(<DraftPage />);
    await screen.findByTestId("review-card");
    const d = screen.getByTestId("supported-claims");
    expect(d.querySelectorAll("tr[data-verdict=unsupported]")).toHaveLength(0);
    expect(document.querySelectorAll("tr[data-verdict=unsupported]")).toHaveLength(1);
  });
});

describe("draft page: next answer to review", () => {
  it("links to the next flagged answer by seq and says how many are left", async () => {
    at(`/draft?id=${RID}`);
    serve(table());
    render(<DraftPage />);
    const link = await screen.findByRole("link", { name: "Next answer to review (2 left)" });
    expect(link.getAttribute("href")).toBe(`/draft?id=${R3}`);
  });
  it("wraps round to an earlier answer", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/packs/${PID}/coverage`]: cov([covRow(R2, 1, { unsupported: 1 }), covRow(RID, 2, { unsupported: 1 }), covRow(R3, 3, { supported: 2 })]) }));
    render(<DraftPage />);
    const link = await screen.findByRole("link", { name: "Next answer to review (1 left)" });
    expect(link.getAttribute("href")).toBe(`/draft?id=${R2}`);
  });
  it("says so when no other answer is flagged", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/packs/${PID}/coverage`]: cov([covRow(RID, 2, { unsupported: 1 }), covRow(R3, 3, { supported: 2 })]) }));
    render(<DraftPage />);
    expect(await screen.findByText("No other answers have flagged sentences.")).toBeTruthy();
    expect(screen.queryByRole("link", { name: /Next answer to review/ })).toBeNull();
  });
  it("shows nothing and no error when coverage cannot be loaded", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/packs/${PID}/coverage`]: () => reply(500, { error: "x", message: "boom" }) }));
    render(<DraftPage />);
    await screen.findByTestId("review-card");
    expect(screen.queryByTestId("next-review")).toBeNull();
    expect(screen.queryByText("boom")).toBeNull();
  });
});

describe("pack page: review flagged sentences", () => {
  const packTable = (rows: unknown[], status = "drafting") => ({
    [`GET /api/packs/${PID}`]: pack({ status }), [`GET /api/packs/${PID}/documents`]: { documents: [] }, [`GET /api/packs/${PID}/requirements`]: { requirements: [] },
    [`GET /api/packs/${PID}/status`]: { pack: pack({ status }), tasks: [] }, [`GET /api/packs/${PID}/coverage`]: cov(rows),
  });
  it("links to the first flagged answer with the number of flagged sentences", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable([covRow(R3, 3, { unsupported: 2 }), covRow(R2, 1, { supported: 1 }), covRow(RID, 2, { contradicted: 1, opinion: 4 })]));
    render(<PackPage />);
    const link = await screen.findByRole("link", { name: "Review flagged sentences (3)" });
    expect(link.getAttribute("href")).toBe(`/draft?id=${RID}`);
  });
  it("is not shown when nothing is flagged", async () => {
    at(`/pack?id=${PID}`);
    serve(packTable([covRow(R2, 1, { supported: 1, opinion: 1 })]));
    render(<PackPage />);
    await screen.findByRole("link", { name: "Coverage and sign-off" });
    expect(screen.queryByRole("link", { name: /Review flagged sentences/ })).toBeNull();
  });
});

describe("B1/B2: one-click safety and carried claims", () => {
  const stateful = (initial: { text: string; claims: unknown[] }) => {
    const st = { version: 2, text: initial.text, checked: true, claims: initial.claims as unknown[], puts: [] as { text: string; base_version: number }[] };
    const m = serve(table({
      [`GET /api/requirements/${RID}/draft`]: () => reply(200, { requirement: req, draft: draft({ version: st.version, text: st.text }), versions: [] }),
      [`GET /api/requirements/${RID}/claims`]: () => reply(200, { draft_version: st.version, checked: st.checked, claims: st.claims }),
      [`PUT /api/requirements/${RID}/draft`]: (init) => { const b = JSON.parse(init.body as string); st.puts.push(b); st.version += 1; st.text = b.text; st.checked = false; st.claims = []; return reply(201, draft({ version: st.version })); },
      [`POST /api/requirements/${RID}/redraft`]: () => { st.version += 1; st.text = "A fresh redraft. We cleaned 500 schools."; st.checked = false; st.claims = []; return reply(202, {}); },
    }));
    return { st, m };
  };
  const three = "Alpha is unproven. Beta is unproven. Gamma is unproven.";
  const flaggedThree = [claim(1, "Alpha is unproven.", "unsupported"), claim(2, "Beta is unproven.", "unsupported"), claim(3, "Gamma is unproven.", "contradicted")];

  it("offers no one-click fix when the wording occurs twice, and says why", async () => {
    at(`/draft?id=${RID}`);
    stateful({ text: "Our turnover is 2m [E-1]. Later: Our turnover is 2m in 2019.", claims: [claim(1, "Our turnover is 2m", "unsupported")] });
    render(<DraftPage />);
    expect(await screen.findByTestId("review-unsafe")).toBeTruthy();
    expect(screen.getByTestId("review-unsafe").textContent).toMatch(/more than once/);
    expect(screen.queryByRole("button", { name: /Remove this sentence/ })).toBeNull();
    expect(screen.queryByRole("button", { name: /Rewrite this sentence/ })).toBeNull();
    expect(screen.getByRole("button", { name: "Edit" })).toBeTruthy();
  });

  it("offers no one-click fix when the sentence holds another claim's text", async () => {
    at(`/draft?id=${RID}`);
    stateful({ text: "See Appendix A. We hold ISO 9001 [E-1]. Staff are vetted.", claims: [claim(1, "Staff are vetted.", "unsupported"), { ...claim(2, "See Appendix A. We hold ISO 9001 [E-1].", "supported", ""), cited_ids: [1] }, claim(3, "ISO 9001", "unsupported")] });
    render(<DraftPage />);
    await screen.findByTestId("review-card");
    const items = screen.getAllByTestId("review-item");
    expect(within(items[0]).getByRole("button", { name: /Remove this sentence/ })).toBeTruthy(); // "Staff are vetted." is clear of the others
    expect(within(items[1]).queryByRole("button", { name: /Remove this sentence/ })).toBeNull(); // ISO 9001 sits inside the supported claim
    expect(within(items[1]).getByTestId("review-unsafe").textContent).toMatch(/another checked claim/);
  });

  it("a second fix uses the new base_version and carries the remaining items", async () => {
    at(`/draft?id=${RID}`);
    const { st } = stateful({ text: three, claims: flaggedThree });
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Alpha/ }));
    await waitFor(() => expect(screen.getByText("To review: 2 sentences")).toBeTruthy());
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Beta/ }));
    await waitFor(() => expect(st.puts).toHaveLength(2));
    expect(st.puts).toEqual([{ text: "Beta is unproven. Gamma is unproven.", base_version: 2 }, { text: "Gamma is unproven.", base_version: 3 }]);
    await waitFor(() => expect(screen.getByText("To review: 1 sentence")).toBeTruthy());
  });

  it("the heading does not imply the answer is clean when the last flagged sentence is fixed", async () => {
    at(`/draft?id=${RID}`);
    stateful({ text: three, claims: [flaggedThree[0]] });
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Alpha/ }));
    expect(await screen.findByText(/No flagged sentences left\. This version has not been checked yet: press Check the claims\./)).toBeTruthy();
  });

  it("Edit and save after a fix clears the carried items", async () => {
    at(`/draft?id=${RID}`);
    stateful({ text: three, claims: flaggedThree });
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Alpha/ }));
    await waitFor(() => expect(screen.getByText("To review: 2 sentences")).toBeTruthy());
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    fireEvent.change(screen.getByLabelText("Answer"), { target: { value: "Beta is unproven. Gamma is unproven. Extra." } });
    fireEvent.click(screen.getByRole("button", { name: "Save as a new version" }));
    await waitFor(() => expect(screen.queryByTestId("review-card")).toBeNull());
    expect(screen.queryByRole("button", { name: /Remove this sentence/ })).toBeNull();
  });

  it("Redraft after a fix clears the carried items", async () => {
    at(`/draft?id=${RID}`);
    const { m } = stateful({ text: three, claims: flaggedThree });
    const orig = m.getMockImplementation()!;
    m.mockImplementation(async (path: string, init: RequestInit = {}) => (path === `/api/packs/${PID}/status` ? reply(200, { pack: pack(), tasks: [] }) : orig(path, init)));
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Alpha/ }));
    await waitFor(() => expect(screen.getByText("To review: 2 sentences")).toBeTruthy());
    fireEvent.click(screen.getByRole("button", { name: "Redraft" }));
    await waitFor(() => expect(screen.queryByTestId("review-card")).toBeNull());
  });

  it("drops carried items whose text is no longer in the answer", async () => {
    at(`/draft?id=${RID}`);
    // the server's own stale claims differ from the text: "Gamma" is not in the text after the fix
    const { st } = stateful({ text: "Alpha is unproven. Beta is unproven.", claims: [flaggedThree[0], flaggedThree[1], flaggedThree[2]] });
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Alpha/ }));
    await waitFor(() => expect(st.puts).toHaveLength(1));
    await waitFor(() => expect(screen.getByText("To review: 1 sentence")).toBeTruthy()); // Beta only, Gamma was never in the text
    expect(screen.queryByText(/Gamma/)).toBeNull();
  });

  it("reloads the draft and claims when the save is refused with 409", async () => {
    at(`/draft?id=${RID}`);
    const m = serve(table({ [`PUT /api/requirements/${RID}/draft`]: () => reply(409, { error: "stale_version", message: "Reload and edit the latest version." }) }));
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: We cleaned/ }));
    expect(await screen.findByText(/Reload and edit the latest version/)).toBeTruthy();
    await waitFor(() => expect(calls(m, `GET /api/requirements/${RID}/draft`).length).toBeGreaterThanOrEqual(2));
    expect(calls(m, `GET /api/requirements/${RID}/claims`).length).toBeGreaterThanOrEqual(2);
  });
});

describe("T-450: leftovers", () => {
  const stateful = (initial: { text: string; claims: unknown[] }, extra: Record<string, Handler | Record<string, unknown>> = {}) => {
    const st = { version: 2, text: initial.text, checked: true, claims: initial.claims as unknown[], puts: [] as { text: string; base_version: number }[], covCalls: 0, checkedClaims: [] as unknown[], statusPhase: 0 };
    const m = serve(table({
      [`GET /api/requirements/${RID}/draft`]: () => reply(200, { requirement: req, draft: draft({ version: st.version, text: st.text }), versions: [] }),
      [`GET /api/requirements/${RID}/claims`]: () => reply(200, { draft_version: st.version, checked: st.checked, claims: st.claims }),
      [`PUT /api/requirements/${RID}/draft`]: (init) => { const b = JSON.parse(init.body as string); st.puts.push(b); st.version += 1; st.text = b.text; st.checked = false; st.claims = []; return reply(201, draft({ version: st.version })); },
      [`POST /api/packs/${PID}/check`]: () => { st.checked = true; st.claims = st.checkedClaims; st.statusPhase = 1; return reply(202, {}); },
      // after the check is queued the pack is "checking" once, then idle again: this is what makes usePackStatus fire its settled callback
      [`GET /api/packs/${PID}/status`]: () => { const busy = st.statusPhase === 1; if (busy) st.statusPhase = 2; return reply(200, { pack: pack({ status: busy ? "checking" : "drafting" }), tasks: [] }); },
      [`GET /api/packs/${PID}/coverage`]: () => { st.covCalls += 1; return reply(200, cov(st.covCalls > 1 ? [covRow(R2, 1, { unsupported: 1 }), covRow(RID, 2, {})] : [covRow(RID, 2, { unsupported: 1 })])); },
      ...extra,
    }));
    return { st, m };
  };
  const three = "Alpha is unproven. Beta is unproven. Gamma is unproven.";
  const flaggedThree = [claim(1, "Alpha is unproven.", "unsupported"), claim(2, "Beta is unproven.", "unsupported"), claim(3, "Gamma is unproven.", "contradicted")];

  it("1: withholds one-click when another claim's span also occurs a second time inside this sentence", async () => {
    at(`/draft?id=${RID}`);
    // "ISO 9001" first occurs in the earlier sentence, and again inside the flagged one; the guard must see the second occurrence
    stateful({ text: "We hold ISO 9001 [E-1]. Our staff are vetted and hold ISO 9001 too.", claims: [{ ...claim(1, "ISO 9001", "supported", ""), cited_ids: [1] }, claim(2, "Our staff are vetted", "unsupported")] });
    render(<DraftPage />);
    await screen.findByTestId("review-card");
    expect(screen.getByTestId("review-unsafe").textContent).toMatch(/another checked claim/);
    expect(screen.queryByRole("button", { name: /Remove this sentence/ })).toBeNull();
  });

  it("2: a doubtful label stop withholds one-click and offers Edit", async () => {
    at(`/draft?id=${RID}`);
    stateful({ text: "We cover Region B. Our 40 staff are vetted [E-2]. End.", claims: [claim(1, "40 staff are vetted", "unsupported")] });
    render(<DraftPage />);
    expect((await screen.findByTestId("review-unsafe")).textContent).toMatch(/cannot tell exactly where this sentence/);
    expect(screen.queryByRole("button", { name: /Remove this sentence/ })).toBeNull();
    expect(screen.getByRole("button", { name: "Edit" })).toBeTruthy();
  });

  it("3 and 5: a fresh checked result clears the carried flags, and the next-answer link is rebuilt from reloaded coverage", async () => {
    at(`/draft?id=${RID}`);
    const { st, m } = stateful({ text: three, claims: flaggedThree });
    st.checkedClaims = [claim(1, "Beta is unproven.", "unsupported"), claim(2, "Gamma is unproven.", "contradicted")]; // what the next check finds
    render(<DraftPage />);
    expect(await screen.findByText("Next answer to review (0 left)", {}, { timeout: 100 }).catch(() => null)).toBeNull(); // only this answer is flagged at first
    expect(await screen.findByText("No other answers have flagged sentences.")).toBeTruthy();
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Alpha/ }));
    await waitFor(() => expect(screen.getByText("To review: 2 sentences")).toBeTruthy());
    expect(screen.getByTestId("fixed-note")).toBeTruthy(); // carried and unchecked
    const covBefore = calls(m, `GET /api/packs/${PID}/coverage`).length;
    fireEvent.click(screen.getByRole("button", { name: "Check the claims" }));
    // the fresh check result replaces the carried items: the fixed-note goes, and the card shows the server's two claims
    await waitFor(() => expect(screen.queryByTestId("fixed-note")).toBeNull(), { timeout: 8000 });
    expect(screen.getByText("To review: 2 sentences")).toBeTruthy();
    // 5: coverage was reloaded after the check, so the link now points at the other flagged answer
    await waitFor(() => expect(calls(m, `GET /api/packs/${PID}/coverage`).length).toBeGreaterThan(covBefore), { timeout: 8000 });
    const link = await screen.findByRole("link", { name: "Next answer to review (1 left)" });
    expect(link.getAttribute("href")).toBe(`/draft?id=${R2}`);
  }, 20000);

  it("4: Cancel in Rewrite returns focus to that sentence's Rewrite button", async () => {
    at(`/draft?id=${RID}`);
    serve(table());
    render(<DraftPage />);
    const btn = await screen.findByRole("button", { name: /Rewrite this sentence: We cleaned/ });
    fireEvent.click(btn);
    fireEvent.click(await screen.findByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: /Rewrite this sentence: We cleaned/ })));
  });

  const attest = (spans: string[]) => ({ attestable: spans.map((span, i) => ({ claim_id: `c${i}`, requirement_id: RID, ref: "Q2", seq: i + 2, span, draft_text_sha256: "h", attestation_id: `a${i}` })) });

  it("6: an attested claim is not counted as flagged, gets no one-click, and says so", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/packs/${PID}/coverage`]: { ...cov([covRow(RID, 2, { unsupported: 1, contradicted: 1 }), covRow(R3, 3, { unsupported: 1 })]), ...attest(["We cleaned 500 schools."]) } }));
    render(<DraftPage />);
    const card = await screen.findByTestId("review-card");
    expect(within(card).getByText("To review: 1 sentence")).toBeTruthy();
    expect(within(card).getAllByTestId("review-item")).toHaveLength(1);
    const att = screen.getByTestId("review-attested");  // T-452: listed outside the card
    expect(within(card).queryByTestId("review-attested")).toBeNull();
    expect(att.textContent).toMatch(/We cleaned 500 schools\./);
    expect(att.textContent).toMatch(/Attested at sign-off/);
    expect(within(att).queryByRole("button")).toBeNull();
    // next link: the other answer still has one flagged sentence; this one's attested sentence is not counted for the link either
    expect(screen.getByRole("link", { name: "Next answer to review (1 left)" })).toBeTruthy();
  });

  it("6c (T-452): with every flagged sentence attested there is no review card, but the attested sentences are still listed", async () => {
    at(`/draft?id=${RID}`);
    serve(table({
      [`GET /api/requirements/${RID}/claims`]: { draft_version: 2, checked: true, claims: [claim(2, "We cleaned 500 schools.", "unsupported")] },
      [`GET /api/packs/${PID}/coverage`]: { ...cov([covRow(RID, 2, { unsupported: 1 })]), ...attest(["We cleaned 500 schools."]) },
    }));
    render(<DraftPage />);
    const att = await screen.findByTestId("review-attested");
    expect(att.textContent).toMatch(/We cleaned 500 schools\.[\s\S]*Attested at sign-off/);
    expect(screen.queryByTestId("review-card")).toBeNull();
  });

  it("6: the next link and pack page count drop to nothing when everything left is attested", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/packs/${PID}/coverage`]: { ...cov([covRow(RID, 2, { unsupported: 1 }), covRow(R3, 3, { unsupported: 1 })]), attestable: [{ claim_id: "x", requirement_id: R3, ref: "Q3", seq: 1, span: "s", draft_text_sha256: "h", attestation_id: "a" }] } }));
    render(<DraftPage />);
    expect(await screen.findByText("No other answers have flagged sentences.")).toBeTruthy();
  });

  it("B1 in the card: a whole-sentence span after an initial gets no one-click", async () => {
    at(`/draft?id=${RID}`);
    stateful({ text: "Contact John J. Smith who has 20 years. End.", claims: [claim(1, "Smith who has 20 years.", "unsupported")] });
    render(<DraftPage />);
    expect((await screen.findByTestId("review-unsafe")).textContent).toMatch(/cannot tell exactly/);
    expect(screen.queryByRole("button", { name: /Remove this sentence/ })).toBeNull();
  });

  it("6b: two claims with the same span: only the attested seq moves to Attested; alert and highlights drop it", async () => {
    at(`/draft?id=${RID}`);
    serve(table({ [`GET /api/packs/${PID}/coverage`]: { ...cov([covRow(RID, 2, { unsupported: 2 })]), attestable: [{ claim_id: "c", requirement_id: RID, ref: "Q2", seq: 2, span: "We cleaned 500 schools.", draft_text_sha256: "h", attestation_id: "a" }] } }));
    render(<DraftPage />);
    const card = await screen.findByTestId("review-card");
    expect(within(card).getAllByTestId("review-item")).toHaveLength(1); // seq 3 only
    expect(screen.getByTestId("review-attested").textContent).toMatch(/500 schools/);
    expect(screen.getByText(/1 claim is not supported/)).toBeTruthy(); // was 2 before attested claims were excluded
    const marks = within(screen.getByTestId("answer-text")).getAllByText(/./, { selector: "mark" });
    expect(marks.map((x) => x.textContent)).toEqual(["Our staff are vetted."]);
  });

  it("7b: a visible legend explains the carried underline", async () => {
    at(`/draft?id=${RID}`);
    stateful({ text: three, claims: flaggedThree });
    render(<DraftPage />);
    expect(screen.queryByTestId("carried-legend")).toBeNull();
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Alpha/ }));
    expect((await screen.findByTestId("carried-legend")).textContent).toMatch(/flagged at the last check, not re-checked yet/);
  });

  it("7: carried items are underlined in the draft text with a distinct style and the title 'from the last check'", async () => {
    at(`/draft?id=${RID}`);
    stateful({ text: three, claims: flaggedThree });
    render(<DraftPage />);
    fireEvent.click(await screen.findByRole("button", { name: /Remove this sentence: Alpha/ }));
    await waitFor(() => expect(screen.getByText("To review: 2 sentences")).toBeTruthy());
    const marks = within(screen.getByTestId("answer-text")).getAllByTitle("from the last check");
    expect(marks.map((x) => x.textContent)).toEqual(["Beta is unproven.", "Gamma is unproven."]);
    expect(marks[0].getAttribute("data-carried")).toBe("true");
  });
});
