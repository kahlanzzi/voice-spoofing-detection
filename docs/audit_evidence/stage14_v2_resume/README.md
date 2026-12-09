# Stage 14 v2: scoring the existing claim (D73, proposed)

The evidence and the exact notebook cells for one scoring session of the Stage 14 v2 claim made on
Tue 8 Dec 2026. The decision is the D73 row in [`docs/decisions/README.md`](../../decisions/README.md); this file
holds what that row approves. Nothing here authorizes a session until D73 is approved by all four and its
approval commit is on `main`.

## 1. What happened [stated by Malak, 9 Dec]

- Malak ran notebook 12 in official mode at the approved commit `56e041e021dc894ae6647b7b335e852ad8de837f`
  on Tue 8 Dec 2026, around 23:49 Tunis. The clone cell printed "Exact clean commit" for that SHA.
- She ran section 6 more than once in that session. An earlier attempt showed an error whose traceback was
  not kept; she cannot say where it stopped. The later attempt stopped at
  `assert not STAGE14_V2.exists()` with
  `AssertionError: /content/drive/MyDrive/voice-spoofing-detection/processed/metadata/stage14/v2/run/bundle-v2`.
  Section 1 had passed its own official-mode check of the same folder, so the folder did not exist when the
  session started: the claim came from that session's first run of section 6 [inference, consistent with
  the timestamps below].
- She saw no other session or notebook writing to the registry; she cannot verify that independently.
- She stopped there: no deletion, no bypass, sections 7 and 8 not run.

## 2. What the files show [verified from Malak's read-only cell output, 9 Dec; hashes by the cell]

| Item | Value |
|---|---|
| Claim folder | `processed/metadata/stage14/v2/run/bundle-v2` holds exactly `claim.json`, `environment.json`, `pip_freeze.txt` |
| `claim.json` | 5,171 B, SHA-256 `ceb8d34c0030ac10bd7a6ab120ad55a47ae2c9dcbecfbcdc32a7fd4c246c5b4c` |
| `environment.json` | 1,214 B, SHA-256 `54d2a6dbd0d0650c89e9bc1fed3e2e4c4402f4f5203ae0be4c4ffadc4e6c2b29`; Python 3.13.16, Tesla T4 (driver 580.82.07) |
| `pip_freeze.txt` | 14,161 B, SHA-256 `166ce380415dfc5fbb2fead8d156a74b12bf5330a8dd021cdc7378bf4726cf95` |
| Claim fields | `run_id` `ddd491a56944400e9f102ba029dd8a35`; `code_commit` `56e041e021dc894ae6647b7b335e852ad8de837f`; `dataset` `for`; `split` `test`; `evaluation_purpose` `stage14_robustness`; `model_id` `crnn-v2-seed1`; `results_ref` `docs/results/stage14_v2.md` |
| Approval bound by the claim | `official_approval_sha256` `c790603680fac2d4018869510f2a01b0b1db11e280d363c15f61f80f5b768e6c` = `docs/audit_evidence/stage14_v2_approval.json` as merged in #240 (`dfb0192`), the only version on `main` [verified, Donia's review, 9 Dec] |
| Registry | `processed/metadata/stage11/run_registry.jsonl`, 9 lines, SHA-256 `1e1492bbab835becd28521551f7204c2f44236e55a2f30908aa864575ef2ee02` = the claim's `registry_sha256`: nothing was written after the claim |
| Stage 14 records | lines 5–8: the v1 claims (`baseline-v1`, `cnn-v1-seed0`, both `completed` at `579a79e`); line 9: `ddd491a56944400e9f102ba029dd8a35`, `started`, `['crnn-v2-seed1']`, `56e041e…`, `2026-12-08T22:49:23+00:00`. No other Stage 14 v2 record |
| Scoring | no `scoring_started.json`, no `conditions/`: `score` never started, so no test clip was scored |

