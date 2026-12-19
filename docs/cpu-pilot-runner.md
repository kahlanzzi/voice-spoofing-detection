# D76 local comparison tools

The approved protocol is [the CPU pilot proposal](cpu-detector-proposal.md). This document describes `python -m tools.cpu_pilot`. Production stays on v0.3.1.

The current [metadata preflight](audit_evidence/cpu_pilot/README.md) did **not** establish an eligible evaluation set. No real model has been smoke-tested and no detection result is available. The runner is preliminary and needs teammate review. Tests use invented metadata and generated arrays with a fake inference session.

## Prerequisites

- One local CPU machine, the repository's Python environment, the [CPU add-ons](../requirements-cpu-pilot.txt), and free space for assets and logs.
- Approved D76 and the [four approval links](audit_evidence/cpu_pilot/approval_record.json).
- A manifest satisfying the exclusions and split rules, plus Malak's provenance review of that exact manifest. The review record needs its URL, manifest SHA-256, and per-source rights and separation evidence. These fields record a human review. The tool cannot certify that the evidence is true.
- A separate asset directory outside Git. The runner has no download command or cloud inference path.

Before downloading any clips, freeze the metadata manifest and verify its provenance. Then obtain only those permitted files and check their hashes. Obtain the pinned candidate ONNX file and verified F5 bundle through the approved sources. No training or fitted changes to F5 are involved.

## Manifest schema

The manifest is JSON with `schema: 1`, `protocol_commit: bef384383441172084456c2201fd6e7081925c73` and `clips`. Each row has

- `id`, `path` relative to the dedicated audio root, `sha256`, `split` (`development` or `heldout`) and `label` (integer 0 genuine, 1 synthetic)
- `speaker`, `source`, `voice`, `generator`, `corpus`, `license`, `rights_url`, `provenance_key`

Each split holds 100 genuine and 100 synthetic clips. Speakers, original source recordings, voice identities and generation systems must be separate across the splits. Files with uncertain identities are ineligible. Keep related derivatives with their original source.

Rows may contain `variants` entries for `matched_codec` and `physical_replay`. Each records its relative `path`, `sha256`, original `source_sha256` and `acquisition_evidence`. Codec entries also record the exact `transformation_command`. These values must be reviewed and frozen with the manifest. The scoring tool executes no transformation command. The codec condition must cover all direct clips. Physical replay may use the documented smaller paired subset, including both classes.

The separate provenance JSON has `reviewer: malakbensalemm`, `review_url`, `reviewed_manifest_sha256` and a `sources` mapping keyed by `provenance_key`. Each source has `status: eligible`, the matching `corpus` and `speaker`, and `speaker_separation_evidence`, `source_separation_evidence`, `rights_evidence`. This records actual reviewed evidence. Do not populate it from assumptions.

The [empty manifest](../configs/cpu_pilot_manifest.template.json) and [provenance record](../configs/cpu_pilot_provenance.template.json) provide the top-level format. They deliberately fail validation. No input has been approved through these templates.

## Commands

Run from the repository root. The paths below are placeholders for the approved local files. A command is an instruction to the operator only after its prerequisites pass.

```text
python -m tools.cpu_pilot freeze --manifest MANIFEST.json --provenance REVIEW.json --approvals docs/audit_evidence/cpu_pilot/approval_record.json --output EXTERNAL/plan.json
python -m tools.cpu_pilot score --phase development --plan EXTERNAL/plan.json --manifest MANIFEST.json --provenance REVIEW.json --model EXTERNAL/model_quantized.onnx --bundle EXTERNAL/bundle-v2 --audio-root EXTERNAL/audio --output EXTERNAL/dev-run
python -m tools.cpu_pilot fit --plan EXTERNAL/plan.json --development EXTERNAL/dev-run --output EXTERNAL/cutoffs.json
python -m tools.cpu_pilot score --phase heldout --plan EXTERNAL/plan.json --manifest MANIFEST.json --provenance REVIEW.json --model EXTERNAL/model_quantized.onnx --bundle EXTERNAL/bundle-v2 --audio-root EXTERNAL/audio --policy EXTERNAL/cutoffs.json --output EXTERNAL/heldout-run
python -m tools.cpu_pilot report --heldout EXTERNAL/heldout-run --policy EXTERNAL/cutoffs.json --output EXTERNAL/report.json
```

Run the held-out command with `--condition matched_codec` and `--condition physical_replay` in separate new output directories after the same development cutoffs are frozen. Supply all three held-out directories to the final report, using `--heldout EXTERNAL/heldout-run EXTERNAL/codec-run EXTERNAL/replay-run`. The report keeps each condition separate. Missing conditions leave the overall pilot marked not completed.

The runner refuses changed manifests, model hashes or policy associations. Commit a clean runner before scoring. It writes the original process argument vector, Python executable, working directory, commit, plan hash, policy hash and UTC start time before model construction. It preserves per-window logits, scores, retention decisions and timing as they are produced. Run directories and frozen files cannot be overwritten. Failures leave a receipt with the clip and window involved. The deadline is enforced before each clip and window and before saving successful completion.

The candidate uses two-second mono 16 kHz windows, the publisher's per-window normalization with epsilon 1e-7, raw softmax with fake class 0, and the mean of the retained scores. F5 uses its existing preprocessing, speech filter, calibration and policy. Candidate scores are not presented as calibrated probabilities.

Development cutoffs minimise AI-to-authentic misses within F5's false-alarm and deferral counts, then maximise correct synthetic detections. Further ties use fewer false alarms, fewer deferrals, then increasing lower and upper cutoffs. The zero-to-one probability bounds and the next float above 1 cover all finite development operating points. Held-out results cannot fit cutoffs.

The report counts all clips in recall and deferral, gives answered accuracy separately, and computes EER/AUC on common scored clips only. The descriptive paired bootstrap merges source-sharing speakers into components and reports the number of skipped one-class draws. It tests no hypothesis.

Window latency charges the measured common F5 preprocessing/speech-filter cost to both detectors. A dropped window costs that common gate only. A retained window adds the corresponding model's own processing, including candidate resampling and normalization or F5 calibration. Model load time and F5's built-in warm-up are recorded separately. This definition preserves the same retention rule for the comparison; it does not predict the performance of a different future serving pipeline.

## Remaining work before the pilot can run

All three scoring conditions require verified inputs and recorded acquisition conditions. A direct-only report leaves the overall pilot **not completed**. Physical replay needs a documented local device setup and consent conditions appropriate to the licensed source. The preparation tools do not supply or certify that physical evidence.

Memory is the sampled RSS of the process holding both models; it can miss brief peaks and does not compare each model's isolated maximum. Real model compatibility, numerical parity of the quantized artifact, cold-start timing and host resource use remain unmeasured. Successful synthetic tests do not establish any of them.

If permitted input data cannot be established by the deadline, preserve the preparation record and report **not completed**. No integration, release or deployment before submission.
