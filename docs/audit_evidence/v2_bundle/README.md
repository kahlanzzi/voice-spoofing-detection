# Track V V5 F5 evidence (`bundle-v2`, ModelBundle v2)

**Freeze record, not a result.** F5 is the frozen v2 ModelBundle (Protocol v1.0 §12; D48 (4), (7);
D59 layout; D66 freeze, approved in PR #195). No dataset, cache or audio was read to build it, and nothing was
scored.

The F5 build: `python -m src.bundle.f5 build` (V5b tool, PR #144), locally on Windows 11 (Python
3.14.7, torch 2.11.0+cpu, numpy 2.5.3, safetensors 0.8.0), from the clean merge commit
`c022bc8377b429245226b179c0ec420184b71da8` (merge of #194, which holds the v2 Stage 11 evidence),
2026-12-01T17:46:39Z. Method: [model_bundle.md](../../model_bundle.md#f5-modelbundle-v2). Log: Entry 249.

## What is here

| File | Bytes | SHA-256 | Content |
|---|---|---|---|
| `bundle_manifest.json` | 1,029 | `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484` | the manifest inside the bundle, byte for byte: **this hash is F5's identity** (`manifest_sha256`, D66) |
| `f5_record.json` | 20,045 | `3828467b19057a9d207534157ea9802bd5f3b8ff0c85b84a0898a8b2aa47088f` | the F5 record written by the build: every component hash and version, environment, 54 checks with their sources (all `ok`), selection, provenance, the v2 Stage 11 run, SHA-256 of each evidence file read |
| `.gitattributes` | 8 | — | `* -text`: both JSON files are byte copies; Git never converts their line endings |

## What stays on Drive (not in Git, AGENTS.md rule 7)

`MyDrive/voice-spoofing-detection/checkpoints/bundle/bundle-v2/`:

| Path in the bundle | SHA-256 | Source |
|---|---|---|
| `bundle_manifest.json` | `64d7464e…8ba484` | written by the build |
| `checkpoint/checkpoint.json` | `b5cbc52156c2df2e814b792e2c715c48eb50fc0fb130624f988e14ac68a9480e` (1,458 B) | Drive `checkpoints/v2_search/model-v2/runs/crnn_seed1/checkpoint/` (V3 search, bundle seed 1) |
| `checkpoint/weights.safetensors` | `1d0462b824369156c7ea8db183a1081e2829335584cab3dc6e5de94acaa40438` (1,282,412 B) | same |
| `preprocessing.yaml` | `7bd35bfdcb9270dd55ea9e73449c7bf6c6a359a80335b2551c0c89dde77c8630` | `configs/preprocessing.yaml` (F3) |
| `policy.json` | `acd9ed07c870572586a594b059e9acd9d83e7059a446e6c44c43b7173a2cf908` | `docs/audit_evidence/v2_risk/risk_policy.json` (`risk-v2`) |

Combined checkpoint hash (D42 rule) `682c445a1d93e1c9933e91204e515e9b1be4fbdeabad6e1d95b2db5f55a075e2`
= `checkpoint_sha256['crnn_seed1']` in `v2_search/run_report.json`, the value risk-v2 was fitted on
(`v2_risk/run_report.json`) and the bundle seed's `artifact_sha256` in the v2 Stage 11 run
(`stage11_v2_run/run_report.json`, run `2f296c2913e547238046ab3b46482c93`).

## How it was checked

- [verified] Build: `F5 build OK`, `architecture: crnn (bundle seed 1)`; 54/54 checks in
  `f5_record.json` (search, risk-v2 and v2 Stage 11 evidence cross-checked; the registry records
  `started` then `completed` for the v2 run, D48 (7); the downloaded checkpoint folder by combined
  hash and `checkpoint.json` fields; every manifest value; `load_bundle_model` v2 dispatch, `crnn`,
  CPU, eval mode).
- [verified] Drive copy: uploaded to the path above, downloaded again as a zip and extracted;
  `python -m src.bundle.f5 verify --bundle <copy>\bundle-v2 --record f5_record.json` →
  `architecture: crnn`, `manifest_sha256: 64d7464e…8ba484`, `F5 verify OK`.
- [verified] Review (Claude, Linux, independent of the build, at `c022bc8`): the manifest is
  **reproduced byte for byte** from the committed evidence plus `code_commit`, `created_at` and the
  two per-file checkpoint hashes (whose combined hash equals the search's); the 8 `evidence_sha256`
  values equal the files at `c022bc8`; `f5.expected_from_evidence` on the repository gives the
  record's values (26 checks, all `ok`); no local path and no CRLF in either file; both are canonical
  JSON (sorted keys, 2-space indent, trailing newline).
- Pinned: `tests/bundle/test_f5_evidence.py` asserts the hashes and fields of the two committed files
  and the unchanged evidence inputs. The run registry is append-only: the test hashes its exact
  prefix through the completed v2 Stage 11 record against F5's frozen registry hash, while allowing
  later stage records to follow it. A change to that historical prefix still fails CI.

## How to use F5 (Iheb: API swap F4 → F5, D48 (5); Khalil: Stage 13)

1. Download `checkpoints/bundle/bundle-v2/` from Drive (outside the repository).
2. `python -m src.bundle.f5 verify --bundle <your copy>\bundle-v2 --record docs/audit_evidence/v2_bundle/f5_record.json`
   → must print `architecture: crnn`, `manifest_sha256: 64d7464e…8ba484` and `F5 verify OK`.
   Anything else: do not use it. Report the printed `manifest_sha256` in the hand-over log entry
   (D66 condition 4, as Entry 174 did for F4).
3. Load it only with `src.bundle.model_loader.load_bundle_model`, which dispatches on
   `architecture`: `crnn` takes the log-Mel input (D61 (6)); use `LoadedBundle.profile`, never
   re-load the profile from `profile_path` ([model_bundle.md](../../model_bundle.md), Limitations).
4. Stage 13: `external_run.verify_f5_artifacts(bundle_dir, f5_record, bundle_verifier=load_bundle,
   bundle_loader=load_bundle_model)` ([model_bundle.md](../../model_bundle.md#f5-modelbundle-v2),
   Hand-over).
