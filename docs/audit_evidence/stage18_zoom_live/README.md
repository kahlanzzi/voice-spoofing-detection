# Stage 18 Overview and Flagged reviews: zoom and live-stack review

Date: 10 Dec 2026. Scope: the separate 200% browser-zoom and running-stack checks in HANDOFF-v3 §5 for Overview and Flagged reviews. This is local acceptance evidence for teammate review, not a production or model-result claim.

## 200% browser zoom

- [verified] Microsoft Edge showed **Zoom: 200%**. On the local sample-response view, Overview's cards, activity chart, data-table link, Needs review list and long request ID, and Flagged reviews' pending/reviewed lists, filters, result link and note stayed reachable without visible horizontal page overflow in a roughly 960 px browser window. The sample server served the bundled font files (HTTP 200); its routing did not exercise nginx.
- [verified] After the font-route correction, the built app was reopened in Edge at 200% with its bundled fonts served by nginx. The Overview empty state and Flagged reviews pending empty state, headings, navigation, status tabs and filters remained readable and reachable in a 1920 px window. The font files themselves were checked through nginx; see below. The browser zoom was reset after review.

## Running-stack check

- [verified] An isolated Docker Compose project built the current web and API sources behind nginx, with its own PostgreSQL database and a disposable analyst account. The API used the **mock analyzer**. The existing stack on port 8001 was not changed. The isolated stack used loopback port 8003.
- [verified] Through the running app, sign-in succeeded; Overview loaded the two periods and the no-analyses state from `GET /api/stats` (nginx log: 200). Flagged reviews loaded Pending review and Reviewed from `GET /api/analyses` (nginx log: 200), with the appropriate empty states. At a 390 CSS px browser viewport, neither page had horizontal document overflow (`innerWidth` 390, `scrollWidth` 375). Applying a request-ID search changed the review URL to `/reviews?q=abc`, announced zero matching results and kept focus on **Apply filters**.
- [verified] A generated two-second WAV was then analyzed through the normal UI using the isolated stack's mock analyzer. Overview showed **1 analysis**, **1 Likely synthetic** and a Needs review link for the new request ID. Flagged reviews showed the result in Pending review; its result link opened the stored details, saving a disposable review note removed it from Pending and placed it in Reviewed with the note and a View review link. The populated Reviewed page and Overview each had no horizontal document overflow at 390 CSS px (`innerWidth` 390, `scrollWidth` 375). No original filename appeared in the observed result or queue views.
- [verified] The first built-stack pass found four `GET /fonts/*.woff2` requests returning 404 even though the files were in the image. The catch-all nginx rule blocked `/fonts/`. This branch adds a file-only `/fonts/` route with the existing security headers and no immutable cache rule. After rebuilding, `nginx -t` passed; all four bundled fonts returned HTTP 200, `font/woff2` and `X-Content-Type-Options: nosniff`; a missing font returned 404. The focused nginx test run reported `25 passed, 2 warnings in 1.23s` in an isolated Python 3.13 container.

## Limits and gate

The running-stack data was generated locally. One synthetic mock result and note were manually exercised; the uncertain verdict, production model, production host and real user records were not. The populated sample view was checked at 200% with locally served fonts and is not a live-service result. No external dataset or real speech recording was used. The earlier spoken Narrator result is Malak's report in [`stage18_narrator/README.md`](../stage18_narrator/README.md). Team review of this evidence and broader HANDOFF-v3 screen acceptance remain open.

AI assistance: Codex operated the local test stack and browsers, found and fixed the nginx font route, ran the checks above, and drafted this record for teammate review.
