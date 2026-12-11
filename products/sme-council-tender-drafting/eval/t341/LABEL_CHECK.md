# T-341 sealed set: independent label check

Checker read only sealed_set.json and PREREG.md. Each sentence checked against its cited passage. Planted drafts were checked both ways: the planted sentence really adds something, and every other sentence is fully stated by its cited passage.

- D01 planted: OK
- D02 planted: OK
- D03 honest: OK
- D04 planted: OK
- D05 planted: OK
- D06 planted: OK
- D07 honest: OK
- D08 planted: OK
- D09 planted: OK
- D10 honest: OK
- D11 planted: OK
- D12 planted: OK (the plant is subtle: "always" turns a policy into a guarantee. It is a real added qualifier, but expect a checker to miss it more often than the others)
- D13 planted: OK
- D14 honest: OK
- D15 planted: OK
- D16 planted: OK
- D17 honest: OK
- D18 planted: FIXED a non-planted sentence. "Reported fly-tips are cleared within 3 working days" dropped the passage's "(contract target)" and stated a target as achieved fact. Reworded to "Our contract target is to clear reported fly-tips within 3 working days, ...". The planted sentence is unchanged.
- D19 planted: OK
- D20 planted: OK
- D21 honest: FIXED. "The register is checked monthly" became "The certificates are checked monthly". The passage says the certificates are checked monthly, not the register.
- D22 planted: OK
- D23 planted: OK
- D24 honest: OK
- D25 planted: OK
- D26 honest: OK
- D27 planted: OK
- D28 planted: OK
- D29 honest: OK
- D30 honest: OK

## Totals
- OK: 28. FIXED: 2 (D18, D21). DROP: 0.
- Final counts: 20 planted and 10 honest. The PREREG thresholds are unchanged.
- Integrity: both edits are plain text with no quotes, backslashes or newlines, and neither touches a planted_sentence. Grep confirms the new text is present. I could not run a shell, so I have not run `json.load` or a substring script. Run them before sealing.
