// Review screens (S7). Static routes with the id in the query string (/pack?id=...), so the server needs no pattern routes (R7).
// No price or plan text anywhere on these pages.
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { api, apiDownload, apiErrorMessage, ApiError, type Me } from "../api";
import { Alert, Button, Card, Field, Link, navigate } from "../ui";
import { VerifyBanner } from "./app";

// ---------- types (the API's shapes) ----------
export type Pack = { id: string; title: string; buyer: string; status: string; deadline: string | null; created_at: string; sample?: boolean };
export type Doc = { id: string; kind: string; filename: string; category: string | null; page_count: number; created_at: string };
export type Task = { id: string; kind: string; status: string; error_code: string | null; attempts: number; updated_at?: string | null };
export type Req = {
  id: string; pack_id: string; seq: number; ref: string; kind: string; text: string; word_limit: number | null; marks: number | null;
  source_page: number | null; source_page_label?: string; source_quote: string | null; quote_verified: boolean; origin: string; status: string; flags: string[];
  edited: boolean; drafted?: boolean;
};
export type Draft = {
  id: string; version: number; text: string; word_count: number; word_limit: number | null; cited_ids: number[];
  outside_ids: number[]; gap_count: number; flags: string[]; author: string; status: string; model?: string | null;
};
export type Claim = { seq: number; span: string; kind: string; cited_ids: number[]; verdict: string; evidence_quote: string; reason: string };
export type Passage = { display_no: number; label: string; document: string; page_from: number; page_to: number; page_label?: string; heading: string | null; removed: boolean; text: string };

export const errorText = (err: unknown) => (err instanceof ApiError ? apiErrorMessage(err) : "Something went wrong. Please try again.");
/** AI calls: plain-English text for the queue routes' refusals (403 email not verified, 429 per-minute limit). Other errors pass through. */
export function aiErrorText(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 403 && err.code === "email_not_verified") return "Verify your email to use AI drafting. Check your inbox for the link we sent.";
    if (err.status === 429) return "Too many AI requests in the last minute, try again shortly.";
  }
  return errorText(err);
}
const isUnverified403 = (err: unknown) => err instanceof ApiError && err.status === 403 && err.code === "email_not_verified";
/** True when the server will refuse AI work for this user (mirrors the backend rule: trial plan, verification required, address unverified). */
export const aiHeld = (me?: Me | null) =>
  !!me && me.subscription.status === "trialing" && me.user.email_verification_required && !me.user.email_verified;
const CHECK_HINT_ID = "check-hint";
/** T-443 F-7: "Check the claims" is step 2. It waits only while drafting is running; in any other case the button is enabled and the
 *  server's 409 (drafting_incomplete) explains what is missing. */
export function claimCheckReady(s: PackStatus | null): boolean {
  if (!s) return false;
  return !s.tasks.some((t) => t.kind === "draft" && (t.status === "queued" || t.status === "running"));
}
/** T-447 (reviewer S2): confirmed questions with no draft. The server answers 409 drafting_incomplete while there are any. */
export const undraftedCount = (reqs: Req[] | undefined) =>
  (reqs ?? []).filter((r) => r.kind === "question" && r.status === "confirmed" && r.drafted === false).length;
export function checkWaitReason(s: PackStatus | null, undrafted = 0): string {
  if (s && !claimCheckReady(s)) return "Step 1 is still running. Wait for it to finish.";
  if (s && undrafted > 0) return `${undrafted} confirmed question${undrafted === 1 ? " has" : "s have"} no draft yet. Run step 1 again to draft ${undrafted === 1 ? "it" : "them"}.`;
  return "Loading the pack...";
}
const AI_HINT = "Verify your email to use AI drafting.";
const AI_HINT_ID = "ai-hint";
const heldProps = (held: boolean) => (held ? { "aria-describedby": AI_HINT_ID } : {});
/** T-445 F-3: the check button is described by every hint that is on screen: the AI hold hint and/or the "wait for step 1" hint. */
export const checkDescribedBy = (held: boolean, checkReady: boolean): string | undefined =>
  [held ? AI_HINT_ID : null, checkReady ? null : CHECK_HINT_ID].filter(Boolean).join(" ") || undefined;
function AiHint({ held }: { held: boolean }) {
  return held ? <p id={AI_HINT_ID} className="mt-3 text-sm text-slate-700" data-testid="ai-hint">{AI_HINT}</p> : null;
}
const queryId = () => new URLSearchParams(window.location.search).get("id") ?? "";
const UUID = /^[0-9a-f-]{32,36}$/i;

// ---------- hooks ----------
export function useLoad<T>(load: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let alive = true;
    load().then((d) => { if (alive) { setData(d); setError(null); } }).catch((e) => { if (alive) setError(errorText(e)); });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);
  return { data, error, reload: useCallback(() => setTick((n) => n + 1), []) };
}

export const SAMPLE_BANNER = "Sample pack: the checklist was entered by hand, and the drafts and claim checks were recorded offline with a scripted stand-in, not by live AI. Start a real pack to see live results.";
/** T-393: which model wrote an AI draft, said honestly. The recorded sample and the offline stand-in are not live AI. */
export function draftModelLabel(d: Pick<Draft, "author" | "model">): string | null {
  if (d.author !== "ai" || !d.model) return null;
  if (/^scripted/i.test(d.model)) return "Recorded sample draft: written by an offline scripted stand-in, not by live AI.";
  if (d.model === "fake") return "Offline stand-in draft: not written by live AI.";
  return `Drafted by model: ${d.model}.`;
}
export function SampleBanner({ pack }: { pack?: Pack | null }) {
  return pack?.sample ? <Alert kind="info">{SAMPLE_BANNER}</Alert> : null;
}
export const POLL_MS = 3000;
export const POLL_MAX_MS = 15000;
export const POLL_MAX_TICKS = 200;
/** Polls while `active`: one request at a time (a timeout chain, not an interval), a pause that doubles after a failure up to
 * 15 s, and a hard stop after 200 ticks. `step` returns true to keep going; the first call is one pause after `active` turns on. */
export function usePoll(step: () => Promise<boolean>, active: boolean) {
  const ref = useRef(step);
  ref.current = step;
  useEffect(() => {
    if (!active) return;
    let stopped = false;
    let delay = POLL_MS;
    let ticks = 0;
    let timer: ReturnType<typeof setTimeout>;
    const run = async () => {
      let again = true;
      try { again = await ref.current(); delay = POLL_MS; } catch (err) {
        if (err instanceof ApiError && err.status >= 400 && err.status < 500) again = false; // signed out, or the pack is gone: retrying cannot help
        else delay = Math.min(delay * 2, POLL_MAX_MS);
      }
      ticks += 1;
      if (!stopped && again && ticks < POLL_MAX_TICKS) timer = setTimeout(run, delay);
    };
    timer = setTimeout(run, delay);
    return () => { stopped = true; clearTimeout(timer); };
  }, [active]);
}

/** `text` cut to at most `n` characters as a reader counts them (grapheme clusters: emoji, flags and combining marks stay whole), with "…" when cut. */
export function cutText(text: string, n: number): string {
  let parts: string[];
  const Seg = (Intl as { Segmenter?: new (l?: string, o?: { granularity: string }) => { segment(s: string): Iterable<{ segment: string }> } }).Segmenter;
  if (Seg) parts = Array.from(new Seg(undefined, { granularity: "grapheme" }).segment(text), (x) => x.segment);
  else parts = Array.from(text); // fallback: whole code points, so a surrogate pair is never split
  return parts.length > n ? parts.slice(0, n).join("") + "…" : text;
}

export type PackStatus = { pack: Pack; tasks: Task[]; now?: string };
export const isBusy = (s: PackStatus | null) =>
  !!s && (["extracting", "checking"].includes(s.pack.status) || s.tasks.some((t) => t.status === "queued" || t.status === "running"));

export const STATUS_LABEL: Record<string, string> = {
  uploaded: "Uploaded", extracting: "Finding requirements", review: "Checklist to review", drafting: "Drafting", checking: "Checking claims",
  ready: "Ready to sign off", signed: "Signed off", exported: "Exported",
};
const TASK_LABEL: Record<string, string> = { extract: "Finding requirements", draft: "Drafting answers", claimcheck: "Checking claims" };

// ---------- small pieces ----------
function Badge({ tone, children }: { tone: "amber" | "red" | "green" | "slate" | "blue"; children: ReactNode }) {
  const c = { amber: "bg-amber-100 text-amber-900 border-amber-300", red: "bg-red-100 text-red-900 border-red-300",
    green: "bg-green-100 text-green-900 border-green-300", slate: "bg-slate-100 text-slate-800 border-slate-300",
    blue: "bg-blue-100 text-blue-900 border-blue-300" }[tone];
  return <span className={`inline-block rounded border px-2 py-0.5 text-xs font-medium ${c}`}>{children}</span>;
}

function Title({ children, back }: { children: ReactNode; back?: { to: string; label: string } }) {
  return (
    <div className="mb-4">
      {back && <p className="mb-1 text-sm"><Link to={back.to}>{back.label}</Link></p>}
      <h1 className="text-2xl font-bold text-slate-900 wrap-anywhere">{children}</h1>
    </div>
  );
}

function NoId({ what }: { what: string }) {
  return (
    <div>
      <Title>{what}</Title>
      <Alert>There is nothing selected here. <Link to="/packs">Go to your tender packs</Link>.</Alert>
    </div>
  );
}

/** A task is claimed or heartbeats at least every few minutes; silence this long (5 minutes) means a worker stalled and the lease will lapse (B-5). */
export const SLOW_TASK_MS = 5 * 60_000;
/** `now` is the current time on the same clock as `t.updated_at`: the server's, taken from the status payload (T-411, L5). */
export const isSlowTask = (t: Task, now: number) => {
  const at = t.updated_at ? Date.parse(t.updated_at) : NaN;
  return Number.isFinite(at) && now - at > SLOW_TASK_MS;
};
/** The server's clock right now: the `now` it sent, moved on by the time that has passed here since it arrived. Falls back to this browser's clock. */
export const serverNow = (sentAt: string | undefined, receivedAt: number, clientNow: number) => {
  const sent = sentAt ? Date.parse(sentAt) : NaN;
  return Number.isFinite(sent) ? sent + Math.max(0, clientNow - receivedAt) : clientNow;
};
export const SLOW_TASK_TEXT = "This is taking longer than usual; it will retry automatically.";

function ProgressLine({ status }: { status: PackStatus | null }) {
  const [now, setNow] = useState(() => Date.now());
  const busy = !!status && isBusy(status);
  const receivedAt = useMemo(() => Date.now(), [status]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!busy) return;
    setNow(Date.now());
    const timer = setInterval(() => setNow(Date.now()), 15_000);
    return () => clearInterval(timer);
  }, [busy]);
  if (!status || !busy) return null;
  const live = status.tasks.find((t) => t.status === "queued" || t.status === "running");
  return (
    <Alert kind="info">
      {live ? TASK_LABEL[live.kind] ?? "Working" : STATUS_LABEL[status.pack.status]}… this page updates by itself.
      {live && live.status === "running" && isSlowTask(live, serverNow(status.now, receivedAt, now)) && <> {SLOW_TASK_TEXT}</>}
    </Alert>
  );
}

function FailedTask({ status }: { status: PackStatus | null }) {
  const failed = status && !isBusy(status) ? status.tasks[0] : null;
  if (!failed || failed.status !== "failed") return null;
  return <Alert>{failedTaskText(failed.kind, failed.error_code)}</Alert>;
}

const FAILED_REASON: Record<string, string> = {
  email_not_verified: "Confirm your email address, then run it again.",
  plan_required: "Your trial or plan has ended. Choose a plan, then run it again.",
  too_many_versions: "This answer already has the most saved versions allowed. Copy your text into a new question or start a new pack.",
  rate_limited: "Too many requests just now. Wait a minute, then run it again.",
  // T-468 F-2: the AI allowance ran out, so running it again straight away fails again; say when it resets (the "finished work is kept" suffix is added for drafts only, in failedTaskText)
  ai_daily_cap_reached: "You've used today's free-trial AI allowance. It resets at midnight (UTC); run it again then.",
  ai_cap_reached: "You've used this month's AI allowance. It resets on the 1st (UTC), or upgrade your plan.",
  ai_trial_pool_reached: "Free-trial AI is busy for today. It resets at midnight (UTC); run it again then.",
  ai_budget_reached: "The AI service is paused for now. Please try again later, or contact support if it keeps happening. Everything else still works.",
};

/** Codes that mean the model call timed out or could not be reached. "internal" (any other crash) is not one of them. */
const SLOW_CODES: ReadonlySet<string> = new Set(["timeout", "ai_unavailable"]);

const AI_LIMIT_CODES: ReadonlySet<string> = new Set(["ai_daily_cap_reached", "ai_cap_reached", "ai_trial_pool_reached", "ai_budget_reached"]);

