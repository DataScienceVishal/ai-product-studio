# Questions for Vishal

Add new questions at the bottom. The Desk sends up to 3 per digest, most important first.

Format:

    ## Q-<n> (status: open)
    - Decision: one sentence
    - Context: two lines at most
    - Options: A) ... B) ... C) ...
    - Recommended: A, because ...
    - If no answer: B after 12 hours (reversible; changed from A on 2026-11-24 because round 6 showed A repeats the same failure). The studio would start the restaurant margin copilot spec (G2) from the shared starter, scoped against Jelly's published features | waits (ask-first list)

Status moves through: open → sent <UTC> → answered | defaulted.

## Q-1 (status: answered 2026-11-23T21:49:23Z)
- Decision: How should this session's work reach `main`, where the scheduled runs start?
- Context: Today's work (kit moved to the repo root, 15 ideas, T-2 spend report, T-6 starter) is on branch `vishal/blissful-cray-v1s3ys`. `main` still has the old nested `files/ai-product-studio/` layout, so scheduled runs would fail at step 1.
- Options: A) You merge the branch into `main` on GitHub (a PR or a fast-forward), and switch on "Allow unrestricted branch pushes" for the scheduled tasks B) Ask this session to open a PR for you to review and merge C) Keep the branch separate for now, and don't start the scheduled tasks yet
- Recommended: A, because the branch only adds to main (no conflicts) and the scheduled runs need it to work at all
- If no answer: waits (needs you on GitHub)
- Answer: Vishal in chat: always commit everything and push to `main`. Done: `main` fast-forwarded from 14a1f3a to af446d6. Still yours to do: let the scheduled tasks push to `main` (SETUP.md step 6, "Allow unrestricted branch pushes").

## Q-2 (status: defaulted A 2026-11-24T14:59Z; sent 2026-11-23T22:39:50Z)
- Decision: Does the studio have any way to sell outside the UK (India, Indonesia or elsewhere)?
- Context: The validator scored every India and Indonesia idea 2 or 3 out of 10 on reach, because selling goes through your friend's UK business. Without a channel there, those ideas can't reach the 70-point bar however good the evidence gets.
- Options: A) No: prioritise UK and English-speaking ideas, and keep non-UK ideas parked B) Yes: I (Vishal) can sell in India myself, so score Indian ideas with that channel C) Yes, through a partner I'll name
- Recommended: A, because it matches the plan in CLAUDE.md, and B or C can be switched on later
- If no answer: A after 12 hours (reversible)

## Q-3 (status: withdrawn 2026-11-23: pEPR was parked after T-13 found Repackd already sells the workflow)
- Decision: 25 ideas have been scored and none has reached the 70-point G1 bar (best: pEPR packaging data at 68). What should the studio do while pEPR's evidence comes in?
- Context: pEPR is 2 points short. The validator thinks it reaches about 73 if competitor pages confirm the spec-sheet gap (T-13, desk research, can start now) and an extraction benchmark hits 90% (T-14, needs your Azure OpenAI setup). The shared product starter is nearly through its review gates.
- Options: A) Start specification work on pEPR now (customer profile, core flow, MVP scope, architecture and cost), with no product code until G1 passes B) Keep the rules as they are: only desk research and new scouting until an idea passes C) Lower the G1 bar to 65 for the first product, so pEPR (68) and the restaurant margin copilot (66) can go ahead now
- Recommended: A, because the spec work is cheap and reversible, it makes the product buildable the day the benchmark passes, and it keeps the 70-point bar intact
- If no answer: A after 12 hours (reversible)

## Q-4 (status: answered 2026-11-23T23:02:54Z)
- Decision: Which customers should the next scouting round (round 3) look for problems among?
- Context: 25 ideas have been scored and none reached the 70-point bar. Every one lost most points on Competition (incumbents already sell it) and Reach (no way in to buyers). Your friend's UK business is the sales channel, but the studio doesn't know what it sells or to whom. Ideas built for its existing customers would start with a way in and first-hand pain.
- Options: A) My friend's own customers: I'll reply with the business's sector and who it sells to B) My own finance and tax network (accountancy practices and small firms I know) C) Keep scouting broadly, with the lessons from rounds 1 and 2
- Recommended: A, because a channel that already reaches the buyers is the one advantage incumbents can't copy, and it lifts Reach and evidence quality together
- If no answer: C after 12 hours (reversible; round 3 runs on the broad lessons until you reply)
- Answer: C (Telegram reply "1C" to the 23:05 digest, 22:59:50Z). Keep scouting broadly with the round 1-4 lessons.

