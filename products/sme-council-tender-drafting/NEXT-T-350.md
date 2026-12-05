# NEXT: T-350 slice 1 (branch p/sme-council-tender-drafting/T-350, head 584628c8)

Built by run f45b (T-350-build.md): new block-only module app/backend/app/tender/trendclaims.py for three classes:
unsupported multiplier words (doubled/halved/tripled...), monotonic/collective claims ("every year", "both sites"),
and direction swapped without years. Dev probes eval/probes/T-350-dev: invented blocked 8/32 -> 32/32; honest 20/21 both.
Full suite 10769 passed 0 failed; compare harness 2,475 calls 0 block->export, 2 export->block ("double the owned fleet").

Remaining:
1. Reviewer code review + run the sealed eval/probes/T-346 set (main vs branch): expect T346-008/020/023/062/071/083 to block,
   0 invented block->export, report honest over-blocks. Builder never opened that set.
2. Reviewer notes to judge: "improved" accepts any uniform direction; monthly/quarterly headers not read (block);
   named members not found as rows block; the 2 "double the owned fleet" export->block flips.
3. On PASS: rebase/merge onto main, full suite on the exact merged tree, merge, then slice 2 (classes 030 plan-as-delivered,
   033 wrong FY column, 052 restatement, 068 '000 unit dropped).
