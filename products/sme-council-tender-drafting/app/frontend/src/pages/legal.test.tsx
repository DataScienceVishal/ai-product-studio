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
    expect(t).toMatch(/Deployment type: Global Standard \(the design default/);
    expect(t).toMatch(/any Azure region worldwide/);
    expect(t).toMatch(/Azure geography of the Azure OpenAI resource/);
    expect(t).not.toMatch(/resource's own region|not only France Central/);
    expect(t).toContain(SUPPORT_CONTACT);
  });
  it("terms: DRAFT marker and the required clauses, no price", () => {
    const t = text(<Terms />);
    expect(t).toMatch(/DRAFT for review\. Not legal advice/);
    for (const re of [/Accounts and acceptable use/, /You keep ownership of the documents/, /give us a licence to store and process/, /does not eliminate them/, /responsible for what you\s+submit/,
      /no warranty|provided as it is/, /Liability cap/, /Suspension/, /deleting your account from\s*Settings/, /England and Wales/, /pricing will be agreed separately/]) expect(t).toMatch(re);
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