## Q-5 (status: answered 2026-11-23T23:02:54Z)
- Decision: May the studio create its shared Azure resources (Postgres, container registry, Container Apps) in rg-ai-studio when the first product needs a demo?
- Context: ADR 0002 (products/_starter/ADR/0002-azure-deploy.md) costs it at $5.07 a month if the Azure for Students free allowance covers Postgres (12 months, new customers), or $23.20 a month if not, which uses the $80 in about 3.4 months and puts Postgres ($18.13) over the $10-per-resource rule. Nothing is created until you set the repository variable STUDIO_AZURE_APPROVED to yes.
- Options: A) Yes: create them when a product reaches G3 (check the portal's "Free services" page first; the infra README lists the 10 minutes of one-time steps) B) Yes, but use ACR Standard while the allowance lasts ($0 for 12 months, then $20.28 a month) C) Not yet: keep demos local until a product passes G1
- Recommended: A, because it is the cheapest path that meets the security rules, and nothing runs until a product needs it
- If no answer: waits (spending money is on the ask-first list)
- Answer: A (Telegram reply "2A" to the 23:05 digest, 23:00:09Z). Create the shared resources when a product reaches G3. Still needed from Vishal at that point: the one-time steps in products/_starter/infra/README.md (check Free services, AZURE_CREDENTIALS, STUDIO_DB_SEED, and the STUDIO_AZURE_APPROVED=yes variable, which agents can't set).


## Q-6 (status: answered 2026-11-24T10:04:29Z)
- Decision: 39 ideas scored across six scouting rounds and none reached the 70-point bar; how should the studio get to a first product?
- Context: Every round fails the same way: by late 2026 the vertical system vendors (or an AI-native rival) already sell "AI over your documents" for each niche, so Competition scores 1-5. Desk research alone can't prove the gaps that remain. Best parked ideas: restaurant margin copilot 66, MTD quarterly prep 65, holiday-pay look-back audit 63. Update 2026-11-24 (run e5f5): round 6 tried option A early (only ideas the studio can evidence from public data) and all four were killed at 51-57 on the same Competition/Pay grounds, so A is no longer a credible default.
- Options: A) Keep scouting, but only ideas where the studio can collect evidence itself (public datasets, open APIs, published case law/complaints), and accept slower progress B) Build the best parked idea anyway as a "better, cheaper, UK-small-business" entrant (restaurant margin copilot vs Jelly at £129/site), using the shared starter, and let a demo to your friend be the evidence C) Tell us your friend's business sector and customers, so round 6 starts from a channel incumbents can't copy (re-asks Q-4 A)
- Recommended: C, because Reach and Competition are what sink every idea and a real channel fixes both; B is the fallback if you'd rather not share it
- If no answer: B after 12 hours (reversible; default changed from A on 2026-11-24T05:41Z, see DECISIONS; B is treated as an explicit exception to the G1 gate for this one idea, and still needs Q-7 A to be affordable)
- Answer: A (Telegram reply "1A" to the 08:00 digest, 10:04:29Z). Keep scouting, only ideas where the studio can collect the evidence itself. T-40 (restaurant margin build) is shelved; scout round 7 (T-42) follows A with round 6's lessons.

## Q-7 (status: answered 2026-11-24T10:04:31Z)
- Decision: Can you add a cheap model deployment (e.g. gpt-5-mini or gpt-4.1-mini) next to gpt-5.4-pro on the Azure OpenAI resource, and give its name in AZURE_OPENAI_DEPLOYMENT_MINI?
- Context: The only model the studio can reach is a premium reasoning model. The 5-document T-12 pilot used ~28k output tokens (~$3.40 at an assumed pro price); the full MTD benchmark would cost about the whole $80 credit, and product features would be slow (70-150 s per document). A mini model is typically 50-100x cheaper per token. The OpenAI resource isn't in rg-ai-studio and the studio has no Azure login, so agents can't add it.
- Options: A) Add a mini deployment and the env var (about 5 minutes in Azure AI Foundry; recommended) B) Keep pro only: the studio runs the full benchmark at most 20 documents (~$15) and stops C) No more model spend for now: T-12 stays at the pilot
- Recommended: A, because it makes the benchmark and every product affordable and keeps pro for rare hard cases
- If no answer: waits (spending money is on the ask-first list); until then the studio behaves as C
- Answer: B (Telegram reply "2B" to the 08:00 digest, 10:04:31Z). No mini deployment; the studio may run the MTD benchmark on the pro model, at most 20 documents (about $15), then stops. Model spend cap for T-12: $15.

## Q-8 (status: answered A 2026-11-27T22:15Z, carried out: Vishal registered the main-only federated credential and OIDC sign-in was proven live on main (T-60 done); recorded by desk df0b 2026-11-28T08:01Z; was: sent 2026-11-24T15:00Z as 1; 2026-11-24T23:14Z Vishal asked how to add the sign-in, steps given in chat)
- Decision: How should GitHub deploy jobs sign in to Azure once Postgres uses Entra ID (T-18)?
- Context: In the new design the deploy service principal is also the database admin. Its secret (AZURE_CREDENTIALS) can be read by a workflow on any branch, agent branches included. Security says the "demo data only" limit can't end while that is true. The fix is a federated (OIDC) credential that trusts only main. Adding one is a directory change, which needs your yes.
- Options: A) Add a federated credential limited to main on the deploy app registration (about 5 minutes in the portal; the studio writes the exact steps and switches the workflow to OIDC), then delete the client secret (recommended) B) Keep the secret and accept the risk in writing: demo data only stays in force until handover C) Leave it for now and decide before the first real deploy
- Recommended: A, because it takes the only long-lived database admin credential out of reach of non-main branches
- If no answer: waits (ask-first list). The studio builds T-18 behind the demo-data condition (behaves as C), and nothing is deployed until Q-5's approval setting is flipped anyway
- Answer: A, carried out by Vishal (federated subject registered; azure-spend run 46075232870 signed in by OIDC on main, T-60 closed 2026-11-27T22:15Z by run e6f8). Still his: revoke the old sp-ai-studio-deployer secret and role, delete AZURE_CREDENTIALS, ReadOnly lock on id-github-deploy (HURDLES 2026-11-24T23:59); reminded in the 2026-11-28 08:00 digest.

