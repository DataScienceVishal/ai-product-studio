// T-443 s3: reuse source notes already written in this pack (by any signer). A click only fills the field.
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { makeMe, reply, stubFetch } from "../test-utils";
import { CoveragePage, reusableNotes } from "./tender";

const PID = "11111111-1111-4111-8111-111111111111";
const RID = "22222222-2222-4222-8222-222222222222";
const CID = "33333333-3333-4333-8333-333333333333";
const pack = { id: PID, title: "T", buyer: "B", status: "drafting", deadline: null, created_at: "2026-11-01T00:00:00Z" };
const row = { requirement_id: RID, seq: 1, ref: "Q1", kind: "question", text: "Quality", answered: true, words: 120, word_limit: 300, within_limit: true, gaps: 0, checked: true, claims: { unsupported: 1 }, covered: true };
const item = { claim_id: CID, requirement_id: RID, ref: "Q1", seq: 1, span: "We employ 40 staff.", draft_text_sha256: "a".repeat(64), attestation_id: null };
const att = (i: number, note: string, day = i) => ({ id: `a${i}`, claim_id: `c${i}`, requirement_id: RID, span: `s${i}`, note, signer_email: "o@acme.test", created_at: `2026-12-${String(day).padStart(2, "0")}T10:00:00Z` });
const cov = (attestations: unknown[]) => ({ pack, rows: [row], attestable: [item], attestations, attestation_enabled: true, export: { allowed: false, reasons: [] }, statement: { version: "v1", text: "S" }, signoff: null, notice: "" });
const ATT = `POST /api/packs/${PID}/claims/${CID}/attest`;

function setup(attestations: unknown[]) {
  window.history.replaceState({}, "", `/coverage?id=${PID}`);
  const m = stubFetch();
  m.mockImplementation(async (path: string, init: RequestInit = {}) => {
    const key = `${init.method ?? "GET"} ${path}`;
    if (key === `GET /api/packs/${PID}/coverage`) return reply(200, cov(attestations));
    if (key === `GET /api/packs/${PID}/status`) return reply(200, { pack, tasks: [] });
    if (key === ATT) return reply(201, { id: "new" });
    throw new Error(`unexpected call ${key}`);
  });
  return m;
}
const posts = (m: ReturnType<typeof stubFetch>) => m.mock.calls.filter(([p, i]) => `${(i as RequestInit | undefined)?.method ?? "GET"} ${p}` === ATT).length;
const openForm = async () => { fireEvent.click(await screen.findByRole("button", { name: "Attest" })); return (await screen.findByLabelText("Where does this fact come from?")) as HTMLInputElement; };

describe("reusableNotes", () => {
  it("dedupes, orders newest first, caps at 3, drops invalid notes", () => {
    const list = [att(1, "Payroll export Nov 2026", 1), att(2, "short", 9), att(3, "HR system record 2026", 3), att(4, "Payroll export Nov 2026", 4), att(5, "Insurance certificate 2026", 2), att(6, "Training log Oct 2026", 0 + 1)];
    expect(reusableNotes(list)).toEqual(["Payroll export Nov 2026", "HR system record 2026", "Insurance certificate 2026"]);
  });
});

describe("attest form reuse buttons (T-443 s3)", () => {
  it("shows nothing when the pack has no attestations", async () => {
    setup([]);
    render(<CoveragePage me={makeMe({}, "owner")} />);
    await openForm();
    expect(screen.queryByTestId("reuse-notes")).toBeNull();
  });
  it("offers at most 3 distinct recent notes; a click fills the field and makes no call", async () => {
    const m = setup([att(1, "Payroll export Nov 2026", 1), att(2, "HR system record 2026", 2), att(3, "Payroll export Nov 2026", 3), att(4, "Insurance certificate 2026", 4), att(5, "Training log Oct 2026", 5)]);
    render(<CoveragePage me={makeMe({}, "owner")} />);
    const field = await openForm();
    const btns = screen.getAllByRole("button", { name: /^Use: / });
    expect(btns.map((b) => b.getAttribute("aria-label"))).toEqual(["Use: Training log Oct 2026", "Use: Insurance certificate 2026", "Use: Payroll export Nov 2026"]);
    fireEvent.click(btns[2]);
    expect(field.value).toBe("Payroll export Nov 2026");
    expect(posts(m)).toBe(0);
  });
  it("attesting still needs the explicit submit click", async () => {
    const m = setup([att(1, "Payroll export Nov 2026")]);
    render(<CoveragePage me={makeMe({}, "owner")} />);
    const field = await openForm();
    fireEvent.click(screen.getByRole("button", { name: "Use: Payroll export Nov 2026" }));
    expect((field as HTMLInputElement).value).toBe("Payroll export Nov 2026");
    expect(posts(m)).toBe(0);
    fireEvent.click(screen.getByRole("button", { name: "Attest this sentence" }));
    await waitFor(() => expect(posts(m)).toBe(1));
    expect(JSON.parse((m.mock.calls.find(([p, i]) => `${(i as RequestInit).method} ${p}` === ATT)![1] as RequestInit).body as string).note).toBe("Payroll export Nov 2026");
  });
  it("does not offer stored notes that fail today's rule", async () => {
    setup([att(1, "too short"), att(2, "1234567890123 !!")]);
    render(<CoveragePage me={makeMe({}, "owner")} />);
    await openForm();
    expect(screen.queryByTestId("reuse-notes")).toBeNull();
  });
});
