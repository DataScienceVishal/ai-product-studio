import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Help } from "./app";

describe("Help (tender FAQ, T-383)", () => {
  it("answers the tender-specific questions and keeps the data answers", () => {
    render(<Help />);
    for (const q of ["What are the 7 steps?", "What does NEEDS FIRM INPUT mean?", "What does attest do?", "Why is my export blocked?",
      "What does sign-off mean?", "Which files can I upload?", "What will the tool not claim?", "What is the sample data?",
      "Is my data shared with other companies?", "What does the AI see?", "How do I delete my data?"]) {
      expect(screen.getByText(q)).toBeTruthy();
    }
    const text = document.body.textContent ?? "";
    expect(text).toMatch(/Scanned or image-only PDFs are not supported/);
    expect(text).toMatch(/recorded offline with a scripted stand-in/);
    expect(text).toMatch(/Attest this sentence/);
    expect(text).not.toMatch(/£|\bprice\b|per month/i);
  });
  it("export-blocked answer matches the gate: word limit, re-check, sign-off again (review C1)", () => {
    render(<Help />);
    const dd = screen.getByText("Why is my export blocked?").nextElementSibling!.textContent ?? "";
    expect(dd).toMatch(/word limit/);
    expect(dd).toMatch(/re-checked/);
    expect(dd).toMatch(/Check the claims/);
    expect(dd).toMatch(/sign off again/);
  });
  it("says who can do what (owner-only sample data and attest)", () => {
    render(<Help />);
    expect(screen.getByText("What does attest do?").nextElementSibling!.textContent).toMatch(/Anyone on the account can fix or delete/);
    expect(screen.getByText("What is the sample data?").nextElementSibling!.textContent).toMatch(/account owner/);
    expect(screen.getByText("Which files can I upload?").nextElementSibling!.textContent).toMatch(/60 pages/);
  });
  it("uses headings and a definition list", () => {
    const { container } = render(<Help />);
    expect(screen.getAllByRole("heading", { level: 3 }).length).toBe(3);
    expect(container.querySelectorAll("dl").length).toBe(3);
    expect(container.querySelectorAll("section[aria-labelledby]").length).toBe(3);
    for (const sec of container.querySelectorAll("section[aria-labelledby]")) expect(document.getElementById(sec.getAttribute("aria-labelledby")!)?.tagName).toBe("H3");
  });
});