## Q-9 (status: answered 2026-11-24T23:14Z)
- Decision: May the studio sign up for free trials (no card, studio email) of incumbent tools, to test whether their weak spots are real?
- Context: After 11 rounds and 47 ideas, none has reached 70. A wedge check on the five best near-misses (round11-wedge-summary.md) found no new segment that lifts any of them; the deciding question for the best one (pEPR packaging data, 68) is whether Repackd's spec-sheet extraction is weak on messy real documents, and desk research can't answer that. Creating accounts is on the ask-first list.
- Options: A) Yes to free, no-card trials of named incumbents (Repackd first, then Jelly for the restaurant idea), test data only, nothing in your name; the studio logs each sign-up in DECISIONS.md (recommended) B) No trials; keep scouting new niches only C) Build the best parked idea anyway (restaurant margin copilot, 66) and let a demo to your friend be the evidence
- Recommended: A, because it is the only cheap way to turn a 66-68 near-miss into a pass or a clean kill
- If no answer: waits (ask-first). Meanwhile the studio keeps scouting (behaves as B)
- Answer: A (Vishal in chat, 2026-11-24T23:14Z). Free, no-card trials of named incumbents (Repackd first, then Jelly), test data only, nothing in Vishal's name; log each sign-up in DECISIONS.md.

## Q-10 (status: answered 2026-11-24T20:10:27Z)
- Decision: Should the G1 rubric score Competition on the studio's wedge against incumbents (price, fit, segment they don't serve) rather than on whether a rival exists?
- Context: 17 rounds, 53 ideas scored, 0 passed. The validator re-scored five real, paying UK AI products as launch-day ideas and they land at 57-66 too (Jelly 62, Dext 62, RemitClear 66), so the bar as written rejects products that are succeeding. See state/ideas/META-REVIEW.md.
- Options: A) Yes: Competition is scored on a nameable, evidenced wedge; the 70 bar stays; parked ideas are re-scored, with pEPR (68) first after its benchmark (recommended) B) Keep the rubric as it is and keep scouting new theses C) Skip the gate for one bet: build pEPR now as a cheaper Repackd alternative and let a demo be the evidence
- Recommended: A, because it fixes the measured calibration fault without lowering the bar, and the pEPR benchmark (T-56) supplies the evidence either way
- If no answer: A after 12 hours (reversible; pipeline.md is edited and the change logged)
- Answer: A (Telegram reply "1A" to the 19:30 digest, 20:10:27Z). Competition is now scored on an evidenced wedge in playbooks/pipeline.md; 70 bar unchanged; parked ideas re-scored, pEPR first after T-56.

## Q-11 (status: answered 2026-11-24T20:10:29Z)
- Decision: May the pEPR proof test (T-56) spend up to $12 of Azure OpenAI credit on the gpt-5.4-pro model?
- Context: The benchmark is built and reviewed: 30 synthetic packaging spec sheets plus 5 tuning sheets, with a pass mark written before any run. A pass lifts pEPR (68) towards the 70 bar; a fail kills it. At the assumed pro price a sheet costs about $0.25-0.30, so the run is ~$9.50 plus ~$2.50 of tuning. The extractor's guard stops before any call could cross $12 or 3M tokens. Spend so far: T-12 ~$3.40 of its $15.
- Options: A) Yes, up to $12 for T-56 (recommended) B) Yes, but test set only, no tuning (~$9.50) C) No model spend: pEPR stays parked at 68
- Recommended: A, because $12 settles the studio's best near-miss idea either way, and tuning on 5 held-out sheets is what makes a fair score possible
- If no answer: waits (spending is on the ask-first list); the studio builds and tests the extractor on the fake model meanwhile and makes no Azure call
- Answer: A (Telegram reply "2A" to the 19:30 digest, 20:10:29Z). T-56 may spend up to $12 on gpt-5.4-pro (tuning + one test run); the extractor's guard enforces the cap.

## Q-12 (status: answered 2026-11-24T23:14Z)
- Decision: The pEPR test costs more than we thought. How should it run?
- Context: The model is dearer than the studio assumed. gpt-5.4-pro lists at $30/$180 per million tokens (OpenAI and Microsoft pages), not $15/$120. At the real price, total model spend so far is about $15 of the $80 credit, not the ~$10 reported. T-56 has used $3.09 of your $12. Tuning was accurate (97.9% of fields right, every conflict flagged), but it cost $0.62 a sheet, twice the cost pass mark of $0.316 that was written before any run. So the 30-sheet test on this model would cost about $18.50 and would fail the cost mark even if accuracy passes.
- Options: A) Add a cheap deployment (gpt-5-mini or similar, about 5 minutes in Azure AI Foundry) and name it in AZURE_OPENAI_DEPLOYMENT_MINI. The studio writes a dated amendment switching the test to it before running. Expected cost about $1-2 inside the $12 already approved, and it is the model a product would use (recommended). B) Raise T-56's cap to $30 and run once on gpt-5.4-pro as pre-registered. That settles accuracy, but the cost mark will almost surely fail, which kills pEPR on cost. C) Stop: pEPR stays parked at 68 with tuning evidence only.
- Recommended: A, because on the pro model the test can only end in a cost failure. A mini model tests what a sellable product would actually run on, for about a tenth of the money.
- If no answer: waits (spending and Azure changes are on the ask-first list). No model calls are made meanwhile.
- Answer: A (Vishal in chat, 2026-11-24T23:14Z). Vishal adds a cheap deployment and sets AZURE_OPENAI_DEPLOYMENT_MINI; until that variable exists, no T-56 model calls. Then write the dated amendment and run inside the existing $12.

