# T-387 build: private landing page

- Route: `/welcome` (public, not linked from any nav or page). Page: `app/frontend/src/pages/welcome.tsx`; routed in `App.tsx` (added to PUBLIC, and served during an auth outage).
- Content: problem, 4 steps, screenshots, limits (from gtm/LIMITS.md incl. claim-check misses and false blocks), differences vs other tools (no competitor names, no prices), 7 FAQ items, contact via SUPPORT_CONTACT. CTA is "Sign in (demo accounts only)". No price, trial or sign-up.
- Screenshots: REAL, taken with Playwright against the demo-seed app (Harrowmere sample pack S04): `app/frontend/src/assets/welcome/welcome-{checklist,draft,coverage}.png`. Loaded with `import.meta.glob`; a missing file shows a labelled placeholder box. Page says the sample's drafts and checks are recorded and scripted.
- Backend: `app/spa.py` CLIENT_ROUTES gains `/welcome` (needed or a refresh 404s; `test_client_routes_match_the_frontend_router` enforces it). New test `test_welcome_landing_route_is_served_and_noindex` (GET and HEAD, x-robots-tag noindex).
- noindex: meta robots in `index.html` (unchanged) plus global x-robots-tag header; both tested.
- Tests: frontend `npx vitest run` 315 passed (10 files; 5 new in `welcome.test.tsx`), run twice; `npm run build` ok; `check_built_html.py dist/index.html` ok. Backend `test_spa.py` + `test_platform.py` 166 passed (local Postgres 16).
- Review points: the page's figures are copied from LIMITS.md/SALES-SHEET.md; recheck if those change. The screenshots show the sample banner and the fictional firm only.
