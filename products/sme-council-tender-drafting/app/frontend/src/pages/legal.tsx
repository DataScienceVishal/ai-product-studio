import { isBillingEnabled } from "../api";
import { SUPPORT_CONTACT } from "../support";
import { Card, Link } from "../ui";

function Draft() {
  return (
    <p className="mb-4 rounded-md border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900" role="note">
      DRAFT for review. Not legal advice. Each product replaces this text before any public launch.
    </p>
  );
}

/** No deployment type is set in infra/main.bicep (it sets only the endpoint and the deployment name, gpt-5-mini); the design assumption is Global Standard (backend/app/aicost.py:28, app/DATA.md). */
export const AOAI_DEPLOYMENT_TEXT =
  "Deployment type: Global Standard (the design default; no other type is configured in our infrastructure files). This means your prompts may be processed in any Azure region worldwide. Stored data stays in the Azure geography of the Azure OpenAI resource. The operator confirms the deployment type and that geography before any real customer data.";

export function Privacy() {
  return (
    <Card title="Privacy notice (DRAFT)">
      <Draft />
      <div className="space-y-3 text-slate-700">
        <p><strong>What we keep.</strong> Your company name, the email addresses and roles of your team, a scrambled
          (hashed) form of each password, the documents and drafts you create, {isBillingEnabled() && "your plan, "}and how many AI tokens you use.</p>
        <p><strong>What goes into an exported file.</strong> When an owner signs off a pack, the exported Word file names the
          reviewer and shows the signing account's email address. When an owner attests a sentence the check could not back,
          the file also shows that owner's account email (or says the account has since been removed), the sentence and the source note they typed, so the buyer can see who vouched for it.
          The appendix of the exported file also lists the names of the evidence files and the passages quoted to support each claim, which may name your staff.</p>
        <p><strong>Why.</strong> To run the service you signed up for, to secure your account{isBillingEnabled() ? ", and to bill you" : ""}.</p>
        <p><strong>Who processes it.</strong> Our hosting provider (Microsoft Azure; for now our servers and database are in Microsoft's France Central region, in the EU), Microsoft's Azure OpenAI
          service, which receives the text of the tender and evidence documents you upload (these may name your staff) and your notes so it can extract requirements, draft answers and check them{isBillingEnabled() && ", and our payment provider once payments are switched on"}. Each processes data under its own
          data-protection terms. Microsoft may store AI prompts and answers for abuse monitoring, as described on its Azure OpenAI
          data-privacy page, and prompts may be processed outside the UK and EU depending on the deployment type.</p>
        <p><strong>Azure OpenAI deployment type.</strong> {AOAI_DEPLOYMENT_TEXT}</p>
        <p><strong>How long.</strong> Until you delete your account. Deleting a tender pack or tender document removes it at once.
          Removing an evidence document hides it at once, and its text is kept up to 90 days for the audit trail (longer while an
          exported pack cites it). Saved AI output derived from your documents is cleared when you delete a pack or tender document, and
          otherwise after 90 days. Backups hold deleted data for up to 7 days before they expire. Expired sign-in sessions and used links are removed
          within days; usage records after 13 months.</p>
        <p><strong>Your rights.</strong> Download your data or delete it at any time from Settings. Account owners can
          delete the whole company account; members can leave and delete their own sign-in.</p>
        <p><strong>Questions and complaints.</strong> Contact us at: {SUPPORT_CONTACT}. You can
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
        <p><strong>1. The service.</strong> The service helps a small business draft answers to public-sector tenders from its own
          evidence, check each claim against that evidence, and export a Word file for the business to review and send. It is a private
          demo and trial, not a finished commercial service.</p>
        <p><strong>2. Accounts and acceptable use.</strong> Keep your sign-in private and tell us if it is exposed. Only invite people
          who should see your company's data. Do not upload material you have no right to use, anything unlawful, or personal data
          beyond what a tender needs (such as staff names in evidence). Do not try to break, overload or reverse-engineer the service,
          or use it to reach other customers' data.</p>
        <p><strong>3. Your content.</strong> You keep ownership of the documents, notes and drafts you put in and of the exported files.
          You give us a licence to store and process them only to run the service for you, including sending them to our AI provider as the
          Privacy notice describes. Azure OpenAI does not use prompts to train models (Microsoft's stated policy).</p>
        <p><strong>4. AI output.</strong> Drafts are generated by AI and may be wrong or incomplete. The claim check reduces errors but
          does not eliminate them. You must review every draft and every claim before it goes to a buyer. You are responsible for what you
          submit, including its accuracy and any commitments in it.</p>
        <p><strong>5. Trial, availability and no warranty.</strong> The service is provided as it is during the trial, with no promise
          that it is always available, error-free or fit for a particular tender. No charge applies during the pilot; pricing will be agreed separately.</p>
        <p><strong>6. Liability.</strong> [Liability cap to be set by the operator with legal advice before launch.] Nothing here limits
          liability that cannot be limited by law.</p>
        <p><strong>7. Suspension, ending and deleting your data.</strong> You can stop at any time by deleting your account from{" "}
          <Link to="/settings">Settings</Link>, which also deletes your data as the Privacy notice describes. We may suspend or end
          access if these terms are broken or the service is at risk, and will say why where we can.</p>
        <p><strong>8. Changes.</strong> We may change these terms; we will give notice in the service before a change that matters takes effect.</p>
        <p><strong>9. Governing law.</strong> The law of England and Wales governs these terms, and its courts have jurisdiction.</p>
        <p><strong>10. Contact.</strong> {SUPPORT_CONTACT}.</p>
      </div>
    </Card>
  );
}
