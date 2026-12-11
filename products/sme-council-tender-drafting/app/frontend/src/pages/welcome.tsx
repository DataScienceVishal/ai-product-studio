import { type ReactNode } from "react";
import { SUPPORT_CONTACT } from "../support";
import { Link } from "../ui";

/** Private landing page (T-387). Public, not linked from any nav or page, noindex (index.html meta + x-robots-tag header).
 *  No price, no trial, no sign-up: selling is locked. Figures come from gtm/LIMITS.md and gtm/SALES-SHEET.md. */

const STEPS: [string, string][] = [
  ["Upload the tender pack", "Word or PDF. It lists every question, word limit, marks and pass/fail item, and you confirm or correct the list."],
  ["Add your own evidence", "Policies, case studies and accreditations. It searches them for each question. Search can miss the right passage."],
  ["Draft and check", "Each answer is drafted only from your evidence, with a source for each claim. A second pass checks every claim against its source."],
  ["Sign off and export", "A coverage table shows what is answered, within limit and still open. The account owner signs off and exports to Word with an evidence appendix. You submit the bid yourself."],
];

const FAQ: [string, ReactNode][] = [
  ["Where does my data go?", "Tender and evidence text is kept in your company's own account, never shown to other companies. To draft and check, the text is sent to an AI service (Microsoft Azure OpenAI). Microsoft may keep prompts and answers for abuse monitoring, so use public tenders and made-up firm documents in this demo. The privacy notice has the detail."],
  ["Which AI provider is used?", "Microsoft Azure OpenAI. In this private demo the sample pack uses recorded, scripted results instead of a live model, and says so on screen."],
  ["What does NEEDS FIRM INPUT mean?", "It is a marker the drafter is told to write when your evidence does not answer a question or part of one. It does not always do so, which is why every sentence is also checked. Replace each marker with your own facts before you submit."],
  ["Why can my export be blocked?", "Export is blocked until every flagged sentence is edited, deleted, or (only if the check found no evidence for it) attested by the account owner with a source note. Sentences the check found contradicted by your evidence, or could not read, can never be attested: edit or delete them. The check fails closed: it sometimes blocks honest sentences, so expect to fix or attest about one sentence per answer. Attesting means you say you know it is true."],
  ["Does it read scanned PDFs?", "No. Scanned or image-only PDFs are not supported. Use a Word file or a PDF with selectable text."],
  ["Who is it for?", "Small service firms with no bid team, such as cleaning, security and grounds, who answer council tenders. It is a private demo, not a finished or proven service, and it has not been tested on real tenders."],
  ["Does it say my bid is compliant?", "No. It never says a bid is compliant, will score well or is legally sound, and it never submits. The firm is responsible for every statement."],
];

// Real screenshots live in src/assets/welcome/*.png (hashed into /assets by Vite). A missing file shows a labelled placeholder.
const IMAGES = import.meta.glob<string>("../assets/welcome/*.png", { eager: true, query: "?url", import: "default" });
const imageFor = (file: string): string | undefined => IMAGES[`../assets/welcome/${file}`];

const SHOTS: [string, string][] = [
  ["welcome-checklist.png", "Checklist: every question, word limit and mark, confirmed by a person."],
  ["welcome-draft.png", "A drafted answer with a source for each sentence."],
  ["welcome-coverage.png", "Coverage and sign-off: what is answered, and what blocks export."],
];

function H2({ id, children }: { id: string; children: ReactNode }) {
  return <h2 id={id} className="mb-3 text-xl font-semibold text-slate-900">{children}</h2>;
}

