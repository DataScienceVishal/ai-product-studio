import { isBillingEnabled } from "../api";
import { Card } from "../ui";

function Draft() {
  return (
    <p className="mb-4 rounded-md border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900" role="note">
      DRAFT for review. Not legal advice. Each product replaces this text before any public launch.
    </p>
  );
}

export function Privacy() {
  return (
    <Card title="Privacy notice (DRAFT)">
      <Draft />
      <div className="space-y-3 text-slate-700">
        <p><strong>What we keep.</strong> Your company name, the email addresses and roles of your team, a scrambled
          (hashed) form of each password, the documents and drafts you create, {isBillingEnabled() && "your plan, "}and how many AI tokens you use.</p>
        <p><strong>What goes into an exported file.</strong> When an owner signs off a pack, the exported Word file names the
          reviewer and shows the signing account's email address. When an owner attests a sentence the check could not back,
          the file also shows that owner's account email, the sentence and the source note they typed, so the buyer can see who vouched for it.</p>
        <p><strong>Why.</strong> To run the service you signed up for, to secure your account{isBillingEnabled() ? ", and to bill you" : ""}.</p>
        <p><strong>Who processes it.</strong> Our hosting provider (Microsoft Azure; for now our servers and database are in Microsoft's France Central region, in the EU), Microsoft's Azure OpenAI
          service, which receives the text of the tender and evidence documents you upload (these may name your staff) and your notes so it can extract requirements, draft answers and check them{isBillingEnabled() && ", and our payment provider once payments are switched on"}. Each processes data under its own
          data-protection terms. Microsoft may store AI prompts and answers for abuse monitoring, as described on its Azure OpenAI
          data-privacy page, and prompts may be processed outside the UK and EU depending on the deployment type; each product states which one it uses.</p>
        <p><strong>How long.</strong> Until you delete your account. Deleting a tender pack or tender document removes it at once.
          Removing an evidence document hides it at once, and its text is kept up to 90 days for the audit trail (longer while an
          exported pack cites it). Saved AI output derived from your documents is cleared when you delete a pack or tender document, and
          otherwise after 90 days. Backups hold deleted data for up to 7 days before they expire. Expired sign-in sessions and used links are removed
          within days; usage records after 13 months.</p>
        <p><strong>Your rights.</strong> Download your data or delete it at any time from Settings. Account owners can
          delete the whole company account; members can leave and delete their own sign-in.</p>
        <p><strong>Questions and complaints.</strong> Contact us at the support address each product lists here. You can
          also complain to the UK Information Commissioner's Office (ico.org.uk) or the data-protection authority where you live.</p>
      </div>
    </Card>
  );
}

export function Terms() {
  return (
    <Card title="Terms (DRAFT)">
      <Draft />
      <div className="space-y-3 text-slate-700">
        <p>The service is provided as it is during the trial. You are responsible for what you put into it and for
          checking AI output before relying on it.</p>
        <p>There is no charge during the pilot. You can stop at any time by deleting your account from Settings.</p>
      </div>
    </Card>
  );
}
