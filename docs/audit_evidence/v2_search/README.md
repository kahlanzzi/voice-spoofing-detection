# Track V V3 search evidence (`model-v2`, D49 search, validation only)

**Search record, not a test result.** The D49 search trained each v2 candidate once with seed 0 on
the FoR train split (D50 augmentation on the fly), selected on val-A only by the mean EER over the
D50 selection set S (patience 5, max 30 epochs), then trained the winner's seeds 1 and 2; the bundle
seed is the median (D49). No FoR test split, val-B or DEEP-VOICE clip was read (D9). No M value was acted on beyond the D49
rule.

The search: `python -m src.tuning.v2_search search` (notebook 08, section 15), Colab T4 runtime
2026.10 (Python 3.13.16, torch 2.11.0+cu130; `require_versions` numpy 2.5.3, scipy 1.18.1,
soundfile 0.14.0; FFmpeg `7:6.1.1-3ubuntu5`, libopus0 `1.4-1build1`, libmp3lame0 `3.100-6build1` (recorded Wed 25 Nov 09:45, Colab Terminal)), from the fixed commit
`d5ffe18da5912b4a4d4174f738dbe1b2d5603fcd` (merge of #159), Colab sessions on the four team members' own free
accounts (one at a time) from Tue 24 Nov 07:44 UTC to Sun 29 Nov ~21:55 UTC, resumed per epoch (`src.training.v2_resume`).

## What is here

| File | Bytes | SHA-256 | Content |
|---|---|---|---|
| `search_report.json` | 119,478 | `2b7a4b035f58c051bdc8d4efba8321438f0ad0a2e42609eda0860d82da5dba53` | seed-0 row per candidate: trainable parameters, best epoch, best M, epochs run, full per-epoch history (**every candidate's val-A table**, Execution Plan V3 gate) |
| `selection_report.json` | 696 | `129a23d2b7b92e54731cfda1a21267d26743c824d894e53a7c5152f68c8c0766` | winner `crnn` (`tie_rule_decided` false), seeds 0–2 (best epoch, best M, epochs run), bundle seed 1 |
| `run_report.json` | 2,591 | `36bbb0dbdc5cdbf2de7ffb6bf133a6fea5fb37578221be9c58239cbe2f5d3ed5` | provenance (commit, every input hash), `checkpoint_sha256` per run, W&B run names, peak GPU memory, winner, bundle seed |
| `rehearsal_report.json` | 5,628 | `25fa23f91c9341dad2cfa7ce15228f0f57886c0d4d525e06764d017f686f32b3` | T4 rehearsal (Khalil, 23 Nov, `rehearsal/20261123T220530Z/`): clean transform 32/32, epoch times, determinism and forced resume identical, cut line 29.5 h (23.0 h without aasist) |

All four files are byte copies of the Drive files hashed by notebook 08 section 16 after a Drive
flush and remount (not reformatted); Donia's downloads matched those hashes (`certutil`, 29 Nov).

## Inputs (all equal to committed evidence or session A)

| Input | SHA-256 | Source |
|---|---|---|
| F2 manifest | `badfe948…706f8` | `data/manifests/for2sec_frozen_manifest.csv` |
| F3 profile config / fingerprint | `7bd35bfd…c8630` / `5b4f5849…d68f2` | `configs/preprocessing.yaml`, Stage 6 evidence |
| v2 config / augmentation config | `5c946f15…aa75` / `8501b1dd…8dcd2` | `configs/` at `d5ffe18` |
| raw train cache | `026a917d…a75e8` | `docs/audit_evidence/v2b3_raw_train_cache/` |
| Stage 8 train log-Mel (clean-train stats) / val-A | `37b8915f…ddda8` / `4502eea2…62c81` | `docs/audit_evidence/stage8_cnn/` |
| selection set S | `7aaa69f9…c092e` | `docs/audit_evidence/trackV_v1c_build/` (Entry 215) |
| training resource cache | `becc0060…393c8` | `docs/audit_evidence/trackV_v1c_build/` (Entry 215) |

## What stays on Drive (not in Git, AGENTS.md rule 7)

`MyDrive/voice-spoofing-detection/checkpoints/v2_search/model-v2/runs/<candidate>_seed<k>/`: each
run's `checkpoint/` (`checkpoint.json` + `weights.safetensors`, D59 (7)), whose combined hash is
`checkpoint_sha256` in `run_report.json`. Notebook 10 reads the bundle-seed checkpoint, notebook 09
the three seeds, and the F5 build the bundle seed, each verified against this report.

## How it was checked

- [verified] Rehearsal before the search: all five checks (Entry 240).
- [verified] AASIST faithfulness re-run independently by Iheb at `d5ffe18` before aasist started: 14 passed, max |port − reference| = 0.000e+00 (#129).
- [verified] Notebook 08 section 16: `run_report.json` records `code_commit` = `d5ffe18`,
  `selection_set_sha256` = `7aaa69f9…` and `raw_train_cache_npz_sha256` = `026a917d…`; every report
  re-hashed after a Drive flush and remount.
- [verified] Review: Iheb (reviewer of #186, which he merged) re-hashed the committed files against section 16's printout; the
  winner and bundle seed agree between `run_report.json` and `selection_report.json` (the rule
  `v2_risk_run.bundle_checkpoint` applies).
- Cut line decided on timing before any result (Execution Plan v3.0 §7, `docs/v2_training.md` "Cut line"): aasist kept (rehearsal, 29.5 h ≤ 95 h).

## Next

Notebook 10 (risk-v2) at the merge commit of this PR, then notebook 09 (v2 Stage 11), then F5.
