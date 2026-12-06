# VoiceCheck Enterprise: design handoff v3

**Build target for Stage 18 / D55.** D67 replaces Direction D; D69 keeps D47 username sign-in and
server-managed accounts for delivery. This document describes the intended application, not a claim
that the screens or backend have shipped. The [corrected preview](voicecheck-enterprise-d67.html)
is a visual reference with invented records and interactions. The original, SHA-pinned
[proposal](voicecheck-enterprise-proposal.html) and [HANDOFF-v2](HANDOFF-v2.md) remain history.

**Source priority:** use the repository's order: approved decisions, SRS, SDD, Execution Plan,
then proposal. [`docs/api_design.md`](../api_design.md) describes the current and approved target
API; this handoff translates those sources into screen behavior. The current eight-field API and
six app routes remain current until their implementation PRs merge. The preview's `PREVIEW_API`,
generated scores, fake notes and timers never enter the application.

**Recorded document conflict:** SRS v4.1 FR-08 and FR-30 still name Direction D/HANDOFF-v2 and
FR-30 still calls Overview a stub. Approved D67 supersedes that visual direction and assigns
Overview to the existing `GET /api/stats`. Khalil's reviewed SRS v4.2 update must reconcile
those lines; this handoff must not be used as a silent SRS amendment. D70 also replaces SDD
v2.0's staging references with the production host until its reviewed SDD update lands.

**Owners and sequence:** Malak specifies this handoff and builds B1 + shell; Khalil builds Analyse,
Result, History, the note filter and Live screen against Iheb's reviewed L1 contract; Iheb owns the
L1 backend and Administration; Donia owns Overview; Malak owns Flagged reviews. Phase 1 (shell,
Analyse, Result, History, Live) is due Thu 10 Dec. Phase 2 (Overview, Flagged reviews) is due
Fri 18 Dec. The screen PRs update the shipped [`HANDOFF.md`](HANDOFF.md) as each screen lands.

## 1. Routes, data and ownership

| Screen | Route / source now | Build behavior and owner |
|---|---|---|
| Sign in | `/signin`; D47 session API | Username and password, no Explore demo; Iheb's existing flow gets the new shell styling. Email and server roles are **designed, not shipped** (D69). |
| Analyse | `/analyze`; `GET /api/limits`, `POST /api/analyses` | Khalil. Keep shipped S2–S5 validation, progress, errors and session behavior; use the Enterprise upload layout. |
| Result | new result in `/analyze`; saved detail `/history/:requestId` | Khalil. The response is authoritative for verdict, risk, version and notice. A saved result reloads by request ID. |
| History | `/history`; `GET /api/analyses`, `GET /api/analyses/{request_id}` | Khalil. Existing filters, paging and date behavior; display request IDs, not filenames. |
| Live check | new route to be added by L2; `/api/live` target | Khalil screen, Iheb backend. The target WebSocket contract is [`docs/api_design.md` §4.9](../api_design.md); Khalil's review is pending. Do not guess messages from the preview. |
| Overview | `/overview`; `GET /api/stats` | Donia. Replace the current stub using the endpoint's actual fields. |
| Flagged reviews | new route to be added by its screen PR; `GET /api/analyses` | Malak. Synthetic/uncertain only, Pending (`note=missing`) and Reviewed (`note=present`); note writes use the existing `PUT` endpoint. |
| Administration | `/status` plus a Members information tab | Iheb. System status remains; Members says accounts are created by an administrator on the server. No email sign-in or client-managed accounts (D69). |

The production app uses its existing same-origin API client and server session. Do not introduce a
browser-only role matrix, new stats endpoint, member endpoint, local result store or mock analyzer as
part of this design. The `note=missing|present` query is the one additive API change required for
the full review queue (D67). The API and [`HistoryQuery`](../../web/src/api/types.ts) now support it;
the History and Flagged reviews screen builds still need to send the selected value. Counts follow
the note filter as well as dates/search, while ignoring only the verdict filter (§4.4).

## 2. Shared shell and visual system (B1)

- **Structure:** keep the prototype's 232 px left rail on desktop, content area, breadcrumb, cards
  and clear page title. At smaller widths the rail becomes a usable top navigation. Preserve every
  existing route and authentication guard while moving navigation into the new shell. Do not make a
  Result tab that exposes a sample result: the product opens a real new or saved result only.
- **Responsive:** use the preview's 1200, 1000, 720 and 540 px layout changes as a starting point;
  validate the implemented page at 1440, 1024 and **390 CSS px**, light and dark. At 390 px there is
  no horizontal page scroll, verdict text and IDs wrap, the three board values remain readable,
  and controls have at least 44 × 44 px hit targets. Desktop preview screenshots alone do not
  establish the 390 px gate.
