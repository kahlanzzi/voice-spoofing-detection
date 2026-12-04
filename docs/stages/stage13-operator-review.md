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