## Q-13 (status: answered 2026-11-25T09:04:22Z)
- Decision: The pEPR idea is dead (it missed its test by 0.7 points). What should the studio do next for ideas?
- Context: 52 ideas scored from public web pages, none passed. The two ideas left in the 63-69 range are both stuck: restaurant (66) is shelved by your Q-6 answer, and holiday-pay (64) waits on a government response with no date (re-checked 2026-11-25). Desk research keeps finding problems that everyone else has already found.
- Options: A) You have a 15-minute chat with your UK-business friend using state/ideas/BUYER-INTERVIEW.md. Each pain with money attached becomes an idea and gets a cheap proof test (recommended) B) Bring restaurant back as a proof test: free Jelly trial (already allowed by Q-9) plus a synthetic-invoice benchmark, kill test written first, under $5 of model spend C) One more desk round, aimed only at your edges (finance/tax data, RL dynamic pricing, RAG agents)
- Recommended: A, because your friend is both the buyer's voice and the future seller, and the meta-review found desk-only scouting is the reason nothing passes. It costs you 15 minutes and spends no money.
- If no answer: C after 12 hours (reversible, no spend). A stays open, because only you can have the chat.
- Answer: B (Telegram "1B", 2026-11-25T09:04:22Z). Restaurant comes back as a proof test: kill test written first, synthetic-invoice benchmark, free Jelly trial if a studio email exists, under $5 model spend. T-80 and T-81.

## Q-14 (status: answered 2026-11-25T09:04:24Z)
- Decision: The studio wrote a narrower Azure role for the GitHub deploy identity (it can deploy but can't grant access or delete the database). Only you (Owner) can switch it on. When?
- Context: today the deploy identity holds Contributor on rg-ai-studio, so a bad workflow change on main could delete anything in the group. The new role is on main (products/_starter/infra/deploy-role.bicep); the 3 Cloud Shell steps and rollback are in products/_starter/infra/README.md, "Least-privilege deploy role (T-65)". About 10 minutes, no cost. A missing action would show as a failed deploy naming it, which the studio then adds.
- Options: A) Apply it the next time you run a deploy (recommended) B) Wait for T-69 (deploy identity in its own resource group, separate shared-deploy role) and apply both together C) Leave Contributor until handover
- Recommended: A, because it removes the delete-everything risk now and T-69 builds on it.
- If no answer: nothing changes (Contributor stays); it waits for you because only an Owner can apply it. The studio carries on with other work.
- Answer: A (Telegram "2A", 2026-11-25T09:04:24Z). Vishal applies the deploy role at his next deploy; T-65 waits on that, then the studio watches the next deploy for a missing action.

## Q-15 (status: answered 2026-11-25T23:09:32Z)
- Decision: Restaurant failed its proof test, so no idea is near the 70 bar. Will you have the 15-minute chat with your UK-business friend now?
- Context: 54 ideas scored from public pages, 0 passed; both proof tests (pEPR, restaurant) were close but failed. The studio is running one last desk round aimed at your edges (T-82, finance/tax and data work) meanwhile. The question list is in state/ideas/BUYER-INTERVIEW.md.
- Options: A) Yes, chat this week and send the notes by Telegram; each money-backed pain gets a proof test (recommended) B) No chat; keep desk rounds on your edges only C) Pause idea work and spend runs on the shared starter until December
- Recommended: A, because the meta-review found desk-only research is why nothing passes, and your friend is also the future seller.
- If no answer: B after 12 hours (reversible, no spend). A stays open, since only you can have the chat.
- Answer: B (Telegram "1B", 2026-11-25T23:09:32Z). No buyer chat; the studio keeps desk rounds aimed at Vishal's edges only. T-106 (round 19) opened with a changed brief, since round 18 showed UK-deadline hunting finds incumbents first.

## Q-16 (status: answered A 2026-11-26T20:44:19Z via "1A"; was sent 2026-11-26T19:33Z as 1; earlier sent 2026-11-26T15:01Z as 1 and 08:03Z as 1)
- Decision: May the studio spend up to $2 of Azure OpenAI (gpt-5-mini) on the holiday-pay AI mapping test (T-111 part B)?
- Context: Holiday-pay look-back (64) is the best idea left. Its proof test was written down before any run (products/holiday-pay-payroll-lookback-audit/benchmark/KILL-TEST.md): part A, the pay calculator checked against gov.uk and Acas worked examples, costs nothing and is being built now; part B checks whether AI sorts 200 made-up pay-item names into the right holiday-pay groups (95% needed). Expected cost about $0.10; the cap is a safety margin.
- Options: A) Yes, up to $2 on gpt-5-mini, test data only, logged in BUDGET.md (recommended) B) No spend; part A only, and the idea stays parked at 64 C) Yes, but only after the government responds to the consultation
- Recommended: A, because a pass is the evidence the parked idea needs whenever the government response lands, and it costs pennies.
- If no answer: waits (spending is ask-first). Meanwhile the studio builds part A and freezes part B's test data, so B can run the same day you say yes.
- Update 2026-11-26T02:35Z (run 84ae): part A passed and the part B sorter, guard and marker are built and reviewed (T-114). Only the paid run is left.
- Update 2026-11-26T05:4xZ (run b543): the sorter now has a hard $2 cap that also counts earlier attempts (worst case about $0.31), https only (T-122, T-123, reviewer PASS). Still waits for a yes.