/** Plain words for a failed task: known refusal codes get a reason, anything else keeps the generic text. */
export function failedTaskText(kind: string, code: string | null | undefined): string {
  const step = TASK_LABEL[kind] ?? kind;
  if (code === "too_many_versions") return `The last step (${step}) did not save a new draft. ${FAILED_REASON[code]}`;
  if (code && AI_LIMIT_CODES.has(code)) return `The last step (${step}) stopped early. ${FAILED_REASON[code]}${kind === "draft" ? " Answers already written are kept." : ""}`; // only a draft task writes answers
  if (code && FAILED_REASON[code]) return `The last step (${step}) did not run. ${FAILED_REASON[code]}`;
  if (code && SLOW_CODES.has(code)) return `The last step (${step}) did not finish: the AI service took too long to answer. You can run it again.`;
  if (code === "internal") return `The last step (${step}) did not finish: something went wrong on our side. Please try again; if it keeps happening, contact support.`;
  return `The last step (${step}) did not finish. You can run it again.`; // never show a raw internal code
}

/** Status of a pack, polled only while something is in progress. `onSettled` runs once when work stops. */
export function usePackStatus(packId: string, onSettled?: () => void) {
  const [status, setStatus] = useState<PackStatus | null>(null);
  const wasBusy = useRef(false);
  const settled = useRef(onSettled);
  settled.current = onSettled;
  const [error, setError] = useState(false);
  const fetchStatus = useCallback(async () => {
    const s = await api<PackStatus>(`/api/packs/${packId}/status`);
    setStatus(s);
    setError(false);
    return s;
  }, [packId]);
  useEffect(() => { if (UUID.test(packId)) fetchStatus().catch(() => setError(true)); }, [packId, fetchStatus]);
  const busy = isBusy(status);
  useEffect(() => {
    if (wasBusy.current && !busy) settled.current?.();
    wasBusy.current = busy;
  }, [busy]);
  usePoll(async () => isBusy(await fetchStatus()), busy);
  return { status, busy, error: error && !status, refresh: fetchStatus };
}

/** T-481 s2: words as the server counts them (backend tender/gate.py count_words): [E-n] markers dropped, then whitespace-separated
 * tokens that hold at least one letter or digit. */
const CITE_RE = /\[\s*E-[0-9]+(?:\s*[,;]\s*(?:E-)?[0-9]+)*\s*\]/g;
// B-488-1: JS `\s` is not Python's str.split() whitespace (it has U+FEFF, lacks U+0085 and U+001C-U+001F), so spell the Python set out.
const PY_SPACE = /[\t\n\v\f\r\u001c-\u001f \u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/;
export function countWords(text: string): number {
  return text.replace(CITE_RE, " ").split(PY_SPACE).filter((w) => /[\p{L}\p{N}]/u.test(w)).length;
}

/** T-481 s2: live count under the draft editor; over the limit it says what the limit blocks (saving is allowed, export is not). */
function EditCount({ text, limit }: { text: string; limit: number | null }) {
  const n = countWords(text);
  const over = limit != null && n > limit;
  return (
    <>
      {/* The running count is only the field's description; announcing it on every keystroke would spam screen readers. */}
      <p id="draft-text-count" data-testid="edit-count" className={`text-sm ${over ? "text-red-800 font-medium" : "text-slate-600"}`}>
        {n} word{n === 1 ? "" : "s"}{limit != null ? ` of ${limit}` : ""}
      </p>
      {/* Always mounted so the status region exists before the warning appears; it only changes when crossing the limit or the margin changes. */}
      <p role="status" className="text-sm font-medium text-red-800">
        {over && <span data-testid="over-limit-warning">Over the {limit}-word limit by {n - limit}. You can save, but the pack cannot be exported until this answer is within the limit.</span>}
      </p>
    </>
  );
}

/** T-481: edit controls stay hidden until the pack status loads, so say so when it cannot. */
function StatusError({ refresh }: { refresh: () => Promise<unknown> }) {
  const [retrying, setRetrying] = useState(false);
  const inFlight = useRef(false);
  const mounted = useRef(true);
  useEffect(() => () => { mounted.current = false; }, []);
  const retry = () => {
    if (inFlight.current) return;
    inFlight.current = true;
    setRetrying(true);
    refresh().catch(() => undefined).finally(() => { inFlight.current = false; if (mounted.current) setRetrying(false); });
  };
  return (
    <Alert>
      Could not load the pack status.{" "}
      <Button type="button" variant="secondary" busy={retrying} onClick={retry}>Retry</Button>
    </Alert>
  );
}

// ---------- /packs ----------
export function PacksPage({ me }: { me?: Me | null } = {}) {
  const { data, error, reload } = useLoad(() => api<{ packs: Pack[] }>("/api/packs"), []);
  const [title, setTitle] = useState("");
  const [buyer, setBuyer] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setProblem(null);
    let pack: Pack | null = null;
    try {
      pack = await api<Pack>("/api/packs", { method: "POST", body: { title, buyer } });
      if (file) {
        const form = new FormData();
        form.append("file", file);
        await api(`/api/packs/${pack.id}/documents`, { method: "POST", form });
      }
      navigate(`/pack?id=${pack.id}`);
    } catch (err) {
      setProblem(pack ? `The pack was created but the file was not uploaded: ${errorText(err)}` : errorText(err));
      if (pack) reload();
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <Title>Tender packs</Title>
      {error && <Alert>{error}</Alert>}
      <Card title="Your packs">
        {!data ? <p className="text-slate-600">Loading…</p> : data.packs.length === 0 ? (
          <div className="space-y-2" data-testid="packs-empty">
            <p className="text-slate-700">No packs yet. Start one below.</p>
            <h3 className="font-semibold text-slate-900">Your first task</h3>
            <ol className="list-decimal space-y-1 pl-5 text-sm text-slate-700">
              <li>Upload a tender document (PDF or Word with selectable text) in "Start a new pack" below.</li>
              <li>Then add your own evidence in the <Link to="/evidence">Evidence library</Link>. Drafts may only cite what is there.</li>
            </ol>
            <p className="text-sm text-slate-700">Just looking? The account owner can load a made-up firm and one recorded pack with "Try with sample data" below, or from the <Link to="/evidence">Evidence library</Link>.</p>
            <SampleDataAction me={me} />
          </div>
        ) : (
          <ul className="divide-y divide-slate-200">
            {data.packs.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                <div className="min-w-0 wrap-anywhere">
                  <Link to={`/pack?id=${p.id}`}>{p.title}</Link>
                  <p className="text-sm text-slate-600">{p.buyer || "No buyer named"}{p.deadline ? ` · deadline ${new Date(p.deadline).toLocaleDateString("en-GB")}` : ""}</p>
                </div>
                <Badge tone={["ready", "signed", "exported"].includes(p.status) ? "green" : "slate"}>{STATUS_LABEL[p.status] ?? p.status}</Badge>
              </li>
            ))}
          </ul>
        )}
      </Card>
      <Card title="Start a new pack">
        <form onSubmit={create} className="space-y-4">
          {problem && <Alert>{problem}</Alert>}
          <Field id="pack-title" label="Pack title" value={title} onChange={setTitle} maxLength={200} required />
          <Field id="pack-buyer" label="Buyer (council)" value={buyer} onChange={setBuyer} maxLength={200} />
          <div>
            <label htmlFor="pack-file" className="block text-sm font-medium text-slate-800">Tender document (PDF or Word, optional now)</label>
            <input id="pack-file" type="file" accept=".pdf,.docx" className="mt-1 block text-sm"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </div>
          <Button type="submit" busy={busy}>Create pack</Button>
        </form>
      </Card>
    </div>
  );
}

// ---------- /pack?id= ----------
export function PackPage({ me, onMeStale }: { me?: Me | null; onMeStale?: () => void } = {}) {
  const id = queryId();
  return UUID.test(id) ? <PackPageView key={id} id={id} me={me} onMeStale={onMeStale} /> : <NoId what="Tender pack" />;
}

function PackPageView({ id, me, onMeStale }: { id: string; me?: Me | null; onMeStale?: () => void }) {
  const held = aiHeld(me);
  const pack = useLoad(() => api<Pack>(`/api/packs/${id}`), [id]);
  const docs = useLoad(() => api<{ documents: Doc[] }>(`/api/packs/${id}/documents`), [id]);
  const reqs = useLoad(() => api<{ requirements: Req[] }>(`/api/packs/${id}/requirements`), [id]);
  const covId = ["drafting", "ready", "signed", "exported"].includes(pack.data?.status ?? "") ? id : "";
  const cov = useCoverageQuiet(covId);
  const reloadAll = () => { pack.reload(); docs.reload(); reqs.reload(); cov.reload(); };
  const attestedN = attestedCounts(cov.data);
  const flaggedFirst = flaggedRows(cov.data?.rows ?? [], attestedN);
  const { status, busy, refresh } = usePackStatus(id, reloadAll);
  // Also reload the requirements whenever the latest task's id or status changes, not only on busy -> idle.
  const latestTask = status?.tasks[0];
  const taskKey = latestTask ? `${latestTask.id}:${latestTask.status}` : "";
  const seenTaskKey = useRef<string | null>(null);
  useEffect(() => {
    if (status === null) return;
    if (seenTaskKey.current !== null && seenTaskKey.current !== taskKey) reqs.reload();
    seenTaskKey.current = taskKey;
  }, [status, taskKey]); // eslint-disable-line react-hooks/exhaustive-deps
  const [problem, setProblem] = useState<string | null>(null);
  const [working, setWorking] = useState(false);

  const act = async (path: string) => {
    setWorking(true);
    setProblem(null);
    try {
      await api(`/api/packs/${id}/${path}`, { method: "POST" });
      await refresh();
      if (path === "draft") reqs.reload(); // a fast task can finish without a poll ever seeing it busy: refresh the `drafted` flags now
    } catch (err) { setProblem(aiErrorText(err)); if (isUnverified403(err)) onMeStale?.(); }
    setWorking(false);
  };
  const upload = async (file: File | undefined) => {
    if (!file) return;
    setWorking(true);
    setProblem(null);
    try {
      const form = new FormData();
      form.append("file", file);
      await api(`/api/packs/${id}/documents`, { method: "POST", form });
      docs.reload();
    } catch (err) { setProblem(errorText(err)); }
    setWorking(false);
  };

  const p = status?.pack ?? pack.data;
  const state = p?.status ?? "";
  const hasDocs = (docs.data?.documents.length ?? 0) > 0;
  const undrafted = undraftedCount(reqs.data?.requirements);
  const checkReady = claimCheckReady(status) && undrafted === 0;
  const questions = (reqs.data?.requirements ?? []).filter((r) => r.kind === "question" && r.status === "confirmed");
  if (pack.error && !p) { // the pack did not load (not found, or another firm's): no actions to offer, only the error and the way back
    return (
      <div className="space-y-6">
        <Title back={{ to: "/packs", label: "All packs" }}>Tender pack</Title>
        <Alert>{pack.error}</Alert>
      </div>
    );
  }
  return (
    <div className="space-y-6">
      <Title back={{ to: "/packs", label: "All packs" }}>{p?.title ?? "Tender pack"}</Title>
      <SampleBanner pack={p} />
      {held && me && <VerifyBanner me={me} />}
      {pack.error && <Alert>{pack.error}</Alert>}
      {problem && <Alert>{problem}</Alert>}
      <ProgressLine status={status} />
      <FailedTask status={status} />
      {p && <p className="text-slate-700 wrap-anywhere">{p.buyer || "No buyer named"} · <Badge tone="blue">{STATUS_LABEL[state] ?? state}</Badge></p>}

      <Card title="Tender documents">
        {docs.data && docs.data.documents.length > 0 ? (
          <ul className="mb-4 list-disc pl-5 text-slate-800">
            {docs.data.documents.map((d) => <li key={d.id} className="wrap-anywhere">{d.filename} <span className="text-sm text-slate-600">({d.page_count} pages)</span></li>)}
          </ul>
        ) : <p className="mb-4 text-slate-700">No tender document yet.</p>}
        {!["signed", "exported"].includes(state) && (
          <div>
            <label htmlFor="tender-file" className="block text-sm font-medium text-slate-800">Add a tender document</label>
            <input id="tender-file" type="file" accept=".pdf,.docx" className="mt-1 block text-sm" disabled={working}
              onChange={(e) => { void upload(e.target.files?.[0]); e.target.value = ""; }} />
          </div>
        )}
      </Card>

      <Card title="Next step">
        <div className="flex flex-wrap gap-3">
          {["uploaded", "extracting", "review"].includes(state) && (
            <Button busy={working} disabled={busy || held || !hasDocs} {...heldProps(held)} onClick={() => act("extract")}>Find the requirements</Button>
          )}
          <Link to={`/checklist?id=${id}`} className="rounded-md border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-900 hover:bg-slate-100">Review the checklist</Link>
        </div>
        {!["drafting", "ready"].includes(state) && <div className="mt-3"><Link to={`/coverage?id=${id}`} className="rounded-md border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-900 hover:bg-slate-100">Coverage and sign-off</Link></div>}
        {["drafting", "ready"].includes(state) && (
          // T-445 F-4: numbers are written out (preflight removes list-style); role keeps list semantics in Safari
          <ol role="list" className="mt-4 space-y-3" aria-label="Steps, in order">
            <li className="flex flex-wrap items-center gap-3">
              <span aria-hidden="true" className="w-5 font-semibold text-slate-700">1.</span>
              <Button variant="secondary" busy={working} disabled={busy || held} {...heldProps(held)} onClick={() => act("draft")}>Draft the answers</Button>
            </li>
            <li className="flex flex-wrap items-center gap-3">
              <span aria-hidden="true" className="w-5 font-semibold text-slate-700">2.</span>
              <Button variant="secondary" busy={working} disabled={busy || held || !checkReady}
                aria-describedby={checkDescribedBy(held, checkReady)} onClick={() => act("check")}>Check the claims</Button>
              {/* T-457 L1: the wrapper is always rendered, so a screen reader announces the hint when it changes or goes away */}
              <span role="status" aria-live="polite">{!checkReady && <span id={CHECK_HINT_ID} data-testid="check-hint" className="text-sm text-slate-700">{checkWaitReason(status, undrafted)}</span>}</span>
            </li>
            <li className="flex flex-wrap items-center gap-3">
              <span aria-hidden="true" className="w-5 font-semibold text-slate-700">3.</span>
              <Link to={`/coverage?id=${id}`} className="rounded-md border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-900 hover:bg-slate-100">Coverage and sign-off</Link>
              {flaggedFirst.length > 0 && <Link to={`/draft?id=${flaggedFirst[0].requirement_id}`} className="rounded-md border border-red-300 bg-red-50 px-4 py-2 text-sm font-semibold text-red-900 hover:bg-red-100">Review flagged sentences ({flaggedFirst.reduce((n, r) => n + blockingCount(r, attestedN[r.requirement_id] ?? 0), 0)})</Link>}
            </li>
          </ol>
        )}
        <AiHint held={held && ["uploaded", "extracting", "review", "drafting", "ready"].includes(state)} />
        {!hasDocs && ["uploaded"].includes(state) && <p className="mt-3 text-sm text-slate-600">Upload the tender document to start.</p>}
      </Card>

      {questions.length > 0 && (
        <Card title="Questions">
          <ol role="list" className="space-y-2">
            {questions.map((r) => (
              <li key={r.id} className="flex items-start justify-between gap-3">
                <span className="text-slate-800"><strong>{r.ref || `Q${r.seq}`}</strong> <span dir="auto">{r.text.slice(0, 160)}{r.text.length > 160 ? "…" : ""}</span></span>
                <Link to={`/draft?id=${r.id}`}>Open answer</Link>
              </li>
            ))}
          </ol>
        </Card>
      )}
    </div>
  );
}

