/// <reference types="node" />
import { act, render, screen } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import { reply, stubFetch } from "../test-utils";
import { cutText, EvidencePage, PackPage, PacksPage, SLOW_TASK_MS, SLOW_TASK_TEXT } from "./tender";

const PID = "11111111-1111-4111-8111-111111111111";
const at = (url: string) => window.history.replaceState({}, "", url);
const pack = (over = {}) => ({ id: PID, title: "Cleaning tender", buyer: "Leeds Council", status: "extracting", deadline: null, created_at: "2026-11-01T00:00:00Z", ...over });
function serve(table: Record<string, unknown>) {
  const m = stubFetch();
  m.mockImplementation(async (path: string, init: RequestInit = {}) => {
    const key = `${init.method ?? "GET"} ${path}`;
    if (!(key in table)) throw new Error(`unexpected call ${key}`);
    return reply(200, table[key]);
  });
  return m;
}
afterEach(() => { vi.useRealTimers(); });

describe("B-5: a task that has been silent for a long time says so", () => {
  const NOW = new Date("2026-12-11T12:00:00Z");
  const run = async (updatedAt: string | undefined, serverNowIso?: string) => {
    at(`/pack?id=${PID}`);
    vi.useFakeTimers();
    vi.setSystemTime(NOW);
    serve({ [`GET /api/packs/${PID}`]: pack(), [`GET /api/packs/${PID}/documents`]: { documents: [] }, [`GET /api/packs/${PID}/requirements`]: { requirements: [] },
      [`GET /api/packs/${PID}/status`]: { pack: pack(), now: serverNowIso, tasks: [{ id: "t", kind: "draft", status: "running", error_code: null, attempts: 1, updated_at: updatedAt }] } });
    render(<PackPage />);
    await act(async () => { await vi.advanceTimersByTimeAsync(100); });
  };

  it("shows the plain message once the task has been silent for more than five minutes", async () => {
    await run(new Date(NOW.getTime() - SLOW_TASK_MS - 60_000).toISOString());
    expect(screen.getByText(/Drafting answers…/)).toBeTruthy();
    expect(document.body.textContent).toContain(SLOW_TASK_TEXT);
    expect(SLOW_TASK_TEXT).toBe("This is taking longer than usual; it will retry automatically.");
  });

  it("shows nothing extra for a fresh task, or when the server sent no time", async () => {
    await run(new Date(NOW.getTime() - 30_000).toISOString());
    expect(document.body.textContent).not.toContain("taking longer");
  });

  it("uses the server clock: a browser clock 10 minutes fast does not show the message", async () => {
    const serverNow = new Date(NOW.getTime() - 10 * 60_000); // the browser (NOW) runs ahead of the server
    await run(new Date(serverNow.getTime() - 30_000).toISOString(), serverNow.toISOString());
    expect(document.body.textContent).toContain("Drafting answers…");
    expect(document.body.textContent).not.toContain("taking longer");
  });

  it("uses the server clock: a slow browser clock still shows the message for a silent task", async () => {
    const serverNow = new Date(NOW.getTime() + 10 * 60_000); // the browser runs behind
    await run(new Date(serverNow.getTime() - SLOW_TASK_MS - 60_000).toISOString(), serverNow.toISOString());
    expect(document.body.textContent).toContain(SLOW_TASK_TEXT);
  });

  it("appears by itself as time passes without a new status", async () => {
    await run(new Date(NOW.getTime() - SLOW_TASK_MS + 20_000).toISOString());
    expect(document.body.textContent).not.toContain("taking longer");
    await act(async () => { await vi.advanceTimersByTimeAsync(40_000); });
    expect(document.body.textContent).toContain("taking longer");
  });
});

describe("cutText (T-396 nit: grapheme-safe title cut)", () => {
  it("leaves short text alone and cuts long ASCII with an ellipsis", () => {
    expect(cutText("short", 90)).toBe("short");
    expect(cutText("x".repeat(100), 90)).toBe("x".repeat(90) + "…");
  });
  it("never splits a surrogate pair, a combining sequence or an emoji sequence", () => {
    for (const unit of ["\u{1F600}", "é", "\u{1F468}‍\u{1F469}‍\u{1F467}", "\u{1F1EC}\u{1F1E7}", "\u{1F44D}\u{1F3FD}"]) {
      const out = cutText(unit.repeat(10), 3);
      expect(out.endsWith("…")).toBe(true);
      const body = out.slice(0, -1);
      expect(body).toBe(unit.repeat(3));   // exactly three whole units, never half of one
      expect(body).not.toMatch(/[\ud800-\udbff]$/);
    }
  });
});

describe("B-8: long unbroken strings wrap instead of widening the page", () => {
  const css = readFileSync(`${process.cwd()}/src/index.css`, "utf8");
  it("the base layer wraps long words but keeps ordinary words whole (review M1)", () => {
    expect(css).toMatch(/body\s*\{\s*overflow-wrap:\s*break-word/);
    expect(css).not.toMatch(/body\s*\{\s*overflow-wrap:\s*anywhere/);
  });
  it("pack titles and buyers wrap and can shrink in the list", async () => {
    const title = "T".repeat(190);
    serve({ "GET /api/packs": { packs: [pack({ title, buyer: "B".repeat(190), status: "uploaded" })] } });
    render(<PacksPage />);
    const link = await screen.findByRole("link", { name: title });
    expect(link.parentElement!.className).toMatch(/\bmin-w-0\b/);
    expect(link.parentElement!.className).toMatch(/\bwrap-anywhere\b/);
  });
  it("a 240-character filename in the evidence list wraps and can shrink", async () => {
    const filename = "f".repeat(240) + ".pdf";
    serve({ "GET /api/evidence/documents": { documents: [{ id: "d", kind: "evidence", filename, category: "policy", page_count: 1, created_at: "x" }] } });
    render(<EvidencePage />);
    const cell = (await screen.findByText(new RegExp(`^${"f".repeat(240)}`))).closest("span")!;
    expect(cell.className).toMatch(/\bmin-w-0\b/);
    expect(cell.className).toMatch(/\bwrap-anywhere\b/);
  });
});