## Q-17 (status: answered A 2026-11-26T20:44:42Z via "2A"; was sent 2026-11-26T19:33Z as 2; default A due 2026-11-27T07:40Z, the time the digest gave; queued by run fda7, commit 19:24Z)
- Decision: May the top idea (holiday-pay look-back, 64) go to spec and a two-week demo build on made-up data before it reaches the 70 bar?
- Context: 0 of 55 ideas passed G1. Two reviews (state/ideas/META-REVIEW-2.md) found that about 16 of the 100 points can only be earned by talking to buyers, and that's locked until `unlock selling`. So desk evidence tops out around 64-68, and real paying AI products score in the same band. Holiday-pay's calculator proof test passed. With the AI sorting test (Q-16) and a security sign-off it reaches about 68.
- Options: A) Yes, a "conditional G1": only one idea at a time, at 64+ with a passed proof test, made-up data, no contact, a two-week build cap. A demand test is written before the build and run at the first contact you allow (for example a demo to your friend). If it fails, the idea is killed. The 70 bar still applies before G4 (recommended) B) No: keep the 70 bar, keep waiting, scout only on leads you send C) Yes, but only after the government publishes its holiday-pay consultation response
- Recommended: A, because without it the studio can't build anything for the three-month target, and the demand test still kills a weak idea at the first real conversation.
- If no answer: A 12 hours after sending (reversible: made-up data, no spend, nothing public). Q-16 ($2 spend) still needs your yes separately.


## Q-18 (status: answered C 2026-11-27T15:13:05Z via "1C"; was sent 2026-11-27T15:01Z as 1; earlier sent 2026-11-27T08:01Z as 1; default B due 2026-11-27T20:10Z, the time both digests gave (12h after the first send); A is ask-first (contact) and waits for an explicit yes; queued by run 0abb 2026-11-26T21:55Z; options revised by run f424 2026-11-26 after T-159)
- Decision: With holiday-pay killed, what should the studio build towards for the three-month target?
- Context: 0 of 55 ideas passed G1. T-159 (state/ideas/Q18-CANDIDATE.md) checked every idea at 58+ (tender 60, RAMS 59, win-loss 59, ESOS 58): none can reach 70 even with a passed desk test and full buyer-contact points, because rivals already sell the same job to the same buyers (CleanTender £99/month, RAMSGen £59-£199/month). So extending the conditional build to them would build something already for sale. The holiday-pay engine is kept for reuse.
- Options: A) Allow one 30-minute demo conversation with your friend's business, mainly to hear one real, already-paid-for problem from inside a UK business and earn the contact-only points (ask-first; contact) (recommended) B) Keep desk scouting on your edges only (finance/tax, data engineering, dynamic pricing, RAG) and build nothing until an idea reaches 64+ C) Build the best parked idea anyway as a portfolio demo, knowing it scores below 70
- Recommended: A, because desk evidence alone has failed 55 times and one inside conversation is the cheapest way to find a problem a business will pay for.
- If no answer: B 12 hours after sending (reversible, no spend, no contact). A waits for an explicit yes.

## Q-19 (status: answered A 2026-11-27T19:37:41Z via "1A" (sent twice); was sent 2026-11-27T19:31Z as 1; queued by run cb8f 2026-11-27T15:40Z; ask-first (model spend), no default: waits for an explicit yes)
- Decision: May the tender demo's one-off evaluation run on gpt-5-mini with its own $6 hard cap, outside the app's daily token cap?
- Context: The demo's bars (catches false claims, blocks unsupported exports) need about 4.3M tokens once. The app's 98k-tokens-a-day cap makes that about 44 days; dollars are small (expected $3.66; worst case $6.83, but the $6 ledger cap stops calls before that, so at most $6 is spent). Recorded model spend so far is about $15-20 of the $80 credit. Details: products/sme-council-tender-drafting/DESIGN.md section 8.4.
- Options: A) One-off $6.00 hard cap, gpt-5-mini only, own spend ledger (tuning $2.00, scored run $2.60, recording $1.40); app caps unchanged (recommended) B) No new budget: run through the app's cap, about 44 days, blocks other AI use; measured around mid-January C) No live eval: fake-AI demo only, so the demo can't be shown
- Recommended: A, because it fits the two-week demo window for under $6 and leaves the app's safety caps untouched.
- If no answer: nothing is spent. The six build slices and three data tasks need no model calls and go ahead on the fake provider; the live eval waits for an explicit yes.

## Q-20 (status: defaulted to B 2026-11-28T07:45Z, no reply (inbox checked 07:45Z); synthetic packs merged by run 234e (T-194); real packs can still replace them; was: sent 2026-11-27T19:31Z as 2; default B due 2026-11-28T07:45Z, the time the digest gave (12h after send); queued by run 8a57 2026-11-27T18:45Z; reversible)
- Decision: How do we get the 12 public tender packs for the tender demo, now that Contracts Finder blocks downloads from the studio's cloud sessions?
- Context: Notice pages and attachments return 403 to the studio (HURDLES 2026-11-27 run 8a57). 12 candidates (4 cleaning, 4 security, 4 grounds) are listed with links in products/sme-council-tender-drafting/demo-data/SOURCES.md. Building the app goes on regardless; only the answer keys and the scored eval wait.
- Options: A) You download the attachments for P01-P12 in a browser (about 20 minutes) and commit them to demo-data/packs/ or send them via Telegram (recommended) B) Studio writes 12 realistic made-up tender packs in the style of real council ones, clearly labelled synthetic; weaker demo, but no wait C) Wait and let a later run retry the downloads
- Recommended: A, because real council packs are what make the demo credible to a buyer.
- If no answer: B after 12 hours; real packs can replace the synthetic ones later.