Notebook 12 in official mode also unpacks the FoR test clips into the session's temporary Colab storage
(section 4). Unpacking is not scoring; that storage ended with the runtime.

## 3. Why the claim can be scored in a second session [verified from the code at `56e041e`]

`src/evaluation/stage14_v2_run.py` `score()` consumes a durable claim and re-checks it before anything is
written: the claim's `run_id` and `code_commit` equal this session's; the approval file is byte-identical to
the one the claim bound; `check(..., expected_started_run_id=run_id)` requires the registry to hold exactly
this one `started` Stage 14 v2 claim at this commit; the inputs (model, artifact hash, conditions, clean
scores, counts) equal the claim's; and `_read_claim` (`stage14_run.py`) requires the registry bytes and both
environment files to be unchanged since the claim. The scoring marker is created exclusively, so a second
`score` refuses. It records whether the scoring environment equals the claim's
(`environment_same_as_claim`).

So the registry must not change before scoring: **any write to `run_registry.jsonl` (any Stage 11 or 14
claim) before this session makes the claim unscorable.**

## 4. The session

Notebook `notebooks/12_stage14_v2_for_test.ipynb` at `56e041e`, cell 1 with
`COMMIT = '56e041e021dc894ae6647b7b335e852ad8de837f'` and `MODE = 'official'`. Run, in order:

| Notebook section | Cell | In this session |
|---|---|---|
| 1. Mount Drive and locate the frozen inputs | 3 | **replaced by R1** |
| 2. Check out the exact reviewed commit | 5 | unchanged |
| 3. Assert the reviewed T4 runtime | 7 | unchanged |
| 4. Extract only val-A in check mode (official: val-A and test) | 9 | unchanged |
| 5. Read-only identity check and val-A T4 timing | 11 | **replaced by R5** |
| 6. Official claim and durable remount | 13 | **replaced by R6** |
| 7. Score the nine test conditions once | 15 | unchanged |
| 8. H9 from stored scores | 17 | unchanged |

Paste each replacement into its cell instead of the original. Change nothing else.

### R1 (section 1): the claim folder must exist and hold only the claim's three files

```python
from pathlib import Path, PurePosixPath
import csv, hashlib, json, os, shutil, subprocess, sys, tarfile
from google.colab import drive
drive.mount('/content/drive')
DRIVE = Path(DRIVE_ROOT)
STAGE11 = DRIVE / 'processed/metadata/stage11'
STAGE11_V2 = DRIVE / 'processed/metadata/stage11_v2'
STAGE14_V1 = DRIVE / 'processed/metadata/stage14/v1/run/bundle-v1'
STAGE14_V2 = DRIVE / 'processed/metadata/stage14/v2/run/bundle-v2'
REGISTRY = STAGE11 / 'run_registry.jsonl'
CLEAN_SCORES = STAGE11_V2 / 'run/runner/clip_scores'
STAGE11_RUN_REPORT = STAGE11_V2 / 'run/runner/run_report.json'
for path in (DRIVE, REGISTRY, CLEAN_SCORES, STAGE11_RUN_REPORT, DRIVE / 'checkpoints/bundle/bundle-v2'):
    assert path.exists(), path
assert MODE == 'official', MODE
# D73: score the 8 Dec claim; never create one. The folder holds exactly the claim's three files.
assert STAGE14_V2.is_dir(), STAGE14_V2
assert sorted(p.name for p in STAGE14_V2.iterdir()) == ['claim.json', 'environment.json', 'pip_freeze.txt'], \
    sorted(p.name for p in STAGE14_V2.iterdir())
assert not (STAGE14_V2.parent.parent / 'h9_report.json').exists()
print('Mode:', MODE, '(D73: existing claim)')
```

### R5 (section 5): the scoring inputs, without `check` and without the timing

`check` without a run ID refuses a registry that already holds a Stage 14 v2 claim; `score` runs the same
check with this claim's run ID (section 3 above). The timing was measured in check mode (Entry 299).

