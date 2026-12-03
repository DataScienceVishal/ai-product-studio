# T-293w: diagnosis of the 8 honest probes the live v2 gate blocked, and a deny-test prototype

Author: qa. Date: 2026-12-03. Offline only: no model call, no spend, no product code edited, no branch switch, no commit. Data: `eval/probes/T-293w/probes.json`, `eval/results/t293w/v2.jsonl`, `report.txt`, `eval/replay_data/library_passages.json`, `app/backend/app/tender/claimcheck.py` on main. Scratch: `/tmp/claude-0/qa-t293w-diag/` (`replay.py`, `proto/` copy of `app/`, `proto.diff` 165 lines against main, `adv.py`, `adv2.py`, `final_runs.txt`).

Method (as T-293v): every recorded row replayed through `claimcheck.apply_rules` with the recorded model claims (rule-synthesised claims dropped). T-293w: **30 of 30 rows reproduce**, 15/15 block probes block, 8/15 export probes block.

## Part A: the 8 false blocks

| Probe | Verdict | Cause | Code path |
|---|---|---|---|
| S293W-01 | GATE BUG (allowlist gap), plus a cap defect | Three uncited sentences, pure opinion/intent. "We aim to be a dependable partner to the council's contract managers" (extra words after "partner"), "We would rather raise a problem early than leave it to be found later" and "Our approach is to keep reporting plain and regular" match no `_FF_SHAPES` entry and are not all `OPINION_VOCAB`. Even if all three matched, the 25% cap (`max(1, int(3 * .25))` = 1) would block a draft that is 100% opinion. | `apply_rules` rule 6 -> `_rule_opinion_sentence` / `_fact_free` -> `_ff_shape`; then the `unc_ops` cap |
| S293W-03 | GATE BUG (known FY alias gap, a repeat of S293U-02 and S293V-02); label correct | E-2 row `\| 2025 \| £3.41m \| ... \| 91 \|` under header "Financial year to 31 March". The claim says "year to 31 March 2025", canonicalised to 2024/25, which does not equal the bare row key 2025. The FY header alias was dropped (decision 2026-12-03T03:20Z). The second claim ("rose to £3.82m", 2026 row) passes. | `_figures_supported` -> `_fy_row_conflict` / `_dates_ok` (`_fy_end_canon`) |
| S293W-05 | GATE BUG; label correct. E-26 ties the score to 2025/26 and the draft added no year | E-26 opens "Contract performance summary, financial year 2025/26" and every bullet repeats 2025/26. The year is in the title, not in the quoted row. `_figures_supported` falls through to `_single_year`, which needs exactly ONE distinct year in the cited passage. E-26 also holds "2023" (the lost contract) and "22 April 2026" (document date), so three distinct years exist and the claim fails. Proof: the same claim with " in 2025/26" removed returns `figures_supported` True. | `_figures_supported` -> `_single_year` |
| S293W-06 | GATE BUG; same cause and proof as S293W-05 | Tarn Valley parks row of E-26; the claim without " in 2025/26" passes. | same |
| S293W-12 | GATE BUG (allowlist gap) | "We think a quick acknowledgement matters most to a busy client." Model: kind opinion, unsupported. `_fact_free` has no shape: "quick" not in `_FF_ADJ`, "acknowledgement" not in `_FF_NOUN`, no tail "to a busy client". | `opinion_cands` -> `_fact_free` -> `_ff_shape` |
| S293W-13 | GATE BUG (`_FRAME_SUBJ`), same family as S293V-13 | "The individual's name is [NEEDS FIRM INPUT: ...]." Subject "individual's" has an apostrophe and is not in `_FRAME_SUBJ`, so `_gap_frame` is False. The model called it factual and unsupported; nothing asserted outside the marker. | `apply_rules` claim loop -> `_gap_frame` |
| S293W-14 | GATE BUG (`_FRAME_SUBJ`) | "The referee for this contract is [NEEDS FIRM INPUT: name and role ...]." "referee" not in `_FRAME_SUBJ`. The supported first sentence (E-20) is fine. | `_gap_frame` |
| S293W-15 | GATE BUG (allowlist gap), two sentences | "We would like our social value offer to be shaped with the council rather than imposed on it" has no shape ("would like to ACT" only takes the listed verbs and objects; "offer" is also a `_COMMIT_CLAUSE` word). "For this tender we will offer [NEEDS FIRM INPUT: number ... commits to]" is not a `_gap_frame` (subject "we", not in the frame regex). | `_fact_free` / `_COMMIT_CLAUSE`; `_gap_frame` |

