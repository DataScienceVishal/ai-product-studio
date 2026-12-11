import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Help } from "./app";
import { Privacy, Terms } from "./legal";
import { SUPPORT_CONTACT } from "../support";

const text = (el: ReactElementLike) => { render(el); return document.body.textContent ?? ""; };
type ReactElementLike = Parameters<typeof render>[0];

describe("legal pages (T-391)", () => {
  it("privacy: DRAFT marker, deployment type and where prompts are processed", () => {
    const t = text(<Privacy />);
    expect(t).toMatch(/DRAFT for review\. Not legal advice/);
    expect(t).toMatch(/Deployment type: Global Standard/);
    expect(t).toMatch(/any Azure region worldwide/);
    expect(t).toContain(SUPPORT_CONTACT);
  });
  it("terms: DRAFT marker and the required clauses, no price", () => {
    const t = text(<Terms />);
    expect(t).toMatch(/DRAFT for review\. Not legal advice/);
    for (const re of [/Accounts and acceptable use/, /ownership/, /licence/, /does not eliminate them/, /responsible for what you\s+submit/,
      /no warranty|provided as it is/, /Liability cap/, /Suspension/, /Settings/, /England and Wales/, /pricing will be agreed separately/]) expect(t).toMatch(re);
    expect(t).not.toMatch(/£|\$\d/);
  });
  it("support contact is a placeholder, never a real-looking email, in legal and help pages", () => {
    expect(SUPPORT_CONTACT).toMatch(/to be set by the operator before launch/);
    for (const el of [<Privacy />, <Terms />, <Help />]) {
      const t = text(el);
      expect(t).toContain(SUPPORT_CONTACT);
      expect(t).not.toMatch(/[\w.+-]+@[\w-]+\.[a-z]{2,}/i);
    }
  });
});
