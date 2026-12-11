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
  it("uses headings and a definition list", () => {
    const { container } = render(<Help />);
    expect(screen.getAllByRole("heading", { level: 3 }).length).toBe(3);
    expect(container.querySelectorAll("dl").length).toBe(3);
  });
});