- **Tokens:** port the preview's light and dark palette, spacing, typography, border, focus and state
  colors into [`web/src/styles/tokens.css`](../../web/src/styles/tokens.css). No raw color in a
  component stylesheet. Keep the existing theme storage and system-preference behavior. Test text
  and control-boundary contrast in both themes; do not assume the preview's values pass WCAG.
- **Fonts:** self-host Public Sans 400/600 and IBM Plex Mono 400/600. The corrected preview's
  [`fonts/`](fonts/) contains WOFF2 references. In the built app, serve font files from its own
  origin so the CSP `default-src 'self'` works; do not fetch Google Fonts or use the prototype's
  inline styles. Public Sans is for interface text; IBM Plex Mono is for numbers, times, request
  IDs and technical values only.
- **Components:** create shared card, primary/quiet button, verdict chip, request-ID text, empty
  state and board/window primitives. Verdicts always include a word and icon as well as color.
  The focus ring stays visible; loading, error and disabled states use text, not color alone.
- **Navigation behavior:** keep the existing skip link, `aria-current="page"`, browser Back/Forward,
  heading focus and session-expiry redirection. Unsaved notes retain the existing leave warning.
  A screen change must not leave stale data from the previous request visible.
- **Product copy:** use the existing application's US “Analyze” spelling in labels and headings.
  The prototype's “Analyse” is a visual reference, not a copy change.

## 3. Phase 1 screen specifications

### 3.1 Analyse

- The upload card uses the Enterprise layout, but allowed formats, size, duration and deletion text
  come from `GET /api/limits`. Do not copy the preview's displayed limits or MP3 allowance into
  code. The API validates again; client checks only improve feedback.
- Keep S2–S5 states from [`HANDOFF.md`](HANDOFF.md): limits loading/unavailable, empty or unsupported
  file, too large/long, corrupt audio, progress, service unavailable, timeout, network failure,
  session expiry and retry. D63 adds `no_speech` when its API implementation ships.
- The selected file's original name is not displayed, stored in app state after upload, written to
  local storage, analytics or logs. The control may inspect its extension for validation while the
  user selects it, then show “Recording selected” with allowed size/duration information. A result
  is identified only by the server `request_id` (D67 (4)).
- No “Use sample recording”, “Run demo analysis” or simulated success path ships. Use the current
  authenticated upload and show the server's `notice`; a mock backend result must be clearly
  identified from server status and never presented as detector evidence.

### 3.2 Result and decision board

- One component handles authentic, uncertain and synthetic; verdict and risk come from the response,
  never from a browser threshold calculation. Keep the main order: verdict and decision-support
  notice; risk and explanation; calibrated score/board if available; per-window timeline if
  available; recommended actions; request metadata; collapsed Technical details and note controls.
  Confidence stays **only** in Technical details, especially for an uncertain result.
- D63 target: use `spoof_probability`, `threshold`, `uncertain_band`, `policy_provenance` and ordered
  `windows` from `AnalysisDetail` (see [`docs/api_design.md` §5](../api_design.md)). Do not derive
  `p` from `confidence`, infer a window verdict from `p`, or hardcode a model/profile/policy version.
  `GET /api/analyses` gives summaries without windows; load detail for the timeline.
- **Until D63 ships:** the current eight-field response has no `p` or windows. Show **“Exact score
  not available”** with the returned prediction and risk. HANDOFF-v2 §5.9 permits a version-keyed
  `risk-v1` display table (0.270 / 0.633 / 0.997); use it only for that known version and remove it
  when D63 is implemented. For an unknown policy version, omit the board rather than invent edges.
  Do not show sample timeline cells or claim that mock/old results have scores.
- **Board when values are available:** show calibrated `p` on a 0–1 **nonlinear** scale, labeled
  “Nonlinear scale” on screen. Draw the lower/upper uncertain bounds and threshold from the same
  response. Major labels **0.270, 0.633, 0.997** are required for the frozen `risk-v1` example at
  every width; if a later version has different values, label its returned lower/threshold/upper
  instead of retaining the old numbers. Explain the threshold as the val-B EER point and the band
  as fitted for the deferral target using returned policy provenance, never a generic promise of
  accuracy. The drawing has an equivalent text description for screen readers.
- **Timeline:** order complete 2 s windows by the API's `index`, showing start/end, server label
  and `p` for kept windows. `no_speech` has no `p`, uses a neutral marker and does not contribute to
  the file mean. Omit trailing fragments under 2 s. A list/table supplies the same data without
  relying on color or chart position. If `windows` is null, omit the card.
- The visible identifier is the request ID. Format the API's UTC `created_at` in the user's local
  time with a matching timezone label; do not print a fixed “GMT+1”. Keep the decision-support
  notice that a result does not prove fraud or establish identity.

### 3.3 History

- Keep request-ID search, verdict/date filters, paging, newest-first order, loading, empty, no-match
  and retry states. Use the server's `total`, `counts` and `items`; never manufacture rows. A result
  link opens `/history/:requestId`, and Back restores filters, page and scroll.