## Q-21 (status: defaulted A 2026-11-29T20:22Z by run e8a6, no reply by 20:05Z; owner 20-row spot-check stays open; was sent 2026-11-29T19:31Z as 1; earlier sent 2026-11-29T15:02Z as 1 and 08:01Z as 1; default A due 2026-11-29T20:05Z, the time all three digests gave (12h after the first send); queued by run b342 2026-11-29T03:06Z; reversible; option A's qa pre-fill already done by run ef0e (L2 sheet) and run 90b6 (L3 sheet))
- Decision: Who judges the tender demo's A5/A6c review sheet (120 sampled claims: is each claim really supported by its cited passage)?
- Context: The scored evaluation ran live (spend $0.84 of the $2.60 scored budget). EVAL.md says "a human" judges these rows; nothing assigns it. Sheet: products/sme-council-tender-drafting/eval/results/E2.review_sheet.csv (100 cited claims + 20 gap rows). A4 (citations present) already failed, 0.82 against 0.95, so the demo is not at its bar yet regardless.
- Options: A) qa pre-fills a judgement per row with a one-line reason; you spot-check 20 rows in about 15 minutes; results labelled "qa-judged, owner spot-checked" (recommended) B) You judge all 120 rows yourself (about 1.5 hours) C) qa judges alone, reported with a "model judging model" caveat
- Recommended: A, because it keeps a human check on the result without eating your limited review time.
- If no answer: A after 12 hours; your spot-check stays open until you do it.
- Spot-check (L2 sheet): done 2026-12-01 by Vishal in chat, "spot-check: agree all": all 20 sampled qa verdicts confirmed (reviews/E2-spot-check-20.md). EVAL.md L2 rows and reviews/E2-sheet-qa.md relabelled "qa-judged, owner spot-checked". The L3 sheet (reviews/T-229-L3E2-sheet-qa.md) has its own 20-row list, still pending; folded into the next sealed-set test's sheet so Vishal checks once (T-295).

## Q-22 (status: withdrawn by run 998e 2026-12-04T08:05Z: both prompt fixes (v4 T-323, v5 T-324) failed their pre-registered rule on blind sets, so there is no new prompt to re-score; nothing extra is spent. Re-ask only if a future drafter change passes a sealed test; queued by run b256 2026-12-04T06:40Z)
- Decision: May the tender demo's evaluation cap go from $6.00 to $7.50 (+$1.50, gpt-5-mini only) so the fixed drafting prompt can be tested and re-scored?
- Context: The L4 scored run (05:20Z today) showed the claim checker meets its bars but the drafting prompt does not (10 of 100 sentences add things the evidence doesn't say, bar 0; gap markers 18 of 30, bar 27). T-323 writes a new prompt and a fresh sealed test set offline. Of the approved $6.00, $5.50 is spent and $0.50 is left: enough for the small tuning run (~$0.20, group cap $0.30) but not for the full scored rerun after it (~$0.57 last time, reserve $0.87). Total model spend stays far inside the $80 credit.
- Options: A) Raise the eval cap to $7.50: tuning now, scored L5 rerun after it (recommended) B) Raise to $7.00: same, with a thinner reserve, one resume only C) No raise: run only the tuning inside the $0.50 left; the demo gate stays at the L4 result
- Recommended: A, because the drafter is the last thing between the demo and its bar, and $1.50 buys one clean scored rerun with a safe reserve.
- If no answer: nothing extra is spent. The tuning run happens inside the $0.50 left; the L5 rerun waits for your yes.

## Q-23 (status: answered B 2026-12-05T00:22:36Z via "1B" (before the 03:05Z default); was sent 2026-12-04T19:31Z as 1; earlier sent 2026-12-04T15:00:58Z as 1; default A due 2026-12-05T03:05Z, the time both digests gave (12h after the first send); queued by run 97a5 2026-12-04, T-325; reversible)
- Decision: Should the studio call the private tender demo ready to show (with its limits read out), even though its "nothing unsupported in exports" bar (A6c) still fails?
- Context: Two prompt fixes failed blind tests, so tuning stopped. The drafter adds unsupported wording (a purpose, a wider scope) in about 10 of 100 claims, and the claim check flagged only 3 of 11 such sentences (it catches planted wrong facts, 40 of 40). The demo script and sales sheet now say this plainly. It is also not on Azure yet (G3 needs that and your one-time Q-5 steps).
- Options: A) Ready to show privately, limits read out as written; next work is a checker rule for added wording and the Azure deploy steps B) Keep it hidden until a checker change catches added wording on a fresh sealed set (needs about $0.50 more eval money later) C) Park the tender demo here and move the studio to scouting a stronger idea
- Recommended: A, because it is a private portfolio demo, the limit is disclosed in writing, and more prompt tuning is inside the noise.
- If no answer: A after 12 hours (reversible; showing it to anyone is still your call, and nothing is published or sent).
- Answer: B (Telegram "1B", 2026-12-05T00:22:36Z). The tender demo stays hidden until a checker change catches added wording (scope, purpose, mechanism) on a fresh sealed set. Run d336 opened T-339. Assumed: choosing B approves the ~$0.50 of eval money the option named, for that one sealed test only (see DECISIONS).

