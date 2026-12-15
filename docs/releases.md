# Production releases

One row per release tag deployed to the production host (D70, D71; ADR 0020). The host steps are in the
runbook; the evidence for each deploy is in the log entry named in the row. Values marked [stated] were
reported by the operator, not read from an output.

## Releases

| Tag | Tag type | Commit | What it carries | Images (`vsd-api`, `vsd-web`) | Deployed (Tunis) | Checks |
|---|---|---|---|---|---|---|
| `v0.1.0` | annotated (Iheb, 1 Dec 2026 13:56, "First production release (D70 (2), D71)") | `a5a99b7` | First production stack, mock analyzer | tags `vsd-api:v0.1.0`, `vsd-web:v0.1.0`; digests not recorded | date not recorded | Runbook Parts A–C (host, stack and sidecar, outside check, reboot, backup) |
| `v0.2.0` | lightweight | `4fee79a` (merge of #207) | F5 served by `analyzer: bundle` (D48 (5), D63; schema 0002; Entry 261) | `sha256:d1d0e3be…fef8c9ea`, `sha256:d90549d5…ee7794ddc` (runbook Part D: identical to the release) | Sat 12 Dec [stated] | Runbook Part D passed [stated]; F5 manifest `64d7464e…ba484`, no mock tag (D11) |
| `v0.3.0` | lightweight | `b1164e3` | L1 `/api/live` (#236, Entry 296), the Q1 decoded-size bound and the fix PR (Entry 320) | `sha256:bf907423…cbab13`, `sha256:717bf56b…e8e7694` | Sun 13 Dec, 22:31–23:05 | Runbook Part E, E1–E12 pass; F5 manifest `64d7464e…ba484` (E11) |
| `v0.3.1` | lightweight | `0a6269e` (merge of #283) | nginx upload slots and per-visitor sign-in limit (#280, Entry 331); the P4 values (D75: decision PR #283, Entry 336) | `sha256:d57cb11e…2d59f0d`, `sha256:4e43a20d…0502c38` | Mon 14 Dec, 16:46–18:16 (Khalil host, Iheb steps) | F1–F12 pass; F8b running digests = release; F11 pass; F11b (1) and (2) pass; F11b (3) not passed, recorded as a known limitation (Donia); evidence on Drive `v0.3.1 deploy/` |

## Tag types

`v0.1.0` is an annotated tag (tagger, date and message stored in the tag). `v0.2.0` onward are lightweight
tags: a name for the merge commit and nothing else, so the tag itself records no date or author. This table
is the record instead: who deployed, when, and against which images. The difference is not a decision; it is
recorded here so that `git cat-file -t` showing `tag` for one release and `commit` for the others is not
read as a mistake. Tags are created only by the repository admin (Open item: tag ruleset).

## Rollback

The previous row is the rollback target. The runbook's rollback steps start the previous image tag with the
same volumes (`docs/setup.md`, "Start the previous image tag"); the database is never rolled back without
the pre-deploy backup.