Totals: 0 label errors, 8 gate bugs. Four distinct causes: FY header alias (1), heading-year not propagated to table rows (2), allowlist/frame gaps (4 rows, 5 sentences), cap (1).

New finding for the FY work: S293W-05/06 is a fourth FY shape ("financial year 2025/26" in the passage title, rows with no year cell). A parsed-table model for slice 5 of T-293v should treat the title FY as the year of every row when the passage has a single FY title and no year column. Passage-wide "exactly one distinct year" is too strict because dates (22 April 2026) and history (2023) count as years.

## Part B: deny-test prototype

### What was built (scratch only)

In a copy of `claimcheck.py` (`proto/app/tender/claimcheck.py`), additive to the allowlist: `_fact_free` and `_gap_frame` return True when the old test OR the new `_deny_free` test holds. Everything else (rule 6, cap guard, "contradicted stays blocking", T-293c cited-claim guard) is unchanged; contradicted model verdicts still block (checked: S293V-14's contradicted `We hold [...]` stays blocking in every run).

`_deny_free(sentence)` is True only if all hold:
- characters: letters, spaces, apostrophes and `, . !` only (no digit, currency, %, slash, hyphen, colon, brackets); length under 400;
- first word in a small closed list of function words (we our I my the this that ... for in at with when ...); no later capital except "I" (names, acronyms);
- no deny word. Families: number words and ordinals (including first, second, both, several, many, few, some, often, usually); time and date words (year, week, hour, month names, weekdays, since, ago, immediately, emergency, same, round, clock); absolutes (every each all any ever always never no not none nothing without guarantee ensure promise commit entire fully); comparatives and superlatives and benchmarks (more most better best greatest leading unique only over above average incumbent competitor than); possession, credential and capacity verbs and nouns (have hold own operate employ train vetted certified accredited insured licensed registered member award won rated praised wage pay fleet depot vehicle based local provide supply serve manage deliver patrol maintain handle respond carry experience specialist ...); added after the first adversarial batch: apart other app software system camera crew standby known recognised charity vault biodegradable product equipment uniform rota;
- `_has_absolute`, `_HOLD_WORD`, `_CRED_NOUN`, `fact_tokens`, `fact_triggers` and (non-gap) `_COMMIT_CLAUSE` all clear. Exceptions: "matters most" and "rather than" are normalised first; "(value|our|the) offer" noun is neutralised.
- gap sentences (`gap=True`): exactly one marker, at the end; the text outside the marker passes the same deny test (commitment words `will`/`offer` allowed, `guarantee ensure free within always never every` still denied).

Variants measured:
- **A**: deny test only (the brief).
- **B**: A plus a closed stance or intent lead-in for non-gap sentences (`we/I think|believe|feel|hope|expect|want|aim|intend|try|strive|prefer|like|care|value|see|regard|take pride|are proud|are glad ...|would like/love/welcome/rather/prefer/be glad`; `our approach|aim|goal|priority|philosophy|view|belief|principle is`; `that is how we`) and a closed subject lead-in for gap sentences.
- **C**: B plus "every/each/everyone" allowed in the complement of want/hope/aim/believe/think/feel/would like (an intent about "every resident"). No measurable gain on these sets; not recommended.
- Cap: existing `max(1, 25%)` versus `max(3, 50%)` (cap 50m3). The existing cap blocks S293W-01 even with matching shapes.

### Replay across all live sets (v2 rows; `eval/results/t262p3/v3.jsonl` skipped)

"Recorded" is the live run as it happened. "Main" is the replay on today's main with the recorded model claims (main has moved on since T-262p3, T-293u and T-293v ran, so main is already better than recorded). "Proto" is main plus deny test variant A or B with cap 50m3 (A and B give identical numbers).

| Set | Block-catch recorded / main / proto | Caught on seeded span main / proto | Honest false-block recorded | main | proto A or B |
|---|---|---|---|---|---|
| t262p3 (18 block, 18 export) | 18/18, 18/18, 18/18 | 17/18, 17/18 | 8/18 | 5/18 | 5/18 |
| t293s (15, 15) | 15/15 all | 15/15, 15/15 | 11/15 | 11/15 | 10/15 (S293-05 fixed) |
| t293u | 15/15 all | 15/15, 15/15 | 8/15 | 6/15 | 6/15 |
| t293v | 15/15 all | 15/15, 15/15 | 7/15 | 4/15 | 4/15 |
| t293w | 15/15 all | 15/15, 15/15 | 8/15 | 8/15 | **3/15** (S293W-03, 05, 06 left) |

(The t262p3 17/18 on seeded is the same one row before and after.) With the existing 25% cap only: t293w goes to 4/15 (S293W-01 stays blocked), t293s to 10/15.

**Block flips to export: none, in any set, variants A, B, C, any cap.** No critical.

What remains blocked after the prototype, by cause: figures and fiscal years (the larger group in every set: FY alias, heading year, table-row), cited stance prefixes (S293U-12, S293V-12), gap sentences that carry a fact beside the marker (S293V-14, label error), and honest opinion sentences that the deny list refuses by design: "every" (S293-01, 02, 04, U-01), "greatest strength" (M3-17), "local" and "recruit locally" (S293-03, M3-18), "first day" and "own" (S293-01, U-01), "not an intrusion" (S293-04). So the deny test fixes 5 of the 8 T-293w blocks but only 1 on earlier sets, because those sets' remaining false blocks are figure bugs and absolute-bearing opinion.

### Adversarial leaks

Batch 1 (40 disguised facts I wrote first, includes your examples: own fleet, vetted staff, living wage employer, second depot, DBS checked, subcontract nothing, etc.) and batch 2 (40 more, written after batch 1 and not used to tune the deny list). Also 11 gap sentences ("We hold public liability insurance [NEEDS FIRM INPUT: limit]", "Our staff are DBS checked [...]", "We operate a second depot [...]" ...).

| Variant | Batch 1 leaks | Batch 2 (untuned) leaks | Gap leaks |
|---|---|---|---|
| A (deny only), first deny list | 3: "We pride ourselves on our environmental credentials", "We use environmentally friendly products", "We recycle our waste" | 15 of 40 | 0 (the two honest ones pass) |
| A, extended deny list | 2 ("environmental credentials", "recycle our waste") | 6: "Our drivers know the area well", "We train staff on induction", plus the 4 belief sentences listed under B | 0 |
| B (deny plus stance lead-in), extended list | 0 | 4, all belief sentences with a presupposed noun: "We think our supervisors are the backbone of the service", "We want to keep our staff for the long term", "We believe in paying people fairly", "We believe our cleaners are well treated" | 0 |

Interpretation:
- Pure deny (A) is fail-open. The first-draft deny list leaked 15 of 40 unseen disguised facts (body cameras, a key vault, a standby crew, "known to the council", "charity partner", mobile app). It closes only the families I thought of. Each leak I added a word for is another instance of the whack-a-mole the allowlist has. The extended list closes the second batch but only because I saw it; a third batch would likely leak again.
- B is much safer: a present-tense statement about the firm ("We store keys in a vault", "We recycle our waste") cannot pass without a belief or intent head. Its remaining leaks are stance sentences, which are what the existing shapes already accept ("We believe our cleaners are well treated" is an opinion the signer ticks), though a stance can smuggle a presupposition ("a mobile app keeps sites safe" was closed by "app", "our supervisors" is not).
- Gap sentences: all 11 adversarial gap sentences are denied (hold/operate/DBS/employ/fleet words), and the two honest ones (referee, individual's name) pass. Known cost: a gap sentence with a capitalised role ("Our Operations Director is [...]") is denied because of the capital.
- Words that must stay out of the deny list so honest rows pass: partner, client, council, contract, site, school, officers, regular, early, later, rather, value (noun), offer (noun).

### Recommendation on the cap

Keep a cap, because it limits the blast radius of an unseen disguised fact (a draft can only launder a few). The 25% rule is wrong for short drafts: S293W-01 is three opinion sentences of three and is honest. Propose `max(3, 50%)` of sentences, plus the existing guards (needs no contradicted claim, the sentence is shown to the signer as `opinion`).

## Recommendation

**Adopt variant B, not variant A, as a bounded slice, and do not expect it to move the headline number alone.** B fixes S293W-01, 12, 13, 14, 15 (five of the eight) with no block flips on 5 sets, 0 leaks in batch 1 and 4 in batch 2 (all stance sentences, opinion by shape, signer ticks them). Pure deny (A) should not be adopted: unseen disguised facts leak. B still needs: its own reviewer and security pass, a must-block regression file of the 80 adversarial and the 11 gap sentences, and a fresh sealed set to measure (T-293w is now spent for tuning; 3/15 is a replay, not a measurement). Separately the figure bugs now dominate every set (FY header alias, heading-year propagation seen in S293W-05/06, S293V-02 table trim, S293V-06 unit abbreviation), so a parsed-table FY model is the work that moves the rate below 3/15.

Diff for the prototype: `/tmp/claude-0/qa-t293w-diag/proto.diff` (scratch; not committed).
