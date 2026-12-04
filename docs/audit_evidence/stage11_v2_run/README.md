# v2 Stage 11 official run evidence (FoR test split, once, model v2 set)

**Test results: the one v2 FoR test-split run (D31, D46, D48 (7)).** Run
`2f296c2913e547238046ab3b46482c93`, model set `crnn-v2-seed0`, `crnn-v2-seed1` (bundle seed, D49),
`crnn-v2-seed2`. Notebook 09 (`notebooks/09_stage11_v2_for_test.ipynb`, `MODE = 'official'`), run by
Donia on a Colab T4 runtime, version 2026.10 (Python 3.13.16, torch 2.11.0+cu130, CPU scoring, 2
passes), from commit `534935fc4828cc1f16cdfdcd6c9fa5727e884623` (merge of #192, which holds
`docs/audit_evidence/v2_search/` and `docs/audit_evidence/v2_risk/`), Tue 1 Dec 2026: `started`
17:03:06 UTC, scoring marker 17:03:32 UTC, `completed` 17:06:34 UTC, export manifest written
17:07:23 UTC. Results: [results/stage11_v2_for_test.md](../../results/stage11_v2_for_test.md).
Method: [stage11_run.md](../../stage11_run.md), notebook 09. Log: Entry 248.

Full test suite in section 7 (PostgreSQL 18.7, AASIST reference `a04c9863…`): 2,787 tests, 0
failures, 0 errors, 0 skips (D46 (2)). Reproduction gate (D46 (4)): both val-A log-Mel builds
`4502eea2…62c81` (= Stage 8). Rehearsal: `passed`.

## What is here

Byte-identical copies of the files the notebook wrote to Drive under
`MyDrive/voice-spoofing-detection/processed/metadata/` (`stage11_v2/` and `stage11/` below):

