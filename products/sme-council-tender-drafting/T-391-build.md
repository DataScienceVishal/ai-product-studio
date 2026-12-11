# T-391 part B (G4 gap 12): terms, support placeholder, AOAI deployment type

- `app/frontend/src/pages/legal.tsx`: Terms expanded to 10 short DRAFT clauses (service, acceptable use, content and licence, AI output disclaimer, trial/no warranty, liability cap placeholder, suspension and deletion via Settings, changes, England and Wales). Privacy gains "Azure OpenAI deployment type".
- Deployment type stated: Global Standard. No type is configured in infra: `app/infra/main.bicep:49-50` sets only the endpoint and deployment name (`gpt-5-mini`). The design default of Global is from `app/backend/app/aicost.py:28` and `app/DATA.md:54`. Text says prompts may be processed in any Azure region.
- `app/frontend/src/support.ts`: `SUPPORT_CONTACT` placeholder, used in Privacy, Terms and a new Help FAQ entry. Documented in `app/README.md`.
- Tests: new `pages/legal.test.tsx` (3 tests). Frontend: 9 files, 310 passed. Build OK.

## Review fixes (reviewer T-391 CHANGES)
- Privacy: removed "not only France Central" and "resource's own region"; now "stored data stays in the Azure geography of the Azure OpenAI resource, which the operator confirms". DATA.md:54 and the Help FAQ aligned (Global Standard assumed). Terms clause 3 now reads "Azure OpenAI does not use prompts to train models (Microsoft's stated policy)". Weak test regexes tightened, negative assertions added.
- Vitest run twice: 310 passed both times, no flake seen. Build OK.
