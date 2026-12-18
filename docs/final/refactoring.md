# Refactoring and optimization

**Snapshot:** 2026-12-18 · **Midterm report:** [`../refactor-optimization-report.md`](../refactor-optimization-report.md)
([PDF](../refactor-optimization-report.pdf), Khalil Dridi, PR #72) · **Load test:** [`../report/p4.md`](../report/p4.md)

Every change below went through a pull request with review and green CI. The numbers are taken from the
cited records; nothing here is re-measured.

## Midterm refactor (PR #72, 31 Oct 2026)

Khalil audited the code with Ruff, Radon and Coverage.py, fixed the two lint findings, and measured
before and after on the same scope (`api/` and `src/`, 937 tests):

| Metric | Before | After |
|---|---|---|
| Scoped Ruff findings (E4/E7/E9/F) | 2 (F541, F401) | 0 |
| Statement coverage | 88.92% (3,748/4,215) | 88.92% (unchanged) |
| Branch coverage | 79.80% (1,047/1,312) | 79.80% (unchanged) |
| Radon complexity | 342 blocks, mean 4.61, maximum 37 | unchanged |
| Full suite | 937 passed | 937 passed |

The report lists further refactoring candidates (feature-cache coupling, long orchestrator functions) that
the team chose not to change during governed research stages.

## Lint cleanup at the final submission (Ruff, 18 Dec 2026)

Ruff 0.17.8 with the midterm rule set (E4/E7/E9/F) on `src/`, `api/`, `tools/` and `tests/`, now pinned in
[`ruff.toml`](../../ruff.toml):

| Metric | Before | After |
|---|---|---|
| Findings | 70 (src 3, tests 67; api and tools 0) | 25 (src 1, tests 24) |
| Unused imports (F401) | 13 | 0: removed; the affected tests pass (404 passed) |
| Pytest fixtures read as redefinitions (F811) | 31 | not reported: switched off for tests in `ruff.toml`, with the reason |
| Deliberately repeated dict key in a test (F601) | 1 | not reported: switched off for that one file, with the reason |
| Remaining style findings | — | 9 E402, 8 E702, 5 E741, 2 E731, 1 E701 |

No logic changed; the remaining style findings are left so as not to edit governed code after the freeze.

## Optimizations after the midterm

| Change | Before | After | Evidence |
|---|---|---|---|
| **Analysis execution**: worker thread replaced by a bounded process pool | A timed-out analysis kept running in its thread, and timeouts could pile up (Entry 116) | K spawned worker processes; a timed-out analysis is terminated and its worker replaced; a full pool answers `503` with `Retry-After`, with no queue | D53 (2); Entry 214, PR #162 |
| **Memory bound on uploads** (decoded-size check) | A maximum-size FLAC raised one worker's peak memory (VmHWM) to about 800 MB (Entry 217) | Uploads above 10,485,760 decoded samples are refused before inference; with K = 2, the bound workers plus the idle stack use at most 2.15 GiB of the 3.0 GiB limit | D71 (8), Entry 320; P4.9 |
| **Capacity values set by measurement** | Mock values: K = 2, `Retry-After` 30 s, worker start 20 s; analysis timeout not measured | Measured on the production host (D75): K = 2, L = 3, `L_MAX` 1.5 s, analysis timeout 10 s, `Retry-After` 5 s, worker start 40 s | Entries 214, 217; D75; P4.9 |
| **Store**: SQLite replaced by PostgreSQL | One SQLite file inside the API container | PostgreSQL behind the same repository interface, image pinned by digest, non-superuser app role, CI tests on PostgreSQL | D53 (4); Entry 207, PR #155 |
| **Edge protection behind the tunnel** | Behind Funnel all visitors shared one sign-in rate-limit bucket; nothing bounded how many upload bodies nginx buffered | Per-visitor limit from `X-Forwarded-For` trusted only from the sidecar; a global backstop; at most four buffered uploads | ADR 0020 points 7 and 12; Entry 331; F11b (1)–(2) passed |
| **Model robustness**: v1 (F4) replaced by v2 (F5), trained with augmentation and selected on a robustness metric | F4 EER under unseen white noise 0.2326 | F5 EER 0.0826; paired gain 0.15, 95% CI [0.131, 0.167] (H9 supported) | D49, D50; Entry 349 |
| **Live latency** | — | After warm-up, each live window took 0.11–0.18 s on the production host; the first two windows after a restart took 2.30–2.52 s | P4.8, P4.11 |

## What was not optimized, and why

- **No formatter, and Ruff is not a CI gate:** applying either would have changed most files during the
  governed delivery weeks ([implementation.md](implementation.md)).
- **The cold start of live analysis** (the slow first windows) was not investigated; `L_MAX` was set to
  cover it (D75 (3), (8)).
- **GPU inference** was not needed under the D53 (1) rule; the question stays with D53 (1).
