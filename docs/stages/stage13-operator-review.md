# Stage 13 operator review checklist

**Owner:** Khalil Dridi. **Reviewers:** Khalil, Donia, Iheb and Malak. **Status:** draft for review.

This checklist is the companion to the [Stage 13 brief](stage13-external-run.md) and
[configuration template](../../configs/external_run.yaml). The team reviews the exact invocation
and configuration before the one-time run under [D35](../decisions/0007-stage13-reporting-and-access.md)
and [D48](../decisions/0012-model-v2-track-and-joint-external-run.md).

## 1. Prepare the review copy

Work from the repository root on the clean commit selected for review. Save the filled configuration
outside the checkout and calculate the SHA-256 of its exact bytes. Use absolute paths for mounted Drive
or staged artifact inputs. Resolve the tracked records and manifest relative to the reviewed checkout.

| Config field or invocation input | Value to check |
| --- | --- |
| `schema_version`, `dataset`, `manifest_path`, `manifest_sha256` | Retain the tracked template values and verify the metadata manifest digest. |
| `bundle_dir`, `baseline_dir`, `f4_record` | Verified F4 bundle and frozen baseline copies. Use the tracked F4 record and the identities in the [F4 evidence note](../audit_evidence/stage12_bundle/README.md). |
| `v2_bundle_dir`, `f5_record` | Verified F5 bundle copy, architecture `crnn`, and the tracked [F5 record](../audit_evidence/v2_bundle/f5_record.json). |
| `registry_dir` | `/content/drive/MyDrive/voice-spoofing-detection-stage13/registry/`. |
| `output_dir` | Agree an unused run directory under `/content/drive/MyDrive/voice-spoofing-detection-stage13/output/`. |
| `audio_root` (invocation argument) | Reviewed extracted root that contains the manifest-relative paths. Confirm it using permitted metadata checks. |
| `d58_rehearsal_report`, `d58_rehearsal_report_sha256` | Fill with the passing report from step 2 and its exact-byte digest. |
| `run_id` (invocation argument) | Record one ID of 32 lowercase hexadecimal characters for this invocation. The claim remains keyed by the dataset. |

Check that both approved Drive directories resolve under folder ID `17BxyuWYp2DUTnHbyUEUuyDA0Gv8HJuJD`.
Compare the folder names, IDs, permissions and probe evidence against the
[approved target audit](../audit_evidence/stage13_drive_target/README.md). Before the claim, check
the registry for an existing dataset claim and verify the selected output destination is unused and
its parent is writable. The runner creates the claim atomically. If a claim already exists, preserve
it and stop for team review. Keep the durable target in place through registry preservation.

## 2. Recheck D58 on the actual run session