// ---------- /checklist?id= ----------
const KINDS = ["question", "mandatory", "deadline", "other"];
const FLAG_TEXT: Record<string, string> = {
  quote_unverified: "The quote could not be found in the document", limit_unverified: "Check the limit",
  limit_conflict: "Limits disagree", duplicate: "Possible duplicate", low_confidence: "Low confidence",
  text_truncated: "The question was cut at 4000 characters; read the original", cap_reached: "The checklist is full, so some items were not added",
  backstop_reached: "This pack has reached its overall item limit, so some items were not added",
  // Fallback only (T-453): pack_moved_on is a task note shown as the checklist Alert, not a row flag. Kept so every
  // runner.NOTE_CODES code has plain words (test_every_note_code_has_plain_english_flag_text_in_the_frontend).
  pack_moved_on: "An AI extraction finished after you confirmed the checklist, so its suggestions were not added",
};
const flagText = (f: string) => FLAG_TEXT[f] ?? f.replace(/_/g, " ");

function ReqRow({ r, locked, onChanged }: { r: Req; locked: boolean; onChanged: () => void }) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(r.text);
  const [kind, setKind] = useState(r.kind);
  const [limit, setLimit] = useState(r.word_limit?.toString() ?? "");
  const [problem, setProblem] = useState<string | null>(null);
  const patch = async (body: Record<string, unknown>) => {
    setProblem(null);
    try { await api(`/api/requirements/${r.id}`, { method: "PATCH", body }); setEditing(false); onChanged(); } catch (err) { setProblem(errorText(err)); }
  };
  return (
    <li className="rounded-md border border-slate-200 bg-white p-4" data-testid={`req-${r.seq}`}>
      <div className="flex flex-wrap items-center gap-2">
        <strong>{r.ref || `#${r.seq}`}</strong>
        <Badge tone="slate">{r.kind}</Badge>
        <Badge tone={r.status === "confirmed" ? "green" : "blue"}>{r.status}</Badge>
        {r.origin === "user" && <Badge tone="slate">added by you</Badge>}
        {r.edited && r.origin !== "user" && <Badge tone="slate">edited</Badge>}
        {r.word_limit && <span className="text-sm text-slate-600">{r.word_limit} words</span>}
        {r.marks != null && <span className="text-sm text-slate-600">{r.marks} marks</span>}
        {r.flags.map((f) => <Badge key={f} tone="amber">{flagText(f)}</Badge>)}
        {r.origin === "model" && !r.quote_verified && !r.flags.includes("quote_unverified") && <Badge tone="amber">Quote not verified</Badge>}
      </div>
      {editing ? (
        <div className="mt-3 space-y-3">
          <Field id={`t-${r.id}`} label="Requirement text" value={text} onChange={setText} multiline />
          <div className="flex gap-4">
            <div>
              <label htmlFor={`k-${r.id}`} className="block text-sm font-medium text-slate-800">Type</label>
              <select id={`k-${r.id}`} value={kind} onChange={(e) => setKind(e.target.value)} className="mt-1 rounded-md border border-slate-300 px-2 py-2">
                {KINDS.map((k) => <option key={k}>{k}</option>)}
              </select>
            </div>
            <Field id={`l-${r.id}`} label="Word limit" value={limit} onChange={setLimit} />
          </div>
          <div className="flex gap-2">
            <Button onClick={() => patch({ text, kind, word_limit: limit.trim() ? Number(limit) : null })}>Save</Button>
            <Button variant="secondary" onClick={() => setEditing(false)}>Cancel</Button>
          </div>
        </div>
      ) : (
        <>
          <p dir="auto" className="mt-2 whitespace-pre-wrap text-slate-900">{r.text}</p>
          {r.source_quote && <blockquote dir="auto" className="mt-2 border-s-4 border-slate-300 ps-3 text-sm text-slate-600">{r.source_quote}{r.source_page ? ` (${r.source_page_label === "page" ? "page" : "section"} ${r.source_page})` : ""}</blockquote>}
        </>
      )}
      {problem && <div className="mt-2"><Alert>{problem}</Alert></div>}
      {!editing && !locked && (
        <div className="mt-3 flex flex-wrap gap-2">
          {r.status !== "confirmed" && <Button variant="secondary" onClick={() => patch({ status: "confirmed" })}>Confirm</Button>}
          <Button variant="secondary" onClick={() => setEditing(true)}>Edit</Button>
          <Button variant="secondary" onClick={() => patch({ status: "removed" })}>Remove</Button>
        </div>
      )}
    </li>
  );
}

export function ChecklistPage() {
  const id = queryId();
  return UUID.test(id) ? <ChecklistPageView key={id} id={id} /> : <NoId what="Checklist" />;
}

/** Pack-level note when the last extraction dropped items because the checklist was full (T-261). */
export const capNoticeText = (n: number) =>
  `The checklist is full (${n} item${n === 1 ? "" : "s"}), so some items found in the tender were not added. Remove items you don't need and run extraction again.`;

export const backstopNoticeText =
  "This pack has reached its limit of stored items, including removed ones, so some items found in the tender were not added. Start a new pack for this tender if you need more.";

function ChecklistPageView({ id }: { id: string }) {
  const list = useLoad(() => api<{ requirements: Req[] }>(`/api/packs/${id}/requirements`), [id]);
  const { status, error: statusError, refresh } = usePackStatus(id, () => list.reload());
  const [text, setText] = useState("");
  const [kind, setKind] = useState("question");
  const [limit, setLimit] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [confirmed, setConfirmed] = useState<string | null>(null);
  const locked = !status || ["signed", "exported"].includes(status.pack.status); // T-481: not loaded yet counts as locked
  const rows = list.data?.requirements ?? [];

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    setProblem(null);
    try {
      await api(`/api/packs/${id}/requirements`, { method: "POST", body: { text, kind, word_limit: limit.trim() ? Number(limit) : null } });
      setText(""); setLimit("");
      list.reload();
    } catch (err) { setProblem(errorText(err)); }
  };
  const [confirming, setConfirming] = useState(false); // drives the button's busy look only
  const inFlight = useRef(false); // the real guard: a ref changes at once, state only after a re-render
  const confirmAll = async () => {
    if (inFlight.current) return; // a double click must send one request
    inFlight.current = true;
    setConfirming(true);
    setProblem(null);
    try {
      const res = await api<{ confirmed: number }>(`/api/packs/${id}/confirm`, { method: "POST" });
      setConfirmed(`Checklist confirmed (${res.confirmed} item${res.confirmed === 1 ? "" : "s"} newly confirmed). You can draft answers now.`);
      list.reload();
      await refresh();
    } catch (err) { setProblem(errorText(err)); }
    finally { inFlight.current = false; setConfirming(false); }
  };
  const flagged = rows.filter((r) => r.flags.length > 0).length;
  const lastExtract = status && !isBusy(status) ? status.tasks.find((t) => t.kind === "extract") : undefined;
  const noteCode = lastExtract?.status === "done" ? lastExtract.error_code : null;
  // pack_moved_on only matters until drafting has produced answers (T-446): hide it once any requirement is drafted.
  const hasDrafts = rows.some((r) => r.drafted === true);

  return (
    <div className="space-y-6">
      <Title back={{ to: `/pack?id=${id}`, label: "Back to the pack" }}>Checklist</Title>
      <SampleBanner pack={status?.pack} />
      <ProgressLine status={status} />
      {noteCode === "cap_reached" && <Alert kind="info">{capNoticeText(rows.filter((r) => r.status !== "removed").length)}</Alert>}
      {noteCode === "backstop_reached" && <Alert kind="info">{backstopNoticeText}</Alert>}
      {noteCode === "pack_moved_on" && !hasDrafts && <Alert kind="info">An AI extraction finished after you confirmed the checklist, so its suggestions were not added. Your items are unchanged.</Alert>}
      {list.error && <Alert>{list.error}</Alert>}
      {statusError && <StatusError refresh={refresh} />}
      {problem && <Alert>{problem}</Alert>}
      {confirmed && <Alert kind="success">{confirmed}</Alert>}
      {flagged > 0 && <Alert kind="info">{flagged} item{flagged === 1 ? " has" : "s have"} an amber flag. Check those against the tender document before you confirm.</Alert>}
      {!list.data ? <p className="text-slate-600">Loading…</p> : rows.length === 0 ? (
        <div className="space-y-2" data-testid="checklist-empty">
          <p className="text-slate-700">No requirements yet. Run the extraction from the pack page, or add them by hand below.</p>
          <p className="text-sm text-slate-700">Upload a tender document on the pack page first, then choose "Find the requirements". The checklist lists every question, word limit and pass/fail item it finds. You check it and confirm it before any drafting.</p>
        </div>
      ) : (
        <ul className="space-y-3">{rows.map((r) => <ReqRow key={`${r.id}-${r.status}-${r.text}`} r={r} locked={locked} onChanged={list.reload} />)}</ul>
      )}
      {!locked && rows.length > 0 && <Button busy={confirming} onClick={confirmAll}>Confirm the checklist</Button>}
      {!locked && (
        <Card title="Add a requirement">
          <form onSubmit={add} className="space-y-3">
            <Field id="new-text" label="Requirement text" value={text} onChange={setText} multiline required />
            <div className="flex gap-4">
              <div>
                <label htmlFor="new-kind" className="block text-sm font-medium text-slate-800">Type</label>
                <select id="new-kind" value={kind} onChange={(e) => setKind(e.target.value)} className="mt-1 rounded-md border border-slate-300 px-2 py-2">
                  {KINDS.map((k) => <option key={k}>{k}</option>)}
                </select>
              </div>
              <Field id="new-limit" label="Word limit" value={limit} onChange={setLimit} />
            </div>
            <Button type="submit">Add requirement</Button>
          </form>
        </Card>
      )}
    </div>
  );
}

// ---------- /evidence ----------
const CATEGORY_LABEL: Record<string, string> = {
  policy: "Policy", case_study: "Case study", accreditation: "Accreditation", social_value: "Social value", company_facts: "Company facts", past_bid: "Past bid",
};