## Q-24 (status: answered A 2026-12-10T22:48Z by Vishal in chat; sent 2026-12-06T15:00:10Z as 1 by desk a67a; earlier sent 2026-12-06T08:01:17Z as 1 by desk 29df, 2026-12-05T19:30:34Z as 1 by desk cb1a, 2026-12-05T15:01:09Z as 1 by desk 4b83 and 2026-12-05T08:01:23Z as 1 by desk e565; queued by run 6bfe 2026-12-05T03:02Z, T-340/T-341; involves spend, so no default: waits for an explicit answer)
- Decision: How should the tender demo go on, now that the checker catches added wording in single claims but not yet proven in full drafts?
- Context: The new prompt (v4) failed its blind test: it caught all 30 claims with added wording but wrongly flagged 5 of 30 honest ones (limit 3). Surprise: the current checker (v2) also caught all 30, with 3 honest flags. So the earlier misses (3 of 11 caught) happen inside long drafts with many claims, not in single sentences. $0.14 of the $0.50 you approved in Q-23 is spent; $0.36 is left.
- Options: A) Use the remaining ~$0.36 for one more blind test with added wording hidden inside full drafts; pass means the demo is ready to show privately, fail means park it ⭐ B) Park the tender demo now and scout a stronger idea C) Call it ready to show privately now, with the limits read out
- Recommended: A, because it is the cheapest way to settle the question with direct evidence, and the money is already inside your Q-23 approval.
- If no answer: nothing more is spent; the studio works on the checker's medium follow-ups and keeps the demo hidden.
- Answer: A (Vishal in chat, 2026-12-10T22:48Z). T-341 runs one blind full-draft test inside the ~$0.36 left of Q-23's $0.50; pass means the demo is ready to show privately, fail means park it (Q-23 C).

## Q-25 (status: answered A 2026-12-11T08:29:48Z via "1A" (before the 20:10Z default); was sent 2026-12-11T08:02Z as 1 by desk 52eb; default A due 2026-12-11T20:10Z, the time the digest gave (12h after the first send, rounded up); queued by run 2466 2026-12-11T00:03Z, T-341; reversible)
- Decision: The tender checker passed its full-draft blind test (18/20 caught, 0/10 honest blocked). Mark the tender demo ready to show privately?
- Context: In Q-24 you said a pass means the demo is ready to show privately. Known limits: it missed 2 of 20 subtle additions (one widened scope, one added 'always'), and rule checks still block some honest sentences in edge cases (open low-priority board items).
- Options: A) Yes: the studio prepares the private demo pack (brief, demo script, limits sheet) and starts G4 prep ⭐ B) Not yet: one more blind test on longer drafts first (needs a new spend approval) C) Park it and scout
- Recommended: A, because the pre-registered bar was met with room on both sides and the gaps are written down.
- If no answer: A after 12 hours (reversible; nothing is shown to anyone without you).

## Q-26 (status: sent 2026-12-15T19:30Z as 1 by desk 4c6f, buttons A and C only; earlier sent 2026-12-15T15:00Z as 1 by desk cc72 (buttons A and C only), 2026-12-15T08:00Z as 1 by desk 49df (buttons A and C only), 2026-12-14T19:30Z as 1 by desk fcc1 (buttons A and C only), 2026-12-14T14:59Z as 1 by desk e306 (buttons A and C only), 2026-12-14T08:00Z as 1 by desk 2ebd (buttons A and C only), 2026-12-13T19:30Z as 1 by desk 03da (buttons A and C only), 2026-12-13T15:00Z as 1 by desk 615e (buttons A and C only), 2026-12-13T08:01Z as 1 by desk 4bae (buttons A and C only), 2026-12-12T19:31Z as 1 by desk 42c2 (buttons A and C only), 2026-12-12T14:59Z as 1 by desk 2e37 (buttons A and C only), 2026-12-12T08:01Z as 1 by desk cdcb and 2026-12-11T19:31Z as 1 by desk 68d4; queued by run 21a9 2026-12-11T17:28Z, T-388; involves spend and Azure, so no default: waits for an explicit answer; no-answer line refreshed by desk 2ebd 2026-12-14T08:00Z because T-462 merged (0bed388e) and the checker lows are now low-value leftovers (was: "the studio works on the claim-checker lows meanwhile (T-462 now)"); no-answer line refreshed by desk 03da 2026-12-13T19:30Z because T-395 merged (2f628530, 15:50Z) (was: "the studio works on the claim-checker lows meanwhile (T-395 now)"); no-answer line refreshed by desk 615e 2026-12-13T15:00Z because T-445 and T-455 (e71447ea) and T-452 (fa7bc508) merged (was: "the studio works on the review-page follow-ups (T-445, T-452, T-455) and the checker lows meanwhile"); context and no-answer line refreshed by desk 4bae 2026-12-13T08:01Z because T-434 (bfc52f09), T-432 and T-435 (e9747e2c) and T-433 (f02e1469) merged after the 19:30 digest (was: "left are lows (T-432, T-433, T-435), the database-blip fix in progress (T-434) and alerts that go in with the first deploy (T-428)" and "the studio works on T-434 (a database blip during a draft), then T-432, T-433 and T-435 meanwhile"); earlier refreshed by desk 42c2 2026-12-12T19:31Z because T-430 merged (4447cfea, 16:27Z) and the medium its security review found, T-431, merged (625abd40, 17:24Z) (was: "left are low logging suggestions (T-430) and alerts that go in with the first deploy (T-428)" and "works on the database-outage test rows (T-398 F3/F4), T-410 and T-430 meanwhile"); option B retired by desk 2e37 2026-12-12T14:59Z because its condition is met (T-407 merged 53c849af at 13:58Z, its follow-up T-429 merged f32dafda at 14:51Z), so a B tap or "1B" from any digest now counts as A (Vishal still sets the GitHub switch himself; nothing deploys without it); context and options A and B refreshed by desk cdcb 2026-12-12T08:00Z because T-406 merged at 2026-12-11T19:43Z (was: "A) ... sample data only until T-406 closes", "B) Wait until T-406 is fixed, then deploy"); the B button label stays "After last fix", so a B tap from either digest means the new B; earlier refreshed by desk 68d4 2026-12-11T19:35Z because T-403 merged at 19:30Z (was: "B) Wait until T-403 is fixed, then deploy"))
- Decision: May the studio deploy the tender demo to Azure (private URL, sample data only)?
- Context: The deploy path is built and reviewed (T-388 merged 5ce4dc08: manual-trigger workflow, costs already approved under Q-5, about $5/month in the studio). The security items it waited on are merged: T-403 (the app process could regain root; f0d4092f, reviewer and security PASS) and its medium follow-up T-406 (parse workers now start with no Linux privileges; reviewer PASS re-check 2, full backend suite green, merged 2026-12-11T19:43Z; not yet verified on Azure, the first-deploy smoke step checks it). The last low item, T-407, is merged too (53c849af, 2026-12-12T13:58Z, reviewer and security PASS re-check 1), with its follow-up T-429 (f32dafda, 14:51Z, reviewer and security PASS); T-430 is merged too (4447cfea), and so is the pre-existing medium its security review found, T-431 (the parse broker could not stop a hung worker, so the 45 s limit was not enforced; 625abd40, reviewer and security PASS); the lows T-432, T-433 and T-435 are merged too (e9747e2c, f02e1469; reviewer PASS), and so is the database-blip fix T-434 (bfc52f09; reviewer PASS, full backend and e2e suites green); left are alerts that go in with the first deploy (T-428).
- Options: A) Yes: you set the GitHub repository variable STUDIO_AZURE_APPROVED=yes, the deploy workflow runs from main (steps in products/sme-council-tender-drafting/HANDOVER.md section 8), and the demo uses sample data only B) (retired 2026-12-12T14:59Z; was "Wait until the last low security item (T-407) is fixed, then deploy"; T-407 is merged, so B now means A) C) Not yet; keep demoing locally
- Recommended: A, because a stable private URL is the last big G4 gap and sample data carries no customer risk
- If no answer: waits (ask-first: spend and Azure); the studio works on small fixes and bug hunts on the tender demo meanwhile