Use the official Colab T4 image `2026.10`, Python `3.13.16` and Torch `2.11.0+cu130`, with
CPU scoring. Use the [Stage 11 validation-only rehearsal](../stage11_run.md#rehearsal-rehearse-the-d46-dry-run)
and its [input instructions](../stage11_run.md#inputs). Its `rehearse` mode uses FoR val-A and val-B and
the approved CPU MFCC reference for those two splits. Use the pinned Stage 11 artifacts, two val-A
cache builds and Stage 10 validation scores described there. The numerical comparisons and baseline
prediction agreement in the generated report must pass. Preserve the original report and its
SHA-256, and fill in both D58 fields in the reviewed config. If the session is replaced or its
environment changes, repeat this validation-only rehearsal in the actual session before claiming.

## 3. Run the preflight and save the output for review

From the root of the clean checkout, run this with the values planned for the actual run:

```bash
python -m src.evaluation.external_run preflight \
  --config "$RUN_CONFIG" \
  --expect-config-sha256 "$RUN_CONFIG_SHA256" \
  --expect-commit "$REVIEWED_SHA" \
  --audio-root "$EXTRACTED_AUDIO_ROOT" \
  --run-id "$RUN_ID"
```

Set the values from the review copy: the absolute config and extracted root paths, the SHA-256 of
the config bytes, the full checkout SHA and the proposed run ID. Use the config whose D58 fields
refer to the passing report produced in this session. Preserve the printed JSON with the review
record. It identifies the checked commit and config, frozen artifacts, D58 report and resolved
run paths. Preflight checks manifest-listed source files using path metadata. It leaves the registry
and output directory untouched and does not run inference. Reviewers still confirm the Drive folder
IDs and probe evidence, the actual session D58 evidence and the exact official invocation.

## 4. Record approval for the exact invocation

| Record | To fill before the claim |
| --- | --- |
| Reviewed source | Full Git SHA and clean status. |
| Reviewed configuration | Exact config path and SHA-256 after the D58 values are filled in. |
| Reviewed invocation | Exact code/arguments, run ID and resolved audio, registry and output paths. |
| D58 and preflight evidence | Report location, SHA-256, actual T4 runtime details and printed preflight JSON. |
| Team review | Explicit approval reference for each of Khalil, Donia, Iheb and Malak. |

### 4.1 Session rule — procedure approvals recorded; revision check open

This section records the procedure approved in PR #233. **It approves neither a
session nor a run.** The approval records cover all four reviewers and the §4.1–4.2
file content is identical at the recorded approval commits (Git blob
`9f7a7aca8bcd8cc213a509e1de8bbd024ddee155`). Donia and Malak's GitHub review records
name commit `dd2bbbb14bfd65d38466960fb74a1384abede7cb`; Iheb and Khalil explicitly
name PR head `7a16db53af4462a2109aab247443731747b3d5d6`. Because the full commit IDs
differ, the team must confirm whether the identical checklist blob satisfies the
original same-PR-revision condition. Until that is confirmed, retain the existing
exact-session approval gate above and do not rely on this procedure for a run.
Decision numbering (including the proposed name D73) remains unresolved; this section
assigns no decision number.

The team may pre-approve the following fixed parts of one review packet:

| Fixed part | Evidence reviewers retain |
| --- | --- |
| Source | Full clean-checkout Git SHA; do not substitute a newer main commit. |
| Frozen inputs | Metadata manifest and exact-byte digest; the frozen model set; F4/F5 bundle manifest identities, baseline identity and their verification records. |
| Scoring procedure | Exact runner entry points, preprocessing/decision/reporting rules and scoring settings, including the reviewed bootstrap settings. |
| Single-run guard | Dataset-wide durable claim rule and the approved registry directory; no alternate registry or model-set key. |
| Durable destination | Approved Drive folder ID, directory names/paths and visibility/persistence evidence from the approved target audit. |

Only these session-dependent fields may differ, and every difference must be listed
explicitly in the new session packet before the claim:

- runtime boot ID;
- passing **same-session** D58 report path and exact-byte SHA-256;
- config and invocation hashes, recomputed from their full exact contents after the
  allowed fields are filled; a new hash does not excuse an unlisted content change;
- extracted audio root, checked with the permitted metadata-only operations;
- unused run ID and unused output path under the approved durable output directory.

Any other change, including the source, frozen inputs, scoring settings, approved
target or registry rule, means **stop and re-review**. A passing D58/preflight does
not itself approve a change outside that list. Retain the approved D58 runtime
requirements; an environment change still needs the recheck and review in section 2.
Hash the newly produced report: identical bytes across sessions are possible, not assumed.

In an agreed synchronous window, Khalil runs D58 and the read-only preflight in the
actual run session, then posts the boot ID, report path/hash, complete preflight JSON
and the freshly hashed exact config/invocation packet with its allowed-field diff.
Each of the four confirms that exact packet before `prepare_guarded_run` creates
the claim. The proposed roughly 15-minute confirmation window is a scheduling aim,
not a substitute for any missing approval. Keep the tab attended and in the foreground
through claim and scoring. No scoring duration is established by the D58 rehearsal.

**Before-claim boundary:** verify the durable registry first. An unused run ID or output
path is not evidence that the dataset is unused. An existing claim, failed claim or
interrupted claimed run requires a separate team decision; preserve all evidence and
do not delete, replace, resume or bypass the claim under this procedure. A lost unclaimed
session also stops the attempt: review the interruption first, then obtain fresh D58,
preflight and all-four session confirmation. Earlier session approvals do not carry over.

### 4.2 Keep procedure and session approvals separate

Use explicit comment/review permalinks rather than silence, a CI result or a generic
"approved" that does not identify its scope. Fill these records only with actual evidence.

| Reviewer | Procedure approval: PR revision + permalink | Actual-session confirmation: packet + permalink |
| --- | --- | --- |
| Khalil | PR #233 head `7a16db53af4462a2109aab247443731747b3d5d6`, explicitly approves procedure only ([comment](https://github.com/kahlanzzi/voice-spoofing-detection/pull/233#issuecomment-7522828578)) | Not recorded here |
| Donia | PR #233 review approved at `dd2bbbb14bfd65d38466960fb74a1384abede7cb` ([review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/233#pullrequestreview-6211598211)); review body is empty | Not recorded here |
| Iheb | PR #233 head `7a16db53af4462a2109aab247443731747b3d5d6`, explicitly approves procedure only ([comment](https://github.com/kahlanzzi/voice-spoofing-detection/pull/233#issuecomment-7461515847)) | Not recorded here |
| Malak | PR #233 review approved at `dd2bbbb14bfd65d38466960fb74a1384abede7cb` ([review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/233#pullrequestreview-6211631034)); review body is empty | Not recorded here |

The actual-session packet retains the source SHA, fixed-input identities and registry/Drive
target, session start observation and boot ID, report path/hash and runtime lines, complete
config/invocation contents and hashes, run ID, resolved audio/output paths, allowed-field diff
and full read-only preflight output. Record the registry inspection and its time. Verify the
same session is still present immediately before claiming; if it changed, stop.

The decision-number question raised for the Monday sync remains unresolved. Record the team's
answer as either a register entry or a documented clarification under existing decisions.
Do not infer a new approved D-ID from this checklist or change frozen artifacts.

The reviewed invocation should map to the existing runner in this order:

1. From `src.evaluation.external_run`, call `load_external_config(config_path)` and confirm the
   resolved values against the review record.
2. After the gates above are confirmed by all four teammates, call `prepare_guarded_run(config, run_id=run_id,
   f5_verifier=load_bundle, f5_loader=load_bundle_model)`. The verifier is
   `src.bundle.bundle.load_bundle`, and the loader is `src.bundle.model_loader.load_bundle_model`.
   F4 and baseline use the runner's default loaders. This call creates and reads back the durable
   claim. Preserve the returned `PreparedRun`.
3. In that same session call `score_guarded_dataset(prepared, audio_root, output_dir=config["output_dir"])`
   with the reviewed inputs and the runner's default bootstrap settings. On a failure or disconnect,
   preserve the error, registry and any written output for team review. A different run ID or directory
   does not give permission to restart.

## 5. Preserve the run and report results

Record the finalized claim path, SHA-256 and line count immediately. Preserve the three score CSVs
and their integrity sidecars, the runner report and report digest in the approved output location.
Submit the small evidence and results through the reviewed closeout PR. Complete the pooled D4
window results and H2 comparison against the Stage 11 FoR reference using saved scores, then record
the team's review and D32 teach-back in the brief.
