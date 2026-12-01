# Track V V4 risk-policy run evidence (`risk-v2`)

**Validation evidence (FoR val-B), not test results.** The policy of the v2 bundle seed (`crnn`,
seed 1) is fitted on val-B with the Protocol v1.0 §6 method, unchanged from `risk-v1` (D2, D9, D12;
D45 rule: bundle seed only). The FoR test split is evaluated once for v2 in the v2 Stage 11 run
(notebook 09, D48 (7)).

The risk-v2 run: notebook 10 (`notebooks/10_trackV_risk_v2.ipynb`) on Colab, T4 runtime 2026.10,
from commit `6b33f517a6c654b6d53a12f76b5033eacc9525f0` (merge of #187, a `main` commit holding
`docs/audit_evidence/v2_search/`), run by Khalil Dridi on his own free Colab account, Tue 1 Dec
2026; export manifest written 11:28:43 UTC. Method: [risk_run.md](../../risk_run.md),
[risk_policy.md](../../risk_policy.md); runner `src.tuning.v2_risk_run`. Log: Entry 245.

Environment (from the manifest): Python 3.13.16, torch 2.11.0+cu130, NumPy 2.5.3, Tesla T4;
`require_versions` numpy 2.5.3, scipy 1.18.1, soundfile 0.14.0 (D58 (1), D64). Full test suite in
section 7 on PostgreSQL 18.7 with the AASIST reference `a04c9863…`: 2,764 tests, 0 failures, 0
errors, 0 skips (D46 (2)). Scoring on CPU, batch size 256.

## What is here

Byte-identical copies of the files the notebook exported to Drive under
`MyDrive/voice-spoofing-detection/`:

| File | Drive path | Bytes | SHA-256 | Content |
|---|---|---|---|---|
| `risk_policy.json` | `checkpoints/risk/risk-v2/` | 360 | `acd9ed07c870572586a594b059e9acd9d83e7059a446e6c44c43b7173a2cf908` | the fitted policy (`RiskPolicy.to_json()`): Platt `a`, `b`, threshold, `half_width`, target and achieved deferral; the file F5 freezes into ModelBundle v2 |
| `run_report.json` | `processed/metadata/v2_risk/` | 2,426 | `92ed02254baa61d8e1d704480cd5e275d752c5fc79f6300ff09aba483869eb4c` | provenance: commit, environment, F2/F3 and S hashes with the three provenance checks, `checkpoint_sha256`, hashes of the two v2 search reports read, recomputed S EERs and M, val-B input, hashes of the policy and the val-B scores, headline |
| `diagnostics_report.json` | `processed/metadata/v2_risk/` | 1,564 | `e59aec82936e36f5fe890411a96469ebc3f214ed83eeadae56b4282dfaa19b15` | the pre-declared val-B diagnostics, descriptive only ([risk_run.md](../../risk_run.md) Why (e)) |
| `v2_risk_export_manifest.json` | `processed/metadata/v2_risk/` | 2,057 | `d9ad76d8b8001ea748ac6fc14e7f57264fb485d8e4c4478a3d0301898ea260d4` | SHA-256 and size of the 4 exported files, cache hashes of both val-B builds, F3, FoR revision and observed archive hash, pytest counts, environment |

The manifest cannot list its own hash. The notebook checked it after the Drive remount against the
text it had just written (section 13) but did not print the hash, so the manifest SHA-256 above is
**observed only**: computed on the download, not recorded by the run. Its bytes equal
`json.dumps(manifest, indent=2, sort_keys=True) + "\n"` of its own content, the form section 12
writes.

`.gitattributes` in this folder (`* -text`) stops Git from converting line endings, so the
committed bytes stay the exported bytes (LF endings, [risk_run.md](../../risk_run.md) Why (d2)).
The bytes matter downstream: `src/bundle/f5.py` checks the SHA-256 of `risk_policy.json` against
`run_report.json` `risk_policy_sha256`, and `src/evaluation/stage11_v2_report.py` records the
SHA-256 of `run_report.json`.

## What stayed on Drive (not in Git, AGENTS.md rule 7)

| Path | Bytes | SHA-256 |
|---|---|---|
| `checkpoints/risk/risk-v2/val_b_scores.npz` | 390,301 | `a0076c593d1647caf8c5f5e24f207df8a2312e4b776cade716483b32db2800f0` |

One line per val-B clip (1,329 rows); it is data, so it stays on Drive
([risk_run.md](../../risk_run.md) Why (g)). Notebook 09 copies it from Drive and its rehearsal
compares the bundle seed's val-B scores and `p` with it byte for byte. Its hash is from the manifest
and `run_report.json`; it was not downloaded for this commit.

## Binding

- `run_report.json` `risk_policy_sha256` = SHA-256 of `risk_policy.json` (`acd9ed07…cf908`).
- `run_report.json` `val_b_scores_sha256` = the manifest's hash of `val_b_scores.npz`
  (`a0076c59…800f0`).
- The manifest's hashes and sizes of `risk_policy.json`, `run_report.json` and
  `diagnostics_report.json` = the committed files.
- `run_report.json` `checkpoint_sha256` (`682c445a…75e2`) = `checkpoint_sha256.crnn_seed1` in
  [`v2_search/run_report.json`](../v2_search/run_report.json); `architecture` `crnn` and
  `bundle_seed` 1 = the two search reports (D49).
- `run_report.json` `v2_search_evidence` = SHA-256 of the committed
  [`v2_search/run_report.json`](../v2_search/run_report.json) (`36bbb0db…3ed5`) and
  [`v2_search/selection_report.json`](../v2_search/selection_report.json) (`129a23d2…c0766`).
- `run_report.json` `selection_m_recomputed` (0.019995477159656255) = `seeds.1.best_selection_m` in
  `v2_search/selection_report.json`, exactly (M reproduced on CPU).
- `val_b_input.npz_sha256` (`2cff949d…68d7`) = the Stage 10 val-B log-Mel cache
  ([`stage10_risk/run_report.json`](../stage10_risk/run_report.json)); both builds of section 8
  equal it (manifest `cache_a` = `cache_b`).
- `f2_manifest_sha256`, `profile_config_sha256`, `profile_fingerprint` and S
  (`selection_set_sha256`) = the values in `v2_search/README.md` "Inputs".

## Verification

1. **Run, section 13 (remount check).** After export, Drive was remounted and every file in the
   two export folders was hashed again against the manifest (the manifest against the text just
   written): `Drive verified after remount: 5 files match the manifest.`
2. **Download.** Donia downloaded the four files on 1 Dec and checked them with `certutil`: the
   three listed hashes equal the manifest.
3. **Independent re-hash.** Claude (claude.ai) re-hashed the four downloaded files (sizes, SHA-256,
   no CR bytes) and checked the manifest's canonical form and the "Binding" equalities above
   against the committed `v2_search/` and `stage10_risk/` evidence.
4. **Copy into the repo.** The four files were copied byte for byte from the download; size and
   SHA-256 of each copy equal the table above.
5. **After commit.** The SHA-256 of each stored blob (`git cat-file blob HEAD:<path>`, read as
   bytes) equals the table above.
6. **F5 evidence reader.** With these files committed, `src.bundle.f5.expected_from_evidence`
   passes every risk-v2 check and stops at the missing `stage11_v2_run/run_report.json` (on `main`
   before this PR it stopped at `v2_risk/run_report.json`).

## Next

Notebook 09 (v2 Stage 11: dry run, then once) at the merge commit of this PR, then F5 by Fri 4 Dec
23:59 Africa/Tunis (D48 (4)).