## Q-27 (status: defaulted A 2026-12-14T07:59Z by desk 2ebd, no reply by the 03:05Z default (inbox pulled 07:58Z and 07:59Z, 0 new); Vishal times the 2-question demo job himself on recorded results once Q-26 is A; nothing is timed until he sits it; was: sent 2026-12-13T19:30Z as 2 by desk 03da (buttons A, B, C); earlier sent 2026-12-13T15:00Z as 2 by desk 615e (buttons A, B, C); default A due 2026-12-14T03:05Z, the time both digests gave (12h after the first send, rounded up); queued by run a3c6 2026-12-13T08:30Z, T-456; reversible, no spend in the recommended option)
- Decision: Who times a first-time try of the tender demo's core job, so the "under 10 minutes" bar (DoD, SPEC A9) can be closed?
- Context: Machine estimates (no person timed yet): full 9-question job about 21 to 25 min after the faster review page, still over 10; the 2-question demo job about 9.6 min. One-page kit: products/sme-council-tender-drafting/reviews/T-385-stopwatch-kit.md.
- Options: A) You time the 2-question demo job yourself on recorded results, on the private link once Q-26 is a yes (no spend, about 30 min of your time) ⭐ B) Approve a small live-model cap (about $0.20) for the same try, so model waits are real C) Drop the stopwatch from the private-demo bar for now and report the machine estimate as the limit
- Recommended: A, because it costs nothing, gives a real person's time on the job that will actually be demoed, and needs no new approval beyond Q-26.
- If no answer: A after 12 hours (reversible). Nothing is timed until you choose to sit it; meanwhile the demo's limits sheet keeps saying "about 10 min for 2 questions, over 20 for a full pack (machine estimate)".

## Q-28 (status: held, send only after Q-26 is answered A; queued by run 21c4 2026-12-13T11:45Z, T-448; spend cap, so no default)
- Decision: Which AI token caps should the private Azure demo run with?
- Context: A real 9-question pack needs about 78k tokens (about $0.075 at gpt-5-mini prices) but today a trial day allows only extraction plus about one answer. Details and checked numbers: products/sme-council-tender-drafting/reviews/T-448-cap-proposal.md (validator PASS).
- Options: A) Keep today's caps; the full pack is shown from the pre-drafted Sample pack ($0 extra) B) Raise caps for the private demo only: global 98,000/day, trial share 100%, trial 98,000/day and 200,000/month; one full real pack a day, no new spend, worst case $6.08/month inside the approved $6.10 line; revert before any public trial ⭐ C) Size for a public trial of 3 packs a day: global 270,000/day, AI budget $17/month (worst case $16.74, about $10.64 above the approved line)
- Recommended: B, because it lets a real pack finish live at no new spend. (Proposal file letters: A=A, B=option C, C=option D.)
- If no answer: waits (spend setting); today's caps stay (A) and the studio works on other tasks.