type UploadResult = { name: string; state: "waiting" | "uploading" | "done" | "refused" | "not_uploaded"; passages?: number; message?: string };
/** T-442: seconds to wait before retrying a file the server could not read yet (Retry-After 5 / 30 s, capped at 10 s). `scale` lets tests skip the wait. */
export const uploadWait = { scale: 1 };
const BUSY_WAIT_S: Record<string, number> = { busy: 5, tenant_busy: 10 };
const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const EVIDENCE_TYPE = /\.(pdf|docx|txt|md)$/i;

/** T-381, T-393: an owner with an empty library can load the fictional Harrowmere evidence and one recorded pack. No AI runs.
 * Shared by the empty Evidence library and the empty Packs page; both call the same endpoint. */
export function SampleDataAction({ me, onProblem, onStart }: { me?: Me | null; onProblem?: (m: string | null) => void; onStart?: () => void }) {
  const [loading, setLoading] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  if (!me || me.user.role !== "owner") return null;
  const load = async () => {
    setLoading(true); setProblem(null); onProblem?.(null); onStart?.();
    try {
      const res = await api<{ pack_id: string }>("/api/sample-data", { method: "POST" });
      navigate(`/pack?id=${res.pack_id}`);
      return;
    } catch (err) { setProblem(errorText(err)); onProblem?.(errorText(err)); }
    setLoading(false);
  };
  return (
    <div data-testid="sample-data-action">
      <p className="mb-2 text-sm text-slate-700">Want to see how it works first? Load a made-up firm (Harrowmere Facilities Ltd, fictional), its evidence library and one tender pack with a hand-entered checklist and some drafts and claim checks recorded offline with a scripted stand-in (not live AI). Nothing is sent to an AI, and you can delete it all afterwards.</p>
      <Button type="button" variant="secondary" busy={loading} onClick={load}>Try with sample data</Button>
      {problem && !onProblem && <Alert>{problem}</Alert>}
    </div>
  );
}