export function Welcome() {
  return (
    <div className="space-y-10">
      <header>
        <p className="mb-3 rounded-md border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900" role="note">
          Private demo. Not a finished product, not an offer, and not tested on real tenders.
        </p>
        <h1 className="text-3xl font-bold text-slate-900">First drafts of council tender answers, from your own evidence</h1>
        <p className="mt-3 text-slate-700">For small service firms with no bid team. Drafts aim to fit each word limit and give a source for each claim, then edit instead of starting from a blank page.</p>
        <p className="mt-4"><Link to="/login">Sign in (demo accounts only)</Link></p>
      </header>

      <section aria-labelledby="w-problem">
        <H2 id="w-problem">The problem</H2>
        <p className="text-slate-700">A council tender arrives, the deadline is two to four weeks away, and your contracts manager writes the bid on top of a day job. Today's alternatives are a blank Word file, a freelance bid writer, or a general chatbot with your old answers. The chatbot does not tell you which claims your evidence backs up.</p>
      </section>

      <section aria-labelledby="w-how">
        <H2 id="w-how">How it works</H2>
        <ol className="list-decimal space-y-2 pl-6 text-slate-700">
          {STEPS.map(([t, d]) => <li key={t}><strong>{t}.</strong> {d}</li>)}
        </ol>
      </section>

      <section aria-labelledby="w-shots">
        <H2 id="w-shots">What it looks like</H2>
        <p className="mb-3 text-sm text-slate-600">Screens from the sample pack for a made-up firm, Harrowmere Facilities Ltd. The sample's drafts and checks are recorded and scripted, not a live model.</p>
        <div className="grid gap-4 sm:grid-cols-1">
          {SHOTS.map(([file, caption]) => (
            <figure key={file} className="rounded-lg border border-slate-200 bg-white p-3">
              {imageFor(file)
                ? <img src={imageFor(file)} alt={caption} loading="lazy" className="w-full rounded border border-slate-200" />
                : <div role="img" aria-label={`Placeholder: ${caption}`} className="flex h-48 items-center justify-center rounded border border-dashed border-slate-300 bg-slate-100 text-sm text-slate-500">Placeholder: screenshot to be added</div>}
              <figcaption className="mt-2 text-sm text-slate-600">{caption}</figcaption>
            </figure>
          ))}
        </div>
      </section>

      <section aria-labelledby="w-limits">
        <H2 id="w-limits">What it won't do, and where it falls short</H2>
        <ul className="list-disc space-y-2 pl-6 text-slate-700">
          <li>It will not say a bid is compliant, will score well or is legally sound, and it never submits a bid.</li>
          <li>It does not read scanned PDFs, log in to tender portals, find tenders, or work out the costs for your bid.</li>
          <li><strong>The claim check misses things.</strong> In a small blind test on made-up drafts, it surfaced 18 of 20 hidden invented sentences and blocked none of 10 honest drafts. It missed a widened scope and an added "always". In an earlier, larger run it passed 8 of 11 added-scope sentences as supported. "Surfaced" is not "stopped": the owner can attest an unsupported sentence and export it.</li>
          <li>It also blocks honest sentences. In the larger run, 34 of 45 drafts had at least one flagged sentence.</li>
          <li>The drafter sometimes adds content your evidence does not support (10 of 100 sampled claims) and can skip parts of multi-part questions.</li>
          <li>Search can miss the right evidence (recall about 0.74 when 8 passages are searched, against a 0.8 target; lower at the 6 passages the app uses).</li>
          <li>All figures come from made-up tenders and a fictional firm. You must still read every answer against its source before you submit.</li>
        </ul>
      </section>

      <section aria-labelledby="w-compare">
        <H2 id="w-compare">How it differs from other tools</H2>
        <ul className="list-disc space-y-2 pl-6 text-slate-700">
          <li>Export is blocked until every flagged claim is fixed, removed or attested by a named owner. This is a design choice, not a proven advantage.</li>
          <li>Every drafted claim cites an evidence item and shows the passage, and the export carries an evidence appendix.</li>
          <li>We publish measured limits, including misses and false blocks. We found no such figures on other vendors' pages.</li>
          <li>Other tools are ahead on sector depth, live tender feeds, fit scoring, compliance profiles and track record with customers. A human bid writer brings expertise and takes accountability. This demo does none of that: it only drafts from your evidence and needs your review.</li>
        </ul>
      </section>

      <section aria-labelledby="w-faq">
        <H2 id="w-faq">Questions</H2>
        <dl className="space-y-4">
          {FAQ.map(([q, a]) => (
            <div key={q}>
              <dt className="font-semibold text-slate-900">{q}</dt>
              <dd className="mt-1 text-slate-700">{a}</dd>
            </div>
          ))}
        </dl>
      </section>

      <footer className="border-t border-slate-200 pt-4 text-sm text-slate-600">
        <p>Contact: {SUPPORT_CONTACT}. See the <Link to="/privacy">privacy notice</Link> and <Link to="/terms">terms</Link>.</p>
      </footer>
    </div>
  );
}
