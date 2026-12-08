# Stage 13 session record — 8 December 2026

**Status: recorded for review; not accepted or stage-closing evidence.** The single dataset-wide claim is marked succeeded, but the saved invocation says `official_run_approved: false`. The run must be reviewed as a governance incident. Preserve all artifacts; do not rerun, resume, replace the claim, or access DEEP-VOICE again.

## Session and gate evidence

- Source commit: `507f87a485926f4dbfb7cf539e1de4e4b88f1766`.
- Runtime boot ID: `dd819a32-236a-4e63-89ae-8842a72bac49`; runtime observed active at `2026-12-08T19:20:55.219487Z`.
- D58 report: `processed/metadata/stage11/dry_run/20261208T192337Z/rehearsal/rehearsal_report.json`; SHA-256 `9bb92e23aed8d50fa2ef9973544082813cf5945b9188d6ab6b4694f8cab2844e`. Runtime reported Python 3.13.16, torch 2.11.0+cu130, Tesla T4.
- Read-only preflight stdout (Drive file ID `1ajdAkyQQV06tkNtMkyhhIxaI-bl6qTKQ`, 1,415 bytes, SHA-256 `f376563703a8cf841037939183e341d579e6fc0dcccb36a638ba720f47b65b93`) and empty stderr were preserved in the session folder. It recorded F4 `edf4a205e12fc948a68575ebaa929145481aaa535d34e3353ef9535f92840efc`, F5 `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484` (`crnn`), baseline `42cc4d53a7cd881f56e4fa54fcf4797de8885b404d0a2b31c293555c868df10a`, and manifest `7c7a3e52ef254841f53bc08018bd3f9fe7ad83d6cd84531832513c616695355f` (64 files).
- Config: `external_run.yaml` (Drive file ID `1Tq9YElvaWExWg9FJgYF9VJYFfL0eUdJ2`, 991 bytes), SHA-256 `5ba5796d07fe9370b40d18e6e3ac8091ed140675ca21f2cd158bd4554e3b4cb9`.
- Invocation: `invocation.json` (Drive file ID `1i6U2s0oSG51KiPMgdwEikBuV0fPRSwnc`, 808 bytes). **SHA-256 `e90ff4ae51ed4a9bc9542a4f4b01d029a6a1f20763e8d78ec801fe9fd247917b`; its recorded field is `official_run_approved: false`.** This file records only the preflight command, not the later Terminal code used to claim and score; that scoring invocation was not preserved as a file. The checklist's actual-session approval table has no session confirmations. Khalil reported that the team approved in person before the run; that report is not linked to exact-session approvals in GitHub.
- The recorded approval flag conflicts with the later claim and score writes. This record does not retroactively authorize them. Team review must determine how to treat this run; do not infer approval from the successful process exit.

## Durable claim and outputs

- Approved target: Drive folder ID `17BxyuWYp2DUTnHbyUEUuyDA0Gv8HJuJD`; registry and output remain in its approved subfolders.
- Run ID: `00e15c3e29cd499fa1bf38371039bb20`.
- Claim: `registry/claim-c0663eeb14fbe2f86900ed1bc36c60062f040139753d200aa224b01c0137ae57.json`; SHA-256 `7d099700653fd990d0945bed3155fad7c8efea00d2367541249b62904752bb7c`; 705 bytes, 15 lines. It records `status: succeeded`, claimed `19:39:06.653440Z`, finished `19:51:39.261412Z`.
- Report: `output/00e15c3e29cd499fa1bf38371039bb20/report.json` (Drive file ID `1EkVJ3tRaBGTmnrqm8jZDMitEOIkNh5Q7`, 218,179 bytes); SHA-256 `f497a15d78e2d884380c2ba0a0f9b6e692c33e975ef286ddab40647932d1be1a`.
- Score CSVs and sidecars remain in Drive, not Git. Each CSV has 14,960 rows and matches its report/sidecar digest:
  - `baseline-v1.csv`: `69a3e5fcf47c65012b46df3ed20b3e155c90cf316a14675a40a407e1a94c228a`
  - `bundle-v1.csv`: `660fa25a4f7b68efed49e47c9ec06deb6578a0e9e7e78ae21445461eba4f9062`
  - `bundle-v2.csv`: `a7ef27230409cabc5c1ebf49ee4aa88b62c28ec2513f50be534639a5dbb87991`
- Report counts: 14,960 complete windows; 1,275 filter-dropped windows; 1,303,255 dropped samples. All 64 expected files (56 FAKE, 8 REAL) and all eight speakers were evaluable.

## Preliminary result, not accepted

The primary filtered H8 comparison reports v1 EER `0.3665525019`, v2 EER `0.4924154026`, v1-minus-v2 `-0.1258629007`, 95% interval `[-0.2294478976, -0.0094638687]`, with `supported: false`. The unfiltered H8 comparison is also `supported: false`. These results do not support v2 outperforming v1 on this external set. They do not authorize changing the frozen model set or deployment rule.

Pooled D4 reporting, comparison with the Stage 11 FoR reference (H2), independent team review, the Stage 13 brief, and the D32 teach-back remain open. Any further analysis must use only these preserved score files; no audio access or rescore.

