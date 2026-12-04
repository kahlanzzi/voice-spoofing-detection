# Stage 14 v1 official run evidence — 4 December 2026

**Owner:** Malak Ben Salem. **Acceptance:** pending independent team review.

These are byte-for-byte copies of the small records written to Drive by notebook 11's
official run at approved commit `579a79eb737021b1c89ca2c7156c541ecdb786ea`.
The two model sets were claimed and scored separately. The source locations are
`MyDrive/voice-spoofing-detection/processed/metadata/stage14/v1/run/baseline-v1/`,
`.../bundle-v1/`, and
`MyDrive/voice-spoofing-detection/processed/metadata/stage11/run_registry.jsonl`.

| Model set | Run ID | `metrics_report.json` SHA-256 |
|---|---|---|
| `baseline-v1` | `9a83250e224b498c9548a4e970e1457f` | `612c4bf393f5041447a5b5b3dd40acea44a4ff73da2bc9084768775d6ddac752` |
| `cnn-v1-seed0` (F4 bundle) | `ef6badc0b1434185bc459f3031383ef2` | `ef8688a5cec281fc247fd4ea4447b0ace69dcda7a6b622064d37e3eaf74564f4` |

The canonical copied registry at [`../run_registry.jsonl`](../run_registry.jsonl)
has **8 lines** and SHA-256
`e62dbaa3d70f5b0991e39c9cd89ff3541f628e5741750293aa889e6602679077`.
Its final four records are the started/completed pairs for these two Stage 14 runs.
The local file hashes are in `SHA256SUMS.txt`; the two metrics and registry hashes
match notebook section 9's final Drive read-back. The reports contain the per-condition
score-file hashes, but those score files remain on Drive.

The PR includes claims, environments, score environments, scoring-start markers,
metrics reports, run reports and the append-only registry update. It contains no per-clip scores,
audio, feature arrays, model files, caches, or secrets. See
[`docs/results/stage14_v1.md`](../../results/stage14_v1.md) for the observed H6
measure and review status. This evidence does not authorize a second run or change
the frozen threshold or policy.
