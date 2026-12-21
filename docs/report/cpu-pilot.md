# Exploratory CPU detector pilot — preparation status

**Draft for review · Khalil · 19 December 2026 · D76**

The team approved an offline exploratory comparison of F5 and Tamarillo `voice-deepfake-guard-base` at revision `cb356ae5ecba92fda33dcc01f1d797230b26f24c`. The [four approval records](../audit_evidence/cpu_pilot/approval_record.json) and [protocol](../cpu-detector-proposal.md) fixed the exclusions and deadline. The study tested no hypothesis. F5 and accepted results remained unchanged. D74 continued to leave H2 and H8 unestablished.

The metadata audit covered all 64 English synthesis groups in the pinned MLAAD-tiny listing, 6,400 rows. Of these, 3,592 referred to source narrators with named LibriSpeech matches. Another 2,808 referred to unresolved aliases. None was established as eligible under D76's exclusions. These counts concerned the original source narrators; they did not identify every synthesized output voice ([full sweep](../audit_evidence/cpu_pilot/english_metadata_sweep.json), [preflight and limitations](../audit_evidence/cpu_pilot/README.md)).

The candidate file was downloaded after the approval record was committed. Its size of 355,476,066 bytes and SHA-256 matched the approved pin ([verification receipt](../audit_evidence/cpu_pilot/model_asset_verification.json)). ONNX Runtime 1.32.0 loaded it with CPUExecutionProvider on the local development PC. Loading took 0.875 seconds, and process RSS after loading was 438,214,656 bytes. This measured model loading only. No real detector inference was performed ([runtime receipt](../audit_evidence/cpu_pilot/runtime_load_check.json)).

The preparation tools recorded the manifest, code and policy hashes, original process invocation, UTC timestamps, per-window outputs and failures. Tests used invented metadata, generated arrays and fake model outputs. They did not measure detection performance ([check record](../audit_evidence/cpu_pilot/preparation_checks.json), [runner instructions](../cpu-pilot-runner.md)).

**The pilot was not completed at this preparation checkpoint.** No evaluation audio was obtained. No calibration or held-out result was available, and no improvement was established. A verified eligible dataset and the recorded acquisition conditions were still required before scoring. D76 required a stop with status “not completed” if held-out results were unavailable by Monday 21 December at 12:00 Tunis. The report merge deadline remained 18:00 that day. Integration, release and deployment before submission were excluded.

## Future work after the deadline

The original D76 pilot was not completed by its deadline. A [separate exploratory DFADD comparison](../audit_evidence/cpu_pilot/dfadd-followup.md) found more synthetic detections with Tamarillo at substantially higher CPU cost. It used one speaker per split, unresolved training overlap, a previously benchmarked dataset and a very small replay sample. It did not establish real-world superiority or justify deployment. H2 and H8 remained unestablished under D74.