```python
F5_BUNDLE = Path('/content/stage14_v2_artifacts/bundle-v2')
if F5_BUNDLE.exists(): shutil.rmtree(F5_BUNDLE)
shutil.copytree(DRIVE / 'checkpoints/bundle/bundle-v2', F5_BUNDLE)
F5_RECORD = REPO / 'docs/audit_evidence/v2_bundle/f5_record.json'
COMMON = ['--registry', str(REGISTRY), '--clean-scores', str(CLEAN_SCORES), '--stage11-run-report', str(STAGE11_RUN_REPORT), '--profile', str(REPO / 'configs/preprocessing.yaml'), '--manifest', str(MANIFEST), '--robustness-config', str(REPO / 'configs/robustness.yaml'), '--augmentation-config', str(REPO / 'configs/augmentation.yaml'), '--colab-runtime-version', COLAB_RUNTIME_VERSION, '--f5-bundle', str(F5_BUNDLE), '--f5-record', str(F5_RECORD)]
print('Scoring inputs set; no check here (score checks with the claim run ID).')
```

### R6 (section 6): verify the existing claim against this file; create nothing

```python
assert MODE == 'official'
from src.evaluation.stage14_v2_run import validate_official_approval
validate_official_approval(APPROVAL_RECORD, COMMIT)
RUN_ID = 'ddd491a56944400e9f102ba029dd8a35'
EXPECTED = {  # docs/audit_evidence/stage14_v2_resume/README.md section 2
    'claim.json': 'ceb8d34c0030ac10bd7a6ab120ad55a47ae2c9dcbecfbcdc32a7fd4c246c5b4c',
    'environment.json': '54d2a6dbd0d0650c89e9bc1fed3e2e4c4402f4f5203ae0be4c4ffadc4e6c2b29',
    'pip_freeze.txt': '166ce380415dfc5fbb2fead8d156a74b12bf5330a8dd021cdc7378bf4726cf95',
}
for name, sha in EXPECTED.items():
    assert hashlib.sha256((STAGE14_V2 / name).read_bytes()).hexdigest() == sha, name
assert not (STAGE14_V2 / 'scoring_started.json').exists() and not (STAGE14_V2 / 'conditions').exists()
CLAIM_BYTES = (STAGE14_V2 / 'claim.json').read_bytes()
CLAIM = json.loads(CLAIM_BYTES)
assert (CLAIM['run_id'], CLAIM['code_commit']) == (RUN_ID, COMMIT), (CLAIM['run_id'], CLAIM['code_commit'])
REGISTRY_BYTES = REGISTRY.read_bytes()
assert hashlib.sha256(REGISTRY_BYTES).hexdigest() == CLAIM['registry_sha256'] \
    == '1e1492bbab835becd28521551f7204c2f44236e55a2f30908aa864575ef2ee02', 'registry changed since the claim: stop'
assert hashlib.sha256(APPROVAL_RECORD.read_bytes()).hexdigest() == CLAIM['official_approval_sha256'] \
    == 'c790603680fac2d4018869510f2a01b0b1db11e280d363c15f61f80f5b768e6c', 'approval record differs: stop'
records = [json.loads(line) for line in REGISTRY_BYTES.decode('utf-8').splitlines()]
v2 = [r for r in records if r.get('evaluation_purpose') == 'stage14_robustness' and r.get('model_set') == ['crnn-v2-seed1']]
assert [(r['run_id'], r['status'], r['code_commit']) for r in v2] == [(RUN_ID, 'started', COMMIT)], v2
print('Existing claim verified:', CLAIM['run_id'], 'registry lines:', len(records))
```

If any assertion in R1, sections 2–4, R5 or R6 fails: stop, keep everything, post the full output. No
retry without a new decision (D73 (4)).

## 5. Expected output of R6

`Existing claim verified: ddd491a56944400e9f102ba029dd8a35 registry lines: 9`
