import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { SUPPORT_CONTACT } from "../support";
import { reply, stubFetch, ME } from "../test-utils";
import { Welcome } from "./welcome";

import indexHtml from "../../index.html?raw";
const SOURCES = import.meta.glob<string>(["../App.tsx", "../ui.tsx", "./*.tsx", "!./*.test.tsx", "!./welcome.tsx"], { eager: true, query: "?raw", import: "default" });

describe("private landing page /welcome (T-387)", () => {
  beforeEach(() => {
    cleanup();
    const f = stubFetch();
    f.mockImplementation(async () => reply(401, { error: "not_signed_in", message: "Sign in." }));
    vi.spyOn(console, "warn").mockImplementation(() => {});
  });

  it("renders signed out, without redirecting to /login", async () => {
    window.history.replaceState({}, "", "/welcome");
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1 })).toBeTruthy();
    await waitFor(() => expect(screen.getByText(/Private demo\./)).toBeTruthy());
    expect(window.location.pathname).toBe("/welcome");
  });

  it("has the problem, how it works, limits, comparison and FAQ sections", () => {
    render(<Welcome />);
    for (const h of ["The problem", "How it works", "What it looks like", "What it won't do, and where it falls short", "How it differs from other tools", "Questions"]) {
      expect(screen.getByRole("heading", { name: h })).toBeTruthy();
    }
    for (const q of ["Where does my data go?", "Which AI provider is used?", "What does NEEDS FIRM INPUT mean?", "Why can my export be blocked?", "Does it read scanned PDFs?", "Who is it for?"]) {
      expect(screen.getByText(q)).toBeTruthy();
    }
    expect(document.body.textContent).toMatch(/misses|miss/);
    expect(document.body.textContent).toContain(SUPPORT_CONTACT);
  });

  it("states the attest caveat and the recall caveat", () => {
    render(<Welcome />);
    const dd = screen.getByText("Why can my export be blocked?").nextElementSibling!.textContent ?? "";
    expect(dd).toMatch(/only if the check found no evidence/);
    expect(dd).toMatch(/contradicted.*or could not read, can never be attested/);
    expect(document.body.textContent).toMatch(/lower at the 6 passages the app uses/);
    expect(document.body.textContent).not.toMatch(/inside the word limit/);
  });

  it("shows no price, trial or sign-up offer and names no competitor", () => {
    render(<Welcome />);
    const text = document.body.textContent ?? "";
    expect(text).not.toMatch(/£|\$|€|\bGBP\b|per month|\/month|\bprice|pricing|free trial|\btrial\b|sign up|start your|buy|subscribe|discount/i);
    expect(text).not.toMatch(/CleanTender|Stotles|Thornton|BidWriter|WinAContract|Tenderforge|BidScout/i);
    expect(screen.getByRole("link", { name: /Sign in/ }).getAttribute("href")).toBe("/login");
  });

  it("keeps noindex in the page shell", () => {
    expect(indexHtml).toMatch(/<meta name="robots" content="noindex, nofollow"/);
  });

  it("is not linked from the nav or any other page", async () => {
    window.history.replaceState({}, "", "/");
    const f = stubFetch();
    f.mockImplementation(async (path: string) => path === "/api/auth/me" ? reply(200, ME) : reply(200, { packs: [], plans: [], members: [], invitations: [] }));
    render(<App />);
    await screen.findByText("Acme");
    expect(document.querySelector('nav a[href="/welcome"]')).toBeNull();
    expect(Object.keys(SOURCES).length).toBeGreaterThan(5);
    for (const [file, raw] of Object.entries(SOURCES)) {
      const src = raw.replace(/^.*(?:path === "\/welcome"|"\/welcome"\]\)|"\/welcome",).*$/gm, "");
      expect(src, file).not.toMatch(/to="\/welcome"|href="\/welcome"/);
    }
  });
});