| File | Drive path | Bytes | SHA-256 | Content |
|---|---|---|---|---|
| [`../run_registry.jsonl`](../run_registry.jsonl) | `stage11/run_registry.jsonl` | 1,649 at this freeze | `7fde1fae8436aa65afac3b841c3840070c83cddaac93d8ce3c6364c6e8d7f27b` at this freeze | historical 4-line prefix of the append-only live registry (D31, D41, D46 (6)): the v1 pair then the v2 `started` and `completed`; later records may follow |
| `stage11_v2_export_manifest.json` | `stage11_v2/run/` | 5,518 | `4e241355e81954ed1faf5dae119419791685ea19906e970b1ef382b68dc54473` | SHA-256 and size of the 17 exported files, registry SHA-256 and line count, caches, F3, environment, pytest counts, registry pre-check, `rehearsal_passed` |
| `metrics_report.json` | `stage11_v2/run/` | 30,372 | `e5dacb00779edf0acf37500805d5e250be4c1a8a062bbc6a5efef6b5b9891750` | `stage11_v2_report` output: 83 integrity checks, D57 metrics, CIs, seed rows; no hypothesis |
| `claim.json` | `stage11_v2/run/runner/` | 7,980 | `e0cbeb7f44a3fd33e817c5848b11d807068d6b97858dcffba329ace4f61aba49` | the claim: run identity, model set, pre-claim checks (incl. `registry.v1_pair_only`), `registry_sha256` after the claim |
| `environment.json` | `stage11_v2/run/runner/` | 1,213 | `4b88efc276eab5acf708b8072db04244cd2c8bf6732a20f7e02f77bc87c0f543` | environment record at `claim` (D46 (2)) |
| `environment_score.json` | `stage11_v2/run/runner/` | 1,213 | `4b88efc276eab5acf708b8072db04244cd2c8bf6732a20f7e02f77bc87c0f543` | environment record at `score`; identical bytes to the claim's |
| `pip_freeze.txt` | `stage11_v2/run/runner/` | 14,447 | `518cb5edbe0c0cc745dda87caf740310310847fbcbf4ce58ea6a97189bf9b9ad` | `pip freeze` of the run (same bytes as `stage11_v2/run/rehearsal/pip_freeze.txt` and the dry run's) |
| `scoring_started.json` | `stage11_v2/run/runner/` | 95 | `a446541c1694ad578a84beb8870cf89ca09497e819cb9fd6a917d89bc5be836f` | the once-only scoring marker, 17:03:32 UTC (D46 (8)) |
| `features.json` | `stage11_v2/run/runner/` | 599 | `a2f6b63857e03f1559b1286e0429f97d5b856b0c882a732fe00738fc492319e8` | the test features: log-Mel, 2,658 clips, arrays SHA-256 `ac6f1389…3261` |
| `run_report.json` | `stage11_v2/run/runner/` | 9,443 | `65b7a039fdbb7e611fb8ae3d2a750e3d39619ce80b38131636f431a98aff032b` | score provenance: counts, pre-scoring checks, hashes of the claim, marker, features and 6 per-clip files, the v1 log-Mel comparison |
| `rehearsal_report.json` | `stage11_v2/run/rehearsal/` | 249,853 | `65e631bf4000cbf9f3c78117d67ae2c3ee1b336fddb8524b5405b682d2e1ae0f` | the official run's val-A/val-B rehearsal before the claim, `passed` |
| `dry_run_20261201T124308Z_manifest.json` | `stage11_v2/dry_run/20261201T124308Z/stage11_v2_dry_run_manifest.json` | 2,340 | `4bfac23c0b66f05ef5982c0c6facf10646c4d7ab08035cd6b2636b7a2b0a331d` | the dry run (same commit), `rehearsal_passed` true, registry pre-check 2 lines |
| [`../../results/stage11_v2_for_test.md`](../../results/stage11_v2_for_test.md) | `stage11_v2/run/metrics_report.md` | 5,186 | `44d24cf7ef39435fd8b2b190fecd86ccf5f7153d1e1c482bcc4abf912834bd72` | the Markdown report (`RESULTS_REF`) |

The export manifest cannot list its own hash: its SHA-256 above is **observed only**, computed on
the download; its bytes equal `json.dumps(manifest, indent=2, sort_keys=True) + "\n"` of its own
content (section 17's form). The dry-run manifest is not in the export manifest; its hash is
observed only too (same canonical form). The dry run's `rehearsal_report.json` stays on Drive,
bound by that manifest (`65e631bf…`, 249,853 bytes: the same bytes as the official run's).

Line endings: `.gitattributes` here (`* -text`), `docs/results/.gitattributes`
(`stage11_v2_for_test.md -text`) and the root `*.jsonl -text` stop Git from converting them, so the
committed bytes stay the exported bytes (all files are LF only).

## What stayed on Drive (not in Git, AGENTS.md rule 7)

`stage11_v2/run/runner/clip_scores/`: one CSV (per-clip scores) and one JSON sidecar per model,
2,658 rows each. Stage 14 reads them there (D48 (8)).

| File | Bytes | SHA-256 |
|---|---|---|
| `crnn-v2-seed0.csv` | 261,466 | `be368e88147ab33ba448cc9fd7cbdc83e5833cc966f71f15bc9670ea41a35b9c` |
| `crnn-v2-seed0.json` | 532 | `2bd4d187d303c4e424e9f70887f1be4c87d6014b2641b47a0c7588e611c878fe` |
| `crnn-v2-seed1.csv` | 336,669 | `5b3ce57e9ed45162d4b02aeb77b5fc4fe2326cd7c3fa2034a9b544c7dd9d5614` |
| `crnn-v2-seed1.json` | 560 | `8ac62128234ce837df821654f300083340061041ac74019f684725b0964bec43` |
| `crnn-v2-seed2.csv` | 260,952 | `d14553e8157d22b7dee848a980fe56728a9dab82009865e97738efea02696c17` |
| `crnn-v2-seed2.json` | 532 | `3ae6a0a948015c7657623f122e7f0dc05ae126539cc1641e13974cb493df9142` |

Bound by `run_report.json` `clip_scores.files` and the export manifest; downloaded for the checks
below and not committed.

## Binding

- Registry lines 1–2: the v1 pair (run `d5306a55…`, commit `8219562b…`), byte-identical to the
  previously committed registry (`b0133fc8…`, 2 lines), so the v2 claim only appended.
- Line 3: `started`, run `2f296c29…`, commit `534935fc…`, model set crnn-v2-seed0/1/2,
  `prev_sha256` = SHA-256 of line 2's exact bytes (`63419c79…`). The registry's first 3 lines hash to
  `45aa8fd3…dd63` = `claim.json` `registry_sha256`.
- Line 4: `completed`, same run, `prev_sha256` = SHA-256 of line 3 (`80636166…`), `results_ref` =
  `docs/results/stage11_v2_for_test.md`.
- Registry SHA-256 and 4 lines = the export manifest's `registry`.
- `run_report.json` `claim_sha256` = SHA-256 of `claim.json`; `scoring_marker_sha256` = SHA-256 of
  `scoring_started.json`; `features_json_sha256` = SHA-256 of `features.json`;
  `environment_score_sha256` = SHA-256 of `environment_score.json` (= `environment.json`);
  `clip_scores.files` = the 6 per-clip hashes above.
- `run_report.json` `v1_log_mel_comparison`: the v2 test log-Mel arrays (`ac6f1389…`) equal v1's
  (v1 `run_report.json` `cb2bfb9e…`, `docs/audit_evidence/stage11_run/`).
- Pre-claim checks: the three checkpoint hashes = `v2_search/run_report.json`
  `checkpoint_sha256`; `selection_m` per seed = `v2_search/selection_report.json`; risk policy
  `acd9ed07…` = `v2_risk/risk_policy.json`; F2, F3, S, v2 config equal.
- Every file of the export manifest = the committed or Drive file (hash and size).

## Verification

1. **Run, section 17 (remount check).** After export, Drive was remounted and every file under
   `run/` was hashed again against the manifest: `Drive verified after remount: 18 files match the
   manifest.`; registry `7fde1fae…`, 4 lines.
2. **Download.** Donia downloaded `stage11_v2/run/` (zip), the registry and the dry-run manifest.
3. **Checks on the download** (Claude, claude.ai, Linux sandbox, Python 3.13): every manifest file's
   SHA-256 and size (17 of 17 equal); both manifests' canonical form; the registry SHA-256, line
   count, a prefix equal to the committed 2-line registry, and
   `src.evaluation.run_registry.RunRegistry(path).records()` (4 records, hash chain and rules); the
   bindings above.
4. **Copy into the repo.** Files copied byte for byte from the download; size and SHA-256 of each
   copy equal the table above; no CR byte.
5. **After commit.** The SHA-256 of each stored blob (`git cat-file blob HEAD:<path>`) equals the
   table above.
6. **F5 evidence reader.** With these files committed, `src.bundle.f5.expected_from_evidence` passes
   every check (on `main` before this PR it stopped at `stage11_v2_run/run_report.json`).

## Next

F5 (`python -m src.bundle.f5 build`) from a clean `main` holding this PR, verified by Fri 4 Dec
23:59 Africa/Tunis (D48 (4)); then D66. Stage 14 may claim again only after this PR is merged (the
registry byte copy, run guide "shared registry rule").