- Each row shows analyzed time with its timezone, request ID, verdict word/icon, risk and note
  presence. No original audio filename or main-list confidence. A narrow viewport uses labeled
  stacked rows rather than hiding essential columns.
- When D63 extends list items, their scalar policy values may support summaries. Windows still
  require the detail endpoint. If the selected result has null D63 fields, use the score-unavailable
  Result state rather than filling gaps from the preview.

### 3.4 Live check

- The page has an explicit consent/notice step, Start/Stop, a visible listening indicator, a
  running verdict, and an ordered window timeline. State that the other party's consent **may be
  legally required**; do not claim the check verifies identity or proves fraud. When stopped,
  microphone capture ends and the page reports the final server result or an error.
- Follow the target [`/api/live` WebSocket contract](../api_design.md) in §4.9 for the handshake,
  `ready`, ordered `window_update` and `trend`, `final`, error and Stop behavior. Read limits from
  `ready`, including the mock marker; do not hardcode them. Khalil's contract review is pending,
  and L1 is not built. A mock can drive the screen before L1, with a visible mock marker.
- D52: complete, non-overlapping 2 s windows; the server applies the F3 speech filter and frozen
  bundle. Every kept window is scored and counts in the **mean of all kept windows since Start**.
  With fewer than three kept windows, show the scored windows and “More speech needed” but **no
  running verdict**. A `no_speech` window stays visible and contributes nothing. Once warm-up is
  met, display the server's verdict from that running mean. The last-five-kept mean is an unlabeled
  trend only. At Stop, a short remainder is dropped; the final rule is the same D34 file rule.
- Do not stream audio or store per-window PCM outside the approved L1 path. Handle permission
  denial, device loss, interrupted connection, pool/full admission and server timeout as distinct
  recoverable or terminal states according to the reviewed contract. No browser-generated verdict.

## 4. Phase 2 screens and Administration

- **Overview (Donia):** `GET /api/stats` supplies totals, verdict counts, `days`, uncertain share,
  median processing time, `awaiting_note` and `time_zone`. Keep the Enterprise card/chart layout,
  but render only fields actually returned. The recent pending-review list comes from
  `awaiting_note.recent`, with request IDs, not filenames. Charts need an accessible table view;
  show empty, loading, stale and unavailable states without invented numbers. Do not infer version
  change markers unless an approved endpoint provides them.
- **Flagged reviews (Malak):** query synthetic and uncertain analyses only. Pending uses
  `note=missing`, Reviewed uses `note=present`, both with the existing paging and filters.
  Detail opens by request ID; the existing `PUT
  /api/analyses/{request_id}/note` adds, replaces or removes the single note, with unsaved-change
  confirmation and error/retry states. The `awaiting_note` field of `GET /api/stats` gives an Overview summary;
  it is not a replacement for the paged full queue. No new review endpoint or note history.
  The implementation route is `/reviews`. It keeps status, request-ID/date filters and page in the
  URL, opens `/history/{request_id}` with a return link to the same queue, and reuses the existing
  detail note editor. Results expose request IDs and notes, never original filenames or audio.
- **Administration (Iheb):** retain the `/status` System view. The Members tab is informational:
  “Accounts are created by an administrator on the server.” D68's email, roles and member actions
  remain designed but unshipped under D69. Do not create clickable fake management controls.

## 5. Acceptance and handover checks

For each screen PR, the owner records its handoff sections and current/target API dependencies,
updates [`HANDOFF.md`](HANDOFF.md) for what is actually shipped, and provides:

1. Real screenshots beside the corrected preview at 1440, 1024 and **390 CSS px**, light and dark.
   Review long request IDs, board labels, focus, overflow and browser zoom at 200%.
2. Passing route/component/e2e tests for loading, success, empty, error, session expiry and Back;
   D63 score unavailable and null data; Live warm-up/no-speech/Stop when L2 lands.
3. axe e2e on relevant states with WCAG 2.0, 2.1 and 2.2 A/AA in light and dark, plus manual
   keyboard and at least one screen-reader pass. Charts have data tables; verdicts and live updates
   have accessible text. The D55 usability test follows its fixed script with 3–5 outsiders and
   SUS ≥ 68; it has no extra flagged-review task (D67).
4. Verification that no raw color escaped `tokens.css`, fonts load from the same origin, no
   original filename is displayed or stored, and no preview fixture or demo success path shipped.

**Open at handoff preparation (29 Nov):** true 390 px visual review and accessibility checks of the
corrected preview; Khalil's review of the merged L1 contract in `docs/api_design.md` §4.9;
D63 implementation; HANDOFF-v3 reviewer sign-off.
These are gates for accepting the built screens, not evidence that the preview implements them.

AI assistance: Codex drafted this specification from the approved decisions, current API contract,
corrected preview and existing handoffs. Malak and the screen owners review it before acceptance.