export function EvidencePage({ me }: { me?: Me | null } = {}) {
  const { data, error, reload } = useLoad(() => api<{ documents: Doc[] }>("/api/evidence/documents"), []);
  const [category, setCategory] = useState("policy");
  const [problem, setProblem] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [working, setWorking] = useState(false);
  const [confirming, setConfirming] = useState<string | null>(null);

  // T-442: many files at once (multi-select or drag and drop), uploaded one after another against the per-file endpoint.
  // One at a time on purpose: the server parses one file per tenant at a time (a second request would get tenant_busy).
  const [picked, setPicked] = useState<File[]>([]);
  const [results, setResults] = useState<UploadResult[]>([]);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const drag = useRef(0);
  const choose = (files: File[], fromDrop = false) => { if (fromDrop && fileInput.current) fileInput.current.value = ""; setPicked(files); setResults([]); setProblem(null); setNotice(null); };

  const cancelled = useRef(false);
  useEffect(() => { cancelled.current = false; return () => { cancelled.current = true; }; }, []);
  // A file dropped outside the zone would make the browser open it and leave the app: stop that while this page is shown.
  useEffect(() => {
    const stop = (e: Event) => e.preventDefault();
    window.addEventListener("dragover", stop); window.addEventListener("drop", stop);
    return () => { window.removeEventListener("dragover", stop); window.removeEventListener("drop", stop); };
  }, []);

  const upload = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (picked.length === 0) { setProblem("Choose a file first."); return; }
    setWorking(true); setProblem(null); setNotice(null);
    const files = picked;
    const out: UploadResult[] = files.map((f) => ({ name: f.name, state: "waiting" }));
    const show = () => { if (!cancelled.current) setResults([...out]); };
    show();
    let passages = 0, added = 0, refused = 0, lastProblem: string | null = null, stopped: string | null = null;
    const send = async (file: File) => {
      const form = new FormData();
      form.append("file", file);
      form.append("category", category);
      return api<{ passages: number }>("/api/evidence/documents", { method: "POST", form });
    };
    for (let i = 0; i < files.length; i++) {
      if (cancelled.current) return; // the page was left: stop quietly, nothing more is sent
      out[i] = { name: files[i].name, state: "uploading" }; show();
      try {
        if (!EVIDENCE_TYPE.test(files[i].name)) throw new Error("That file type is not supported. Use PDF, Word (.docx), text (.txt) or Markdown (.md).");
        let res: { passages: number };
        try { res = await send(files[i]); }
        catch (err) {
          const wait = err instanceof ApiError && err.status === 503 ? BUSY_WAIT_S[err.code] : undefined;
          if (wait === undefined) throw err;
          await sleep(wait * 1000 * uploadWait.scale); // the server was busy reading another file: wait, then one more try
          if (cancelled.current) return;
          res = await send(files[i]);
        }
        passages += res.passages; added += 1;
        out[i] = { name: files[i].name, state: "done", passages: res.passages };
      } catch (err) {
        const message = err instanceof ApiError ? errorText(err) : err instanceof Error ? err.message : errorText(err);
        lastProblem = message; refused += 1;
        out[i] = { name: files[i].name, state: "refused", message };
        const status = err instanceof ApiError ? err.status : 0;
        const why = status === 429 ? "the upload limit was reached" : status === 401 ? "your session ended" : status === 503 && err instanceof ApiError && BUSY_WAIT_S[err.code] !== undefined ? "the server is still busy reading a file" : null;
        if (why) { // the rest would be refused too: stop and say which files were not uploaded
          for (let j = i + 1; j < files.length; j++) out[j] = { name: files[j].name, state: "not_uploaded", message: `Not uploaded: ${why}.` };
          const left = files.length - i - 1;
          stopped = `${message} ${left > 0 ? `${left} file${left === 1 ? " was" : "s were"} not uploaded (listed below).` : ""}`.trim();
          show();
          break;
        }
      }
      show();
    }
    if (cancelled.current) return;
    show();
    if (stopped) setProblem(stopped);
    if (files.length === 1) {
      if (added === 1) setNotice(`Added: ${passages} passage${passages === 1 ? "" : "s"} are now available to cite.`);
      else if (lastProblem && !stopped) setProblem(lastProblem);
    } else if (added > 0) {
      const notAdded = files.length - added;
      setNotice(`Added ${added} of ${files.length} files: ${passages} passage${passages === 1 ? "" : "s"} are now available to cite.${notAdded > 0 ? ` ${notAdded} file${notAdded === 1 ? " was" : "s were"} not added (see below).` : ""}`);
    } else if (lastProblem && !stopped) setProblem(`None of the ${files.length} files were added.`);
    if (added > 0) { if (fileInput.current) fileInput.current.value = ""; setPicked([]); reload(); }
    setWorking(false);
  };
  const remove = async (id: string) => {
    setProblem(null); setNotice(null);
    try {
      await api(`/api/documents/${id}`, { method: "DELETE" });
      setConfirming(null);
      setNotice("Removed. Answers that cited it need checking again.");
      reload();
    } catch (err) { setProblem(errorText(err)); }
  };

  return (
    <div className="space-y-6">
      <Title>Evidence library</Title>
      {aiHeld(me) && me && <VerifyBanner me={me} />}
      <p className="text-slate-700">Your own policies, case studies and accreditations. Drafts may only cite what is here.</p>
      {error && <Alert>{error}</Alert>}
      {problem && <Alert>{problem}</Alert>}
      {notice && <Alert kind="success">{notice}</Alert>}
      <Card title="Add evidence">
        <form onSubmit={upload} className="space-y-4">
          <div
            data-testid="evidence-dropzone"
            onDragEnter={() => { drag.current += 1; setDragging(true); }}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => { drag.current = Math.max(0, drag.current - 1); if (drag.current === 0) setDragging(false); }}
            onDrop={(e) => { e.preventDefault(); drag.current = 0; setDragging(false); if (!working) choose(Array.from(e.dataTransfer?.files ?? []), true); }}
            className={`rounded-md border-2 border-dashed p-4 ${dragging ? "border-blue-600 bg-blue-50" : "border-slate-300"}`}>
            <label htmlFor="evidence-file" className="block text-sm font-medium text-slate-800">Files (PDF, Word, text or Markdown)</label>
            <input id="evidence-file" name="evidence-file" ref={fileInput} type="file" multiple accept=".pdf,.docx,.txt,.md" disabled={working} aria-describedby="evidence-file-hint"
              onChange={(e) => choose(Array.from(e.currentTarget.files ?? []))} className="mt-1 block text-sm" />
            <p id="evidence-file-hint" className="mt-1 text-sm text-slate-600">Select several files, or drop them here. They upload one after another with the category below.</p>
            <p className="mt-2 text-sm text-slate-800" role="status" aria-live="polite" data-testid="evidence-picked">{picked.length > 0 && results.length === 0 ? `${picked.length} file${picked.length === 1 ? "" : "s"} chosen.` : ""}</p>
          </div>
          <div>
            <label htmlFor="evidence-category" className="block text-sm font-medium text-slate-800">Category</label>
            <select id="evidence-category" value={category} onChange={(e) => setCategory(e.target.value)} className="mt-1 rounded-md border border-slate-300 px-2 py-2">
              {Object.entries(CATEGORY_LABEL).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </div>
          <Button type="submit" busy={working}>Upload</Button>
        </form>
        {results.length > 0 && (
          <ul className="mt-4 divide-y divide-slate-200 text-sm" data-testid="evidence-results" aria-live="polite">
            {results.map((r, i) => (
              <li key={`${i}-${r.name}`} className="flex flex-wrap gap-2 py-2">
                <span className="min-w-0 wrap-anywhere font-medium">{r.name}</span>
                <span className={r.state === "done" ? "text-green-800" : r.state === "refused" || r.state === "not_uploaded" ? "text-red-800" : "text-slate-600"}>
                  {r.state === "waiting" ? "Waiting" : r.state === "uploading" ? "Uploading…" : r.state === "done" ? `Added (${r.passages} passage${r.passages === 1 ? "" : "s"})` : r.message}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
      <Card title="In your library">
        {!data ? <p className="text-slate-600">Loading…</p> : data.documents.length === 0 ? (
          <div className="space-y-3">
            <p className="text-slate-700">Nothing here yet.</p>
            <div data-testid="evidence-empty">
              <p className="text-sm text-slate-700">Upload your firm's own documents with "Add evidence" above: policies, case studies, accreditations, social value commitments and past bids (PDF, Word, text or Markdown). You can add many files at once. Each passage gets a number like [E-1]. The drafter may only answer from these passages, so a thin library means more NEEDS FIRM INPUT gaps.</p>
            </div>
            <SampleDataAction me={me} onProblem={setProblem} onStart={() => setNotice(null)} />
          </div>
        ) : (
          <ul className="divide-y divide-slate-200">
            {data.documents.map((d) => (
              <li key={d.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                <span className="min-w-0 wrap-anywhere">{d.filename} <Badge tone="slate">{CATEGORY_LABEL[d.category ?? ""] ?? d.category ?? "Other"}</Badge> <span className="text-sm text-slate-600">{d.page_count} page{d.page_count === 1 ? "" : "s"}</span></span>
                {confirming === d.id ? (
                  <span className="flex items-center gap-2 text-sm">
                    Remove it? Answers that cite it will need checking again. The text is kept for up to 90 days for the audit trail, and longer while an exported pack cites it.
                    <Button variant="danger" onClick={() => remove(d.id)}>Yes, remove</Button>
                    <Button variant="secondary" onClick={() => setConfirming(null)}>Keep</Button>
                  </span>
                ) : <Button variant="secondary" onClick={() => setConfirming(d.id)} aria-label={`Remove ${d.filename}`}>Remove</Button>}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

// ---------- /draft?id= (id is the question) ----------
const VERDICT: Record<string, { label: string; tone: "green" | "red" | "amber" }> = {
  supported: { label: "Supported", tone: "green" }, unsupported: { label: "Unsupported", tone: "red" },
  contradicted: { label: "Contradicted", tone: "red" }, unchecked: { label: "Not checked", tone: "amber" },
  opinion: { label: "Opinion — not checked", tone: "amber" },
};
const BLOCKING = (v: string) => v !== "supported" && v !== "opinion"; // T-291: an opinion is shown to the signer, not blocked
const verdictOf = (v: string) => VERDICT[v] ?? { label: v, tone: "amber" as const };

/** The answer with [E-n] markers shown as chips and every non-supported claim span marked. */
export function AnswerText({ text, claims, carried = [] }: { text: string; claims: Claim[]; carried?: Claim[] }) {
  const marks: { a: number; b: number; tone: string; old?: boolean }[] = [];
  for (const [list, old] of [[claims, false], [carried, true]] as const) {
    for (const c of list) {
      if (c.verdict === "supported" || !c.span) continue;
      const a = text.indexOf(c.span);
      if (a >= 0 && !marks.some((m) => a < m.b && a + c.span.length > m.a)) marks.push({ a, b: a + c.span.length, tone: c.verdict, old });
    }
  }
  marks.sort((x, y) => x.a - y.a);
  const parts: ReactNode[] = [];
  const chips = (s: string, key: string) => s.split(/(\[\s*E-[0-9]+(?:\s*[,;]\s*(?:E-)?[0-9]+)*\s*\])/).map((piece, i) =>
    /^\[\s*E-[0-9]+(?:\s*[,;]\s*(?:E-)?[0-9]+)*\s*\]$/.test(piece) ? <span key={`${key}-${i}`} className="rounded bg-blue-100 px-1 text-xs font-semibold text-blue-900">{piece}</span> : piece);
  let at = 0;
  marks.forEach((m, i) => {
    if (m.a > at) parts.push(<span key={`p${i}`}>{chips(text.slice(at, m.a), `p${i}`)}</span>);
    parts.push(<mark key={`m${i}`} data-verdict={m.tone} {...(m.old ? { "data-carried": "true", title: "from the last check" } : {})} className={m.old ? `underline decoration-dotted ${m.tone === "unchecked" ? "bg-amber-100 decoration-amber-700" : "bg-red-100 decoration-red-700"}` : m.tone === "unchecked" || m.tone === "opinion" ? "bg-amber-200" : "bg-red-200"}>{chips(text.slice(m.a, m.b), `m${i}`)}</mark>);
    at = m.b;
  });
  parts.push(<span key="end">{chips(text.slice(at), "end")}</span>);
  return <p dir="auto" className="whitespace-pre-wrap leading-relaxed text-slate-900" data-testid="answer-text">{parts}</p>;
}

// ---------- T-443 F-9: flag-first review helpers (pure, unit-tested) ----------
const MARKERS = String.raw`(?:[ \t]*\[\s*E-[0-9]+(?:\s*[,;]\s*(?:E-)?[0-9]+)*\s*\])*`;
const CLOSERS = String.raw`["')”’\]]*`;
const ABBREVIATIONS = new Set(["e.g", "i.e", "nos", "mr", "mrs", "ms", "dr", "vs", "approx", "cf"]); // always an abbreviation
/** Words that can also end a sentence ("within 30 min.", "We answered no."): a stop after them counts as an abbreviation only when the next word starts lower case or with a digit. */
const SOFT_ABBREVIATIONS = new Set(["no", "min", "max", "st", "est", "co", "ref", "fig", "etc", "inc", "ltd", "plc"]);
/** A single capital before a stop is a label, not an initial, after these words ("Appendix A.", "Plan B."). */
const LABEL_WORDS = new Set(["appendix", "annex", "schedule", "lot", "plan", "part", "section", "option", "table", "figure", "item", "group", "class", "grade", "tier", "level", "vitamin", "type", "category", "phase", "stage", "package", "zone", "area", "site", "block", "wing", "unit", "form", "volume", "chapter", "clause", "exhibit", "attachment", "document", "sheet", "page", "band", "bay", "grid"]);
/**
 * What the full stop at index `i` is: "no" = a sentence end, "yes" = part of a known abbreviation ("e.g.", "Ltd.", "No.") or a
 * capital initial ("by J. Smith"), "maybe" = cannot tell. "maybe" only arises for a single capital letter before a capitalised
 * word when the word before the letter is itself capitalised or a number ("Region B. Our", "Zone 3 B. Our", "John J. Smith"):
 * that is either a label that ends the sentence or a middle initial. Rule (T-450): a single capital after a lower-case word,
 * or at the start of the text, is an initial; after a word in LABEL_WORDS it ends the sentence; after any other capitalised
 * word or number it is unknown. Callers treat "maybe" as not a stop (nothing is split) and withhold one-click edits.
 */
type StopKind = "yes" | "no" | "maybe";
function abbreviationStop(text: string, i: number): StopKind {
  if (text[i] !== ".") return "no";
  const m = /([\p{L}][\p{L}.]*)$/u.exec(text.slice(Math.max(0, i - 8), i));
  if (!m) return "no";
  const word = m[1].toLowerCase();
  if (ABBREVIATIONS.has(word)) return "yes";
  if (SOFT_ABBREVIATIONS.has(word)) return /^\s+[\p{Ll}\p{N}]/u.test(text.slice(i + 1, i + 4)) ? "yes" : "no";
  if (/^\p{Lu}$/u.test(m[1]) && /^\s+\p{Lu}/u.test(text.slice(i + 1, i + 4))) {
    const prev = /([\p{L}\p{N}]+)[,;]?\s+$/u.exec(text.slice(Math.max(0, i - 20), i - 1)); // the word before the letter
    if (!prev) return "yes";
    const w = prev[1];
    if (LABEL_WORDS.has(w.toLowerCase())) return "no";
    return /^\p{Ll}/u.test(w) ? "yes" : "maybe";
  }
  return "no";
}
/** Index of the last . ! ? in a run of stops that starts at `from` (the stop that decides abbreviation handling). */
const stopRunEnd = (text: string, from: number) => { let i = from; while (/[.!?\u061f\u0964\u3002\uff01\uff1f]/.test(text[i + 1] ?? "")) i++; return i; };
/** Sentence stops: Latin, Arabic and Devanagari ones need whitespace after them; CJK full-width ones do not. */
const BACK_STOP = String.raw`[.!?\u061f\u0964]+${CLOSERS}${MARKERS}[ \t]+|[\u3002\uff01\uff1f]+${CLOSERS}${MARKERS}[ \t]*`;
const FWD_STOP = String.raw`[.!?\u061f\u0964]+${CLOSERS}(?=\s|$|\[)|[\u3002\uff01\uff1f]+${CLOSERS}`;
const CJK_END = /[\u3000-\u9fff\uff00-\uffef]$/;

/**
 * The sentence that holds `span`: `{start, end}` into `text` (end exclusive), or null when the span is not in the text.
 * Finds the span like AnswerText does (first indexOf), then widens it to the sentence: back to just after the previous
 * . ! ? (and any [E-n] markers after it) followed by whitespace, or to the previous newline, or the start; forward to the
 * next . ! ? plus any [E-n] markers right after it, or to the newline, or the end. A newline always ends a sentence.
 * Limits: a full stop after an abbreviation that is not in the short built-in lists (Dr, e.g., Ltd, No., initials...) is read as
 * a sentence end, and so is a stop inside a quotation. Text with no stops is one sentence per line. The user sees the exact
 * sentence before anything is saved, and the server re-checks the new version anyway.
 */
export function sentenceAround(text: string, span: string): { start: number; end: number } | null {
  const r = locateSentence(text, span);
  return r ? { start: r.start, end: r.end } : null;
}
/** Like sentenceAround, plus `doubt`: true when a full stop on the way to either edge could not be classified (see abbreviationStop). */
export function locateSentence(text: string, span: string): { start: number; end: number; doubt: boolean } | null {
  if (!span) return null;
  let doubt = false;
  const a = text.indexOf(span);
  if (a < 0) return null;
  const b = a + span.length;
  let start = 0;
  const back = new RegExp(String.raw`${BACK_STOP}|\n[ \t]*`, "g");
  const before = text.slice(0, a);
  for (let m = back.exec(before); m; m = back.exec(before)) {
    if (m[0][0] !== "\n") {
      const k = abbreviationStop(text, stopRunEnd(before, m.index)); // full text: the word after the stop may be the span itself
      if (k === "maybe") doubt = true;
      if (k !== "no") continue;
    }
    doubt = false; // a sure sentence start: earlier doubts no longer matter
    start = m.index + m[0].length;
  }
  const nl = text.indexOf("\n", b);
  const lineEnd = nl < 0 ? text.length : nl;
  let end = lineEnd;
  const own = /[.!?\u061f\u0964\u3002\uff01\uff1f]+["')\u201d\u2019\]]*$/.exec(span); // the span already ends with its own full stop
  const ownKind = own ? abbreviationStop(text, b - own[0].length + stopRunEnd(own[0], 0)) : "yes";
  if (own && ownKind === "no") end = b;
  else {
    if (ownKind === "maybe") doubt = true;
    const fwd = new RegExp(FWD_STOP, "g");
    fwd.lastIndex = b;
    for (let m = fwd.exec(text); m && m.index < lineEnd; m = fwd.exec(text)) {
      const k = abbreviationStop(text, stopRunEnd(text, m.index));
      if (k === "maybe") doubt = true;
      if (k !== "no") continue;
      end = m.index + m[0].length;
      break;
    }
  }
  if (end < lineEnd) end += new RegExp(`^${MARKERS}`).exec(text.slice(end, lineEnd))![0].length;
  return { start, end: Math.min(end, lineEnd), doubt };
}

/** Joins the text either side of a cut or rewritten sentence: no doubled spaces, no blank line left behind, other paragraphs untouched. */
function joinAround(before: string, middle: string, after: string): string {
  const b = before.replace(/[ \t]+$/, "");
  const a = after.replace(/^[ \t]+/, "");
  if (middle) return `${b}${b === "" || /\n$/.test(b) ? "" : " "}${middle}${a === "" || /^\n/.test(a) ? "" : " "}${a}`;
  if (b.trim() === "") return a.replace(/^\s+/, "");
  if (a.trim() === "") return b.replace(/\s+$/, "");
  const nb = /\n*$/.exec(b)![0].length;
  const na = /^\n*/.exec(a)![0].length;
  if (nb === 0 && na === 0) return `${b}${CJK_END.test(b) ? "" : " "}${a}`; // the cut was mid-line: close the gap with one space
  return `${b.slice(0, b.length - nb)}${"\n".repeat(Math.max(nb, na))}${a.slice(na)}`; // the cut emptied a line: keep one paragraph gap
}

/** The text with the sentence around `span` removed, or null when the span is not found. */
export function removeSentence(text: string, span: string): string | null {
  const r = sentenceAround(text, span);
  return r ? joinAround(text.slice(0, r.start), "", text.slice(r.end)) : null;
}
/** The text with the sentence around `span` replaced by `replacement` (trimmed), or null when the span is not found. */
export function replaceSentence(text: string, span: string, replacement: string): string | null {
  const r = sentenceAround(text, span);
  return r ? joinAround(text.slice(0, r.start), replacement.trim(), text.slice(r.end)) : null;
}

/** Number of blocking (not supported, not opinion) claims in a coverage row. */
export const blockingCount = (row: { claims: Record<string, number> }, attested = 0) =>
  Math.max(0, Object.entries(row.claims ?? {}).reduce((n, [verdict, k]) => n + (BLOCKING(verdict) ? k : 0), 0) - attested);
/** T-450: attested claims per answer (requirement id), from the coverage data. An attested sentence is not a flagged one any more. */
export type AttestedCounts = Record<string, number>;
export function attestedCounts(c: { attestable?: Attestable[] } | null | undefined): AttestedCounts {
  const out: AttestedCounts = {};
  for (const a of c?.attestable ?? []) if (a.attestation_id) out[a.requirement_id] = (out[a.requirement_id] ?? 0) + 1;
  return out;
}
/** Answers with flagged sentences, in question order. */
export const flaggedRows = <R extends { requirement_id?: string; seq: number; claims: Record<string, number> }>(rows: R[], attested: AttestedCounts = {}): R[] =>
  rows.filter((r) => blockingCount(r, attested[r.requirement_id ?? ""] ?? 0) > 0).sort((x, y) => x.seq - y.seq);
/** The next answer to review after `currentId` (by seq, wrapping round to earlier ones) and how many other answers are flagged. */
export function nextToReview<R extends { requirement_id: string; seq: number; claims: Record<string, number> }>(rows: R[], currentId: string, attested: AttestedCounts = {}): { row: R | null; left: number } {
  const queue = flaggedRows(rows, attested).filter((r) => r.requirement_id !== currentId);
  const cur = rows.find((r) => r.requirement_id === currentId);
  const after = cur ? queue.find((r) => r.seq > cur.seq) : undefined;
  return { row: after ?? queue[0] ?? null, left: queue.length };
}

/** Coverage for a pack, loaded quietly: a failure only means no review shortcuts are shown. */
function useCoverageQuiet(packId: string) {
  return useLoad(() => packId ? api<Coverage>(`/api/packs/${packId}/coverage`).catch(() => null) : Promise.resolve(null), [packId]);
}

type DraftReply = { requirement: Req; draft: Draft | null; versions: { version: number; author: string; word_count: number }[] };

export function DraftPage({ me, onMeStale }: { me?: Me | null; onMeStale?: () => void } = {}) {
  const id = queryId();
  return UUID.test(id) ? <DraftPageView key={id} id={id} me={me} onMeStale={onMeStale} /> : <NoId what="Answer" />;
}

function DraftPageView({ id, me, onMeStale }: { id: string; me?: Me | null; onMeStale?: () => void }) {
  const held = aiHeld(me);
  const data = useLoad(() => api<DraftReply>(`/api/requirements/${id}/draft`), [id]);
  const claims = useLoad(() => api<{ draft_version: number | null; checked: boolean; claims: Claim[] }>(`/api/requirements/${id}/claims`), [id]);
  const citedKey = (data.data?.draft?.cited_ids ?? []).join(",");
  const passages = useLoad(() => citedKey ? api<{ passages: Passage[] }>(`/api/evidence/passages?ids=${citedKey}`) : Promise.resolve({ passages: [] }), [citedKey]);
  const packId = data.data?.requirement.pack_id ?? "";
  const cov = useCoverageQuiet(packId);
  const { status, busy, error: statusError, refresh } = usePackStatus(packId, () => { data.reload(); claims.reload(); cov.reload(); });
  const [editing, setEditing] = useState(false);
  const [lostText, setLostText] = useState<string | null>(null); // B-488-2: unsaved text from an editor closed by a sign-off elsewhere
  const [text, setText] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [working, setWorking] = useState(false);
  const [carried, setCarried] = useState<Claim[] | null>(null); // all claims from the last check (minus the fixed one), kept while the fixed version is unchecked
  const [awaiting, setAwaiting] = useState<number | null>(null); // draft version just fixed: no more one-click fixes until the new version has loaded
  const [fixed, setFixed] = useState(false);
  const [rewriting, setRewriting] = useState<number | null>(null);
  const [rewriteText, setRewriteText] = useState("");
  const [refocus, setRefocus] = useState<number | null>(null); // Cancel in Rewrite: put focus back on that sentence's Rewrite button
  const [lost, setLost] = useState<number | null>(null);
  const noteRef = useRef<HTMLDivElement>(null);
  const focusNote = useRef(false);

  const d = data.data?.draft ?? null;
  const req = data.data?.requirement;
  const locked = !status || ["signed", "exported"].includes(status.pack.status); // T-481: not loaded yet counts as locked
  // `unsaved`: the text this action tried to store, kept visible if the pack was signed off elsewhere (B-488-2).
  const act = async (fn: () => Promise<unknown>, unsaved?: string) => {
    setWorking(true); setProblem(null);
    try { await fn(); } catch (err) {
      const conflict = err instanceof ApiError && err.status === 409;
      const signedOff = conflict && err.code === "pack_locked";
      setProblem(signedOff ? "This pack was signed off elsewhere." : errorText(err));
      if (signedOff) {
        if (unsaved !== undefined) setLostText(unsaved);
        setEditing(false); refresh().catch(() => undefined);
      }
      if (conflict) { data.reload(); claims.reload(); cov.reload(); } // someone saved first, or signed off: show the latest state
    }
    setWorking(false);
  };
  const save = () => act(async () => {
    await api(`/api/requirements/${id}/draft`, { method: "PUT", body: { text, base_version: d?.version ?? 0 } });
    setCarried(null); setFixed(false); // the old check says nothing about hand-edited text
    setLostText(null); setEditing(false); data.reload(); claims.reload(); cov.reload();
  }, text);
  const aiAct = async (fn: () => Promise<unknown>) => {
    setWorking(true); setProblem(null);
    try { await fn(); } catch (err) { setProblem(aiErrorText(err)); if (isUnverified403(err)) onMeStale?.(); }
    setWorking(false);
  };
  const redraft = () => confirmRedo((cov.data?.attestations ?? []).filter((a) => a.requirement_id === id).length, "redraft") && aiAct(async () => { await api(`/api/requirements/${id}/redraft`, { method: "POST" }); setCarried(null); setFixed(false); await refresh(); });
  const check = () => aiAct(async () => { await api(`/api/packs/${packId}/check`, { method: "POST" }); await refresh(); });
  const overLimit = !!d && d.word_limit != null && d.word_count > d.word_limit;
  // T-443 F-9: the flagged sentences to review. The server's list counts only for the draft version it checked; after a
  // one-click fix the new version has no claims yet, so the other flagged sentences from the last check stay on screen.
  const serverFresh = !!(d && claims.data && claims.data.draft_version === d.version && (claims.data.checked || claims.data.claims.length > 0));
  const allClaims = (serverFresh ? claims.data!.claims : (carried ?? []).filter((c) => d && c.span && d.text.includes(c.span)));
  const flagged = allClaims.filter((c) => BLOCKING(c.verdict) && c.span);
  const attestedNow = new Set(serverFresh ? (cov.data?.attestable ?? []).filter((a) => a.requirement_id === id && a.attestation_id).map((a) => a.seq) : []);
  const unresolved = (claims.data?.claims ?? []).filter((c) => BLOCKING(c.verdict) && !(serverFresh && attestedNow.has(c.seq))).length;
  const liveMarks = (claims.data?.claims ?? []).filter((c) => !(serverFresh && attestedNow.has(c.seq)));
  const checkedNow = !!(serverFresh && claims.data!.checked);
  useEffect(() => { if (checkedNow) { setCarried(null); setFixed(false); } }, [checkedNow]);
  useEffect(() => { if (awaiting !== null && (d?.version !== awaiting || data.error)) setAwaiting(null); }, [d?.version, awaiting, data.error]);
  useEffect(() => { if (refocus !== null && rewriting === null) { document.getElementById(`rewrite-btn-${refocus}`)?.focus(); setRefocus(null); } }, [refocus, rewriting]);
  useEffect(() => { if (focusNote.current && noteRef.current) { focusNote.current = false; noteRef.current.focus(); } }, [d?.version, fixed]);
  const attestedFlagged = d ? flagged.filter((c) => attestedNow.has(c.seq)) : [];
  const reviewItems = d ? flagged.filter((c) => !attestedNow.has(c.seq)).map((c) => {
    const r = locateSentence(d.text, c.span);
    // B1: one click is only offered when it cannot hit the wrong text: the wording occurs once, and the sentence holds no other claim's text
    let unsafe: string | null = null;
    if (r) {
      if (d.text.split(c.span).length - 1 > 1) unsafe = "This wording appears more than once in the answer, so one click could change the wrong place. Use Edit to change it by hand.";
      else if (allClaims.some((o) => { // every occurrence of the other claim's wording, not just the first
        if (o.seq === c.seq || !o.span) return false;
        for (let i = d.text.indexOf(o.span); i >= 0; i = d.text.indexOf(o.span, i + 1)) if (i < r.end && i + o.span.length > r.start) return true;
        return false;
      }))
        unsafe = "This sentence shares text with another checked claim, so one click could remove more than you want. Use Edit to change it by hand.";
      else if (r.doubt) unsafe = "We cannot tell exactly where this sentence starts or ends (a full stop after a label or initial), so one click could change more than you want. Use Edit to change it by hand.";
    }
    return { claim: c, sentence: r ? d.text.slice(r.start, r.end).trim() : null, at: r ? d.text.indexOf(c.span) - r.start : 0, unsafe };
  }) : [];
  const canFix = !!d && !!status && !locked && !editing && awaiting !== d.version;
  const fixing = useRef(false); // a ref changes at once; `working` only after a re-render, so a same-tick second click would slip past it
  const fix = (item: (typeof reviewItems)[number], newText: string | null) => {
    if (!d || fixing.current) return;
    if (newText === null) { setLost(item.claim.seq); return; }
    if (newText.trim() === "") { setProblem("That would leave the answer empty. Rewrite the sentence instead, or use Redraft."); return; }
    setLost(null);
    fixing.current = true;
    void act(async () => {
      try {
        await api(`/api/requirements/${id}/draft`, { method: "PUT", body: { text: newText, base_version: d.version } });
        setCarried(allClaims.filter((c) => c.seq !== item.claim.seq));
        setAwaiting(d.version); setFixed(true); setRewriting(null); focusNote.current = true;
        data.reload(); claims.reload(); cov.reload();
        setLostText(null);
      } finally { fixing.current = false; }
    }, newText);
  };
  const next = nextToReview(cov.data?.rows ?? [], id, attestedCounts(cov.data));

  const supported = (claims.data?.claims ?? []).filter((c) => c.verdict === "supported");
  const claimRow = (c: Claim) => {
    const v = verdictOf(c.verdict);
    return (
      <tr key={c.seq} data-verdict={c.verdict} className={`border-b border-slate-200 align-top ${c.verdict === "supported" ? "" : c.verdict === "unchecked" || c.verdict === "opinion" ? "bg-amber-50" : "bg-red-50"}`}>
        <td className="py-2 pr-3"><bdi>{c.span}</bdi></td>
        <td className="pr-3"><Badge tone={v.tone}>{v.label}</Badge></td>
        <td className="pr-3">{c.cited_ids.map((n) => `E-${n}`).join(", ")}{c.evidence_quote && <q dir="auto" className="block text-slate-600">{c.evidence_quote}</q>}</td>
        <td><bdi>{c.reason}</bdi></td>
      </tr>
    );
  };

  return (
    <div className="space-y-6">
      <Title back={packId ? { to: `/pack?id=${packId}`, label: "Back to the pack" } : undefined}>{req ? `${req.ref || `Question ${req.seq}`}` : "Answer"}</Title>
      <SampleBanner pack={status?.pack} />
      {held && me && <VerifyBanner me={me} />}
      {data.error && <Alert>{data.error}</Alert>}
      {statusError && <StatusError refresh={refresh} />}
      {problem && <Alert>{problem}</Alert>}
      <ProgressLine status={status} />
      {req && <Card><p dir="auto" className="whitespace-pre-wrap text-slate-900">{req.text}</p></Card>}
      {data.data && !d && <Alert kind="info">No answer has been drafted yet. Use "Draft the answers" on the pack page.</Alert>}
      {d && !!status && !locked && (fixed || reviewItems.length > 0) && (
        <section className="rounded-lg border border-red-200 bg-white p-4 shadow-sm sm:p-6" aria-labelledby="review-title" data-testid="review-card">
          <div ref={noteRef} tabIndex={-1} aria-labelledby="review-title" className="outline-none">
            <h2 id="review-title" className="text-lg font-semibold">{reviewItems.length > 0 ? `To review: ${reviewItems.length} sentence${reviewItems.length === 1 ? "" : "s"}` : "No flagged sentences left. This version has not been checked yet: press Check the claims."}</h2>
            {fixed && <p className="mt-2 text-sm text-blue-900" role="status" data-testid="fixed-note">Fixed sentences are re-checked when you press Check the claims.</p>}
          </div>
          {reviewItems.length > 0 && (
            <ul className="mt-4 space-y-4">
              {reviewItems.map(({ claim: c, sentence, at, unsafe }) => {
                const v = verdictOf(c.verdict);
                const label = (sentence ?? c.span).slice(0, 60);
                const tone = c.verdict === "unchecked" ? "bg-amber-50 border-amber-200" : "bg-red-50 border-red-200";
                return (
                  <li key={c.seq} data-testid="review-item" data-verdict={c.verdict} className={`rounded-md border p-3 ${tone}`}>
                    <p dir="auto" className="whitespace-pre-wrap text-slate-900 wrap-anywhere" data-testid="review-sentence">
                      {sentence === null ? <bdi>{c.span}</bdi> : <bdi>{sentence.slice(0, at)}<strong className="underline decoration-red-600">{c.span}</strong>{sentence.slice(at + c.span.length)}</bdi>}
                    </p>
                    <p className="mt-2 text-sm"><Badge tone={v.tone}>{v.label}</Badge> <bdi>{c.reason}</bdi></p>
                    {c.evidence_quote && <q dir="auto" className="mt-1 block text-sm text-slate-700">{c.evidence_quote}</q>}
                    {sentence === null && <p className="mt-2 text-sm text-slate-800">This sentence could not be found in the current text. Use Edit to change the answer by hand.</p>}
                    {sentence !== null && unsafe && canFix && <p className="mt-2 text-sm text-slate-800" data-testid="review-unsafe">{unsafe}</p>}
                    {lost === c.seq && <p className="mt-2 text-sm text-red-800" role="alert">The sentence could not be found, so nothing was changed. Use Edit to fix the answer by hand.</p>}
                    {canFix && sentence !== null && !unsafe && rewriting !== c.seq && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        <Button variant="danger" busy={working} disabled={working} aria-label={`Remove this sentence: ${label}`} onClick={() => fix(reviewItems.find((x) => x.claim.seq === c.seq)!, removeSentence(d.text, c.span))}>Remove this sentence</Button>
                        <Button variant="secondary" disabled={working} aria-label={`Rewrite this sentence: ${label}`} id={`rewrite-btn-${c.seq}`} onClick={() => { setRewriting(c.seq); setRewriteText(sentence); setLost(null); }}>Rewrite this sentence</Button>
                      </div>
                    )}
                    {canFix && sentence !== null && !unsafe && rewriting === c.seq && (
                      <div className="mt-3 space-y-2">
                        <Field id={`rewrite-${c.seq}`} label={`Your wording for: ${label}`} value={rewriteText} onChange={setRewriteText} multiline />
                        <div className="flex flex-wrap gap-2">
                          <Button busy={working} disabled={working} aria-label={`Save the rewrite: ${label}`} onClick={() => fix(reviewItems.find((x) => x.claim.seq === c.seq)!, replaceSentence(d.text, c.span, rewriteText))}>Save</Button>
                          <Button variant="secondary" disabled={working} onClick={() => { setRewriting(null); setRefocus(c.seq); }}>Cancel</Button>
                        </div>
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      )}
      {/* T-452: attested sentences are listed even when the review card is not shown (nothing left to review) */}
      {d && !!status && !locked && attestedFlagged.length > 0 && (
        <ul className="space-y-2" data-testid="attested-list" aria-label="Sentences attested at sign-off">
          {attestedFlagged.map((c) => (
            <li key={c.seq} data-testid="review-attested" className="rounded-md border border-green-300 bg-green-50 p-3 text-sm text-slate-900">
              <bdi>{c.span}</bdi> <Badge tone="green">Attested at sign-off</Badge>
            </li>
          ))}
        </ul>
      )}
      {d && cov.data && (next.row ? (
        <p className="text-sm" data-testid="next-review"><Link to={`/draft?id=${next.row.requirement_id}`}>Next answer to review ({next.left} left)</Link></p>
      ) : <p className="text-sm text-slate-700" data-testid="next-review">No other answers have flagged sentences.</p>)}
      {d && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card title={`Draft (version ${d.version}, ${d.author === "ai" ? "AI" : "edited by you"})`}>
            {draftModelLabel(d) && <p className="mb-2 text-xs text-slate-600" data-testid="draft-model">{draftModelLabel(d)}</p>}
            {editing ? (
              <div className="space-y-3">
                <Field id="draft-text" label="Answer" value={text} onChange={setText} multiline describedBy="draft-text-count" />
                <EditCount text={text} limit={d.word_limit} />
                <div className="flex gap-2">
                  <Button busy={working} onClick={save}>Save as a new version</Button>
                  <Button variant="secondary" onClick={() => setEditing(false)}>Cancel</Button>
                </div>
              </div>
            ) : <AnswerText text={d.text} claims={liveMarks} carried={serverFresh ? [] : flagged} />}
            {!editing && lostText !== null && (
              <div className="mt-3 space-y-2" data-testid="lost-edit">
                <p className="text-sm text-slate-800">Your edit was not saved. Your text is kept below so you can copy it. Reopen the pack to change the answer.</p>
                <textarea readOnly aria-label="Your unsaved text" value={lostText} rows={6} className="w-full rounded border border-slate-300 bg-slate-50 p-2 text-sm" onFocus={(e) => e.currentTarget.select()} />
              </div>
            )}
            {!editing && !serverFresh && flagged.some((c) => d.text.includes(c.span)) && <p className="mt-2 text-sm text-slate-700" data-testid="carried-legend">Dotted underline: flagged at the last check, not re-checked yet.</p>}
            <p className="mt-3 text-sm text-slate-600">
              {d.word_count} word{d.word_count === 1 ? "" : "s"}{d.word_limit ? ` of ${d.word_limit}` : ""}
              {overLimit && <> <Badge tone="red">Over the limit</Badge></>}
              {overLimit && !editing && <span className="block mt-1 text-slate-700" data-testid="over-limit-hint">Trim this answer to {d.word_limit} words or fewer before export.</span>}
              {d.gap_count > 0 && <> <Badge tone="amber">{d.gap_count} gap{d.gap_count === 1 ? "" : "s"} to fill</Badge></>}
              {d.outside_ids.length > 0 && <> <Badge tone="amber">Cites evidence that was not retrieved</Badge></>}
              {d.flags.includes("citation_unusable") && <> <Badge tone="amber">Cites a number that is not an evidence id</Badge></>}
            </p>
            {!editing && !locked && (
              <div className="mt-3 flex flex-wrap gap-2">
                <Button variant="secondary" onClick={() => { setText(d.text); setLostText(null); setEditing(true); }}>Edit</Button>
                <Button variant="secondary" busy={working} disabled={busy || held} {...heldProps(held)} onClick={redraft}>Redraft</Button>
                <Button variant="secondary" busy={working} disabled={busy || held} {...heldProps(held)} onClick={check}>Check the claims</Button>
              </div>
            )}
            {!editing && !locked && <AiHint held={held} />}
          </Card>
          <Card title="Source passages">
            {!passages.data ? <p className="text-slate-600">Loading…</p> : passages.data.passages.length === 0 ? (
              <p className="text-slate-700">This answer cites no evidence.</p>
            ) : (
              <ul className="space-y-4">
                {passages.data.passages.map((p) => (
                  <li key={p.display_no} data-testid={`passage-${p.display_no}`}>
                    <p className="text-sm font-semibold text-slate-800">{p.label} · {p.document}, {p.page_label === "page" ? "page" : "section"} {p.page_from}{p.page_to !== p.page_from ? `-${p.page_to}` : ""}</p>
                    {p.removed ? <Alert>This evidence was removed. Re-check this answer after you fix the citation.</Alert>
                      : <blockquote dir="auto" className="mt-1 border-s-4 border-blue-200 ps-3 text-sm text-slate-800">{p.text}</blockquote>}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}
      {d && (
        <Card title="Claims">
          {claims.data && !claims.data.checked && <div className="mb-3"><Alert kind="info">This version has not been checked yet. The table may be out of date.</Alert></div>}
          {unresolved > 0 && <div className="mb-3"><Alert>{unresolved} claim{unresolved === 1 ? " is" : "s are"} not supported by your evidence. Edit the sentence or remove it.</Alert></div>}
          {!claims.data || claims.data.claims.length === 0 ? <p className="text-slate-700">No claims recorded.</p> : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead><tr className="border-b border-slate-300"><th className="py-2 pr-3">Claim</th><th className="pr-3">Verdict</th><th className="pr-3">Evidence</th><th>Why</th></tr></thead>
                <tbody>{claims.data.claims.filter((c) => c.verdict !== "supported").map(claimRow)}</tbody>
              </table>
              {claims.data.claims.some((c) => c.verdict === "supported") && (
                <details className="mt-3" data-testid="supported-claims">
                  <summary className="cursor-pointer text-sm font-semibold text-slate-800">{supported.length} supported claim{supported.length === 1 ? "" : "s"} (no action needed)</summary>
                  <table className="mt-2 w-full text-left text-sm">
                    <thead className="sr-only"><tr><th>Claim</th><th>Verdict</th><th>Evidence</th><th>Why</th></tr></thead>
                    <tbody>{supported.map(claimRow)}</tbody>
                  </table>
                </details>
              )}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}

// ---------- /coverage?id= ----------
export type CoverageRow = {
  requirement_id: string; seq: number; ref: string; kind: string; text: string; answered: boolean | null; words: number | null;
  word_limit: number | null; within_limit: boolean | null; gaps: number; checked: boolean; claims: Record<string, number>; covered: boolean;
};
export type Coverage = {
  pack: Pack; rows: CoverageRow[]; opinions?: { requirement_id: string; ref: string; seq: number; span: string; reason: string }[];
  attestable?: Attestable[]; attestations?: Attestation[]; attestation_enabled?: boolean; export: { allowed: boolean; reasons: string[] }; statement: { version: string; text: string };
  signoff: { reviewer_name: string; signed_at: string } | null; notice: string;
};
export type Attestable = { claim_id: string; requirement_id: string; ref: string; seq: number; span: string; draft_text_sha256: string; attestation_id: string | null };
export type Attestation = { id: string; claim_id: string; requirement_id: string | null; span: string; note: string; signer_email: string; created_at: string };

/** Client mirror of the backend `attest_note` (T-312). The server is authoritative and its 422 message is shown as is. */
export const ATTEST_NOTE_HELP = "Say where the fact comes from, in 12 to 500 characters on one line, with no hidden characters, for example: Payroll export Nov 2026.";
/** T-473/T-474: the note as the server stores it: variation selectors removed (they count zero), then trimmed. The client checks
 * and sends this string, so the server's 2000-character raw cap never sees selector padding the client already discarded. */
export function cleanAttestNote(raw: string): string {
  return raw.replace(/[\ufe00-\ufe0f\u{e0100}-\u{e01ef}]/gu, "").trim();
}
export function attestNoteProblem(raw: string): string | null {
  // Mirror of `attest_note` and its _IGNORABLE_MARKS / _FILLERS in app/backend/app/routes/tender.py and textsafe.py: change both together.
  const note = cleanAttestNote(raw);
  // T-472: same rules as the server. Default-ignorable marks are refused (L1) and more than 3 marks in a row are refused (L2).
  if (/[\u034f\u17b4\u17b5\u180b-\u180d\u180f]/u.test(note) || /[\p{Mn}\p{Me}]{4}/u.test(note)) return ATTEST_NOTE_HELP;
  // each base counts one and at most one mark after it counts one more (the server's rule)
  let visible = 0, hasBase = false, markCounted = false, letters = 0;
  for (const ch of note) {
    if (/\p{L}/u.test(ch)) letters++;
    if (/[\s\p{Cf}\u115f\u1160\u3164\uffa0\u2800]/u.test(ch)) hasBase = false;  // blanks and the server's _FILLERS
    else if (/[\p{Mn}\p{Me}]/u.test(ch)) { if (hasBase && !markCounted) { visible++; markCounted = true; } }
    else { visible++; hasBase = true; markCounted = false; }
  }
  if (/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}\p{Co}\p{Cn}\p{Cs}]/u.test(note) || visible < 12 || [...note].length > 500 || letters < 3) return ATTEST_NOTE_HELP;
  return null;
}
/** T-443 s3: up to 3 distinct, most recent notes already used in this pack that still pass `attestNoteProblem`. Words a signer in this pack already wrote (any signer), never presets. */
export function reusableNotes(atts: Attestation[], max = 3): string[] {
  const out: string[] = [];
  for (const a of [...atts].sort((x, y) => (x.created_at < y.created_at ? 1 : x.created_at > y.created_at ? -1 : 0))) {
    const n = cleanAttestNote(a.note);
    if (attestNoteProblem(n) === null && !out.includes(n)) out.push(n);
    if (out.length >= max) break;
  }
  return out;
}
export const ATTEST_WARNING = "Attesting says you know this sentence is true although the evidence does not show it. Your account email, this sentence and your note go into the exported Word file. Editing or redrafting the answer cancels the attestation.";
export const ATTEST_DRAFT_CHANGED = "The draft changed while you were attesting. The list below is up to date; attest again if needed.";
/** T-314b S7: asks before a redraft, which voids attestations (a re-check does not). Only asks when n > 0. The count is what the coverage read lists, so it is 0 (no prompt) until that has loaded. */
export function confirmRedo(n: number, what: string): boolean {
  if (n <= 0) return true;
  return window.confirm(`${n} attestation${n === 1 ? "" : "s"} will need redoing after this ${what}. Continue?`);
}
export const PREVIOUSLY_ATTESTED = "Attested earlier. Check the note still holds before you sign off.";

/** Owner-only attestation of unsupported claims. Everything from the server is rendered as text (React escaping only). */
function AttestationsCard({ packId, c, owner, locked, reload }: { packId: string; c: Coverage; owner: boolean; locked: boolean; reload: () => void }) {
  const items = c.attestable ?? [];
  const atts = c.attestations ?? [];
  const byId = new Map(atts.map((a) => [a.id, a]));
  const shown = useRef(new Set<string>(atts.map((a) => a.id))); // attestations already there when the screen opened
  const [open, setOpen] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [problem, setProblem] = useState<{ claim: string; msg: string } | null>(null);
  const [cardMsg, setCardMsg] = useState<string | null>(null); // T-314b R-S1: a 404/409 reload removes the claim row, so its message lives on the card
  const [busy, setBusy] = useState(false);
  const listed = new Set(items.map((i) => i.attestation_id).filter(Boolean) as string[]);
  const orphans = atts.filter((a) => !listed.has(a.id));
  const earlier = reusableNotes(atts);
  if (items.length === 0 && atts.length === 0 && !cardMsg) return null;

  const fail = (claim: string, err: unknown) => {
    const status = err instanceof ApiError ? err.status : 0;
    const code = err instanceof ApiError ? err.code : "";
    if (status === 404 || status === 409) {
      setProblem(null);
      setCardMsg(code === "draft_changed" || code === "draft_not_latest" ? ATTEST_DRAFT_CHANGED : `${errorText(err)} The list below is up to date.`);
      setOpen(null); reload();
      return;
    }
    setProblem({ claim, msg: status === 403 ? "Only the account owner can attest a sentence. Ask the owner of your account." : errorText(err) });
  };
  const submit = async (e: React.FormEvent, it: Attestable) => {
    e.preventDefault();
    const bad = attestNoteProblem(text);
    if (bad) { setProblem({ claim: it.claim_id, msg: bad }); return; }
    setBusy(true); setProblem(null); setCardMsg(null);
    try {
      await api(`/api/packs/${packId}/claims/${it.claim_id}/attest`, { method: "POST", body: { note: cleanAttestNote(text), draft_text_sha256: it.draft_text_sha256 } });
      setOpen(null); setText(""); reload();
    } catch (err) { fail(it.claim_id, err); }
    setBusy(false);
  };
  const withdraw = async (a: Attestation) => {
    if (!window.confirm("Withdraw this attestation? The sentence will block export again until it is fixed or attested.")) return;
    setBusy(true); setProblem(null); setCardMsg(null);
    try { await api(`/api/packs/${packId}/attestations/${a.id}`, { method: "DELETE" }); reload(); }
    catch (err) { fail(a.claim_id, err); }
    setBusy(false);
  };
  const attView = (a: Attestation) => (
    <div className="mt-2 rounded-md border border-green-300 bg-green-50 p-3 text-sm text-slate-900" data-testid={`attested-${a.id}`}>
      <p><Badge tone="green">Attested</Badge> by <span data-testid="att-signer">{a.signer_email}</span> on {new Date(a.created_at).toLocaleDateString("en-GB")}</p>
      <p className="mt-1">Source note: <span data-testid="att-note">{a.note}</span></p>
      {shown.current.has(a.id) && !locked && <p className="mt-1 text-amber-900" data-testid="att-previous">{PREVIOUSLY_ATTESTED}</p>}
      {owner && <div className="mt-2"><Button type="button" variant="secondary" busy={busy} onClick={() => withdraw(a)}>Withdraw</Button></div>}
    </div>
  );
  return (
    <Card title="Sentences the check could not support">
      <p className="mb-2 text-sm text-slate-700">The checker found no evidence for these sentences. Fix or remove them, or the account owner can sign them as true and say where the fact comes from. {ATTEST_WARNING}</p>
      {cardMsg && <div className="mb-3" data-testid="attest-card-error"><Alert>{cardMsg}</Alert></div>}
      {!owner && <div data-testid="owner-only-attest"><Alert kind="info">Only the account owner can attest a sentence. You can see what has been attested.</Alert></div>}
      <ul className="space-y-4" data-testid="attestable-list">
        {items.map((it) => {
          const a = it.attestation_id ? byId.get(it.attestation_id) : undefined;
          return (
            <li key={it.claim_id} data-testid={`attestable-${it.claim_id}`}>
              <Link to={`/draft?id=${it.requirement_id}`}>{it.ref || `Q${it.seq}`}</Link>: <bdi data-testid="att-span">{it.span}</bdi>
              {a ? attView(a) : owner && !locked && open !== it.claim_id && <div className="mt-2"><Button type="button" variant="secondary" onClick={() => { setOpen(it.claim_id); setText(""); setProblem(null); }}>Attest</Button></div>}
              {!a && owner && open === it.claim_id && (
                <form onSubmit={(e) => submit(e, it)} className="mt-2 space-y-2 rounded-md border border-slate-300 p-3">
                  <Field id={`att-note-${it.claim_id}`} label="Where does this fact come from?" value={text} onChange={setText} required hint={ATTEST_NOTE_HELP} />
                  {earlier.length > 0 && (
                    <div className="flex flex-wrap items-center gap-2" data-testid="reuse-notes">
                      <span className="text-sm text-slate-700">Earlier notes in this pack:</span>
                      {earlier.map((n) => (
                        <button key={n} type="button" title={n} aria-label={`Use: ${n}`} onClick={() => { setText(n); setProblem(null); }}
                          className="max-w-[16rem] truncate rounded-md border border-slate-300 px-2 py-1 text-sm text-slate-900 hover:bg-slate-50">Use: {n}</button>
                      ))}
                    </div>
                  )}
                  <div className="flex gap-3">
                    <Button type="submit" busy={busy}>Attest this sentence</Button>
                    <Button type="button" variant="secondary" onClick={() => { setOpen(null); setProblem(null); }}>Cancel</Button>
                  </div>
                </form>
              )}
              {problem?.claim === it.claim_id && <div className="mt-2"><Alert>{problem.msg}</Alert></div>}
            </li>
          );
        })}
        {orphans.map((a) => (
          <li key={a.id} data-testid={`attestation-orphan-${a.id}`}>
            <bdi data-testid="att-span">{a.span}</bdi>{attView(a)}
            {problem?.claim === a.claim_id && <div className="mt-2"><Alert>{problem.msg}</Alert></div>}
          </li>
        ))}
      </ul>
    </Card>
  );
}

const reasonText = (r: string) => r.split(": ").slice(1).join(": ") || r;
const reasonCode = (r: string) => r.split(":", 1)[0];

export function CoveragePage({ me }: { me?: Me | null } = {}) {
  const id = queryId();
  return UUID.test(id) ? <CoveragePageView key={id} id={id} me={me} /> : <NoId what="Coverage" />;
}

export const EMAIL_IN_EXPORT = "Your account email will be printed in the header of the exported Word file, next to the name you type, so anyone who receives the file will see it.";
export const OWNER_ONLY_REOPEN = "Only the account owner can reopen this pack for edits. Ask the owner of your account to reopen it.";
export const OWNER_ONLY_SIGNOFF = "Only the account owner can sign off. Ask the owner of your account to open this pack and sign it off.";

function CoveragePageView({ id, me }: { id: string; me?: Me | null }) {
  const isMember = !!me && me.user.role !== "owner"; // T-254: sign-off is owner-only (the server enforces it; this explains it)
  const cov = useLoad(() => api<Coverage>(`/api/packs/${id}/coverage`), [id]);
  const { status: covStatus } = usePackStatus(id, () => cov.reload());
  const [name, setName] = useState("");
  const [ticked, setTicked] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [working, setWorking] = useState(false);

  const [note, setNote] = useState<string | null>(null);
  const c = cov.data;
  const blockers = (c?.export.reasons ?? []).filter((r) => reasonCode(r) !== "no_signoff");
  const signed = !!c && ["signed", "exported"].includes(c.pack.status) && !!c.signoff;
  const canSign = !!c && c.pack.status === "ready" && blockers.length === 0;

  const sign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!c) return;
    setWorking(true); setProblem(null);
    try {
      await api(`/api/packs/${id}/signoff`, { method: "POST", body: { reviewer_name: name, accept_statement: ticked, statement_version: c.statement.version } });
      cov.reload();
    } catch (err) { setProblem(errorText(err)); }
    setWorking(false);
  };

  const exportDoc = async () => {
    setWorking(true); setProblem(null); setNote(null);
    try {
      const { blob, filename } = await apiDownload(`/api/packs/${id}/export`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = filename;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000); // not at once: some browsers cancel the download
      setNote("The Word document was downloaded.");
      cov.reload();
    } catch (err) { setProblem(errorText(err)); cov.reload(); }
    setWorking(false);
  };

  const reopen = async () => {
    if (!window.confirm("Reopen this pack for edits? The sign-off will be cancelled and you will need to sign off again before exporting.")) return;
    setWorking(true); setProblem(null); setNote(null);
    try {
      await api(`/api/packs/${id}/reopen`, { method: "POST" });
      cov.reload();
    } catch (err) { setProblem(errorText(err)); }
    setWorking(false);
  };

  return (
    <div className="space-y-6">
      <Title back={{ to: `/pack?id=${id}`, label: "Back to the pack" }}>Coverage and sign-off</Title>
      <SampleBanner pack={covStatus?.pack} />
      {cov.error && <Alert>{cov.error}</Alert>}
      {c && <Alert kind="info">{c.notice}</Alert>}
      {c && (
        <Card title="What is answered">
          {c.rows.length === 0 ? (
            <p className="text-slate-700" data-testid="coverage-empty-checklist">Nothing to cover yet. Upload a tender and confirm the checklist first, then draft the answers. This table fills in as you go.</p>
          ) : c.rows.every((r) => r.kind !== "question" || !r.answered) && (
            <p className="mb-3 text-slate-700" data-testid="coverage-empty-drafts">No drafts yet. Use "Draft the answers" on the pack page, then "Check the claims". Coverage then shows what is answered, gaps and flagged sentences.</p>
          )}
          <p className="mb-2 text-xs text-slate-600 sm:hidden" data-testid="coverage-scroll-hint">Swipe the table sideways to see every column (Claims and Checked are on the right).</p>
          <div className="overflow-x-auto" role="region" aria-label="Coverage table, scrolls sideways on small screens" tabIndex={0} data-testid="coverage-scroll">
            <table className="w-full min-w-[34rem] text-left text-sm">
              <thead><tr className="border-b border-slate-300"><th className="py-2 pr-3">Item</th><th className="pr-3">Answered</th><th className="pr-3">Words</th><th className="pr-3">Gaps</th><th className="pr-3">Claims</th><th>Checked</th></tr></thead>
              <tbody>
                {c.rows.map((r) => (
                  <tr key={r.requirement_id} className="border-b border-slate-200 align-top" data-testid={`cov-${r.seq}`}>
                    <td className="py-2 pr-3">
                      {r.kind === "question" ? <Link to={`/draft?id=${r.requirement_id}`}>{r.ref || `Q${r.seq}`}</Link> : <strong>{r.ref || `#${r.seq}`}</strong>}
                      <span dir="auto" className="block text-slate-600">{cutText(r.text, 90)}</span>
                    </td>
                    <td className="pr-3">{r.answered === null ? (r.covered ? "Confirmed" : "-") : r.answered ? "Yes" : <Badge tone="amber">No</Badge>}</td>
                    <td className="pr-3">{r.words == null ? "-" : r.word_limit ? <>{r.words} / {r.word_limit} {r.within_limit === false && <Badge tone="red">Over</Badge>}</> : r.words}</td>
                    <td className="pr-3">{r.gaps > 0 ? <Badge tone="amber">{r.gaps}</Badge> : 0}</td>
                    <td className="pr-3">{Object.keys(r.claims).length === 0 ? "-" : Object.entries(r.claims).map(([v, n]) => <span key={v} className="mr-1"><Badge tone={verdictOf(v).tone}>{n} {verdictOf(v).label.toLowerCase()}</Badge></span>)}</td>
                    <td>{r.kind !== "question" ? "-" : r.checked ? "Yes" : <Badge tone="amber">No</Badge>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
      {c && (c.opinions ?? []).length > 0 && (
        <Card title="Opinion sentences, not evidence-checked">
          <p className="mb-2 text-sm text-slate-700">These sentences state an opinion with no checkable fact, so the checker did not test them against your evidence. You confirm them when you sign off.</p>
          <ul className="list-disc pl-5 text-sm" data-testid="opinion-list">
            {(c.opinions ?? []).map((o, i) => <li key={i}><Link to={`/draft?id=${o.requirement_id}`}>{o.ref || `Q${o.seq}`}</Link>: <bdi>{o.span}</bdi></li>)}
          </ul>
        </Card>
      )}
      {c && <AttestationsCard packId={id} c={c} owner={!isMember} locked={signed} reload={cov.reload} />}
      {c && (
        <Card title="Sign-off">
          {signed && c.signoff ? (
            <div className="space-y-4">
            <Alert kind="success">Signed off by {c.signoff.reviewer_name} on {new Date(c.signoff.signed_at).toLocaleDateString("en-GB")}. The answers and the checklist are now locked.</Alert>
              {problem && <Alert>{problem}</Alert>}
              {note && <Alert kind="success">{note}</Alert>}
              <div className="flex flex-wrap gap-3">
                <Button type="button" busy={working} onClick={exportDoc}>Export Word document</Button>
                {!isMember && <Button type="button" busy={working} onClick={reopen}>Reopen for edits</Button>}
              </div>
              {isMember && <div data-testid="owner-only-reopen"><Alert kind="info">{OWNER_ONLY_REOPEN}</Alert></div>}
              </div>
          ) : isMember ? (
            <div className="space-y-4">
              {blockers.length > 0 && (
                <div role="status" className="rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
                  <p className="font-semibold">Sign-off is not possible yet:</p>
                  <ul className="list-disc pl-5">{blockers.map((r, i) => <li key={`${i}-${r}`}>{reasonText(r)}</li>)}</ul>
                </div>
              )}
              <div data-testid="owner-only-signoff"><Alert kind="info">{OWNER_ONLY_SIGNOFF}</Alert></div>
            </div>
          ) : (
            <form onSubmit={sign} className="space-y-4">
              {blockers.length > 0 && (
                <div role="status" className="rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
                  <p className="font-semibold">Sign-off is not possible yet:</p>
                  <ul className="list-disc pl-5">{blockers.map((r, i) => <li key={`${i}-${r}`}>{reasonText(r)}</li>)}</ul>
                </div>
              )}
              {problem && <Alert>{problem}</Alert>}
              <blockquote className="rounded-md border border-slate-300 bg-slate-50 p-4 text-slate-900" aria-label="Responsibility statement">{c.statement.text}</blockquote>
              <div data-testid="email-in-export"><Alert kind="info">{EMAIL_IN_EXPORT}</Alert></div>
              <label className="flex items-start gap-2 text-sm text-slate-900">
                <input type="checkbox" checked={ticked} onChange={(e) => setTicked(e.target.checked)} className="mt-1" />
                I have read this statement and I accept it for my firm.
              </label>
              <Field id="reviewer" label="Your full name" value={name} onChange={setName} required autoComplete="name" />
              <Button type="submit" busy={working} disabled={!canSign || !ticked || !name.trim()}>Sign off this pack</Button>
            </form>
          )}
        </Card>
      )}
    </div>
  );
}
