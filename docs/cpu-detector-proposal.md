# VoiceCheck | A CPU-only test for missed AI voices

**Proposal for the team · 19 December 2026 · No experiment has run**

Can a pretrained detector catch more AI voices than F5 without flagging more human voices or sending more cases to manual review? Start with one local, offline comparison. Budget no GPU time. Keep the submission and production v0.3.1 unchanged.

## Decision requested

Khalil proposes a separate, local study after the feature freeze. The team can defer it until after submission, decline it, or agree on a written exception for an earlier pilot. The default is to finish the submission first. Merging this document records the proposal only. It grants no approval to run, change a decision, replace F5 or release software.

Khalil would prepare and run the comparison. Suggested reviewers are Donia for the protocol, Malak for data provenance and Iheb for CPU and memory limits. These assignments await confirmation. Record the scope, data licences, splits, budget and sign-off in a separate decision before obtaining inputs. The full study must fit around report review and rehearsals.

## Why this test

The [project report, E.6](https://github.com/kahlanzzi/voice-spoofing-detection/blob/bb5c93b3aa4d091e7ab67988bb6fc9f15d49cf93/docs/report/part-e.md#L425-L438) records synthetic speech from eSpeak NG and Claude receiving an authentic verdict. Those examples motivate the test. They cannot establish a detection rate. Keep them out of the scored comparison.

F5 averages calibrated scores from retained speech windows. Its approximate uncertainty range was 0.1403 to 0.9980. Moving the upper boundary alone would leave low-scoring misses unchanged. Check whether misses score low throughout or have a few strongly flagged windows hidden by the mean. Leave the [aggregation code](https://github.com/kahlanzzi/voice-spoofing-detection/blob/bb5c93b3aa4d091e7ab67988bb6fc9f15d49cf93/src/risk/aggregate.py#L61-L70) and [frozen policy](https://github.com/kahlanzzi/voice-spoofing-detection/blob/bb5c93b3aa4d091e7ab67988bb6fc9f15d49cf93/docs/report/track-v.md#L191-L205) unchanged.

## Candidate selection

| Candidate | Evidence and trade-off |
|---|---|
| [Tamarillo Voice Deepfake Guard Base v3](https://huggingface.co/Tamarillo/voice-deepfake-guard-base) | First choice for the CPU pilot. Published 2-second tests, multilingual training, codec exposure, Apache 2.0 and an INT8 ONNX export. The authors measured a 117.59 ms median for 2 seconds on a four-thread Xeon. Their accuracy tests used FP32. Both speed and detection on our machine need measurement. |
| [Pella v2](https://huggingface.co/Sadanie/pellav2-audio-deepfake-detector) | Strong alternative for clean English files in the [Podonos benchmark](https://www.podonos.com/blog/audio-deepfake-detection-benchmark). Uses a 4-second centre crop, private training data and a reported T4 GPU timing. Its authors warn about false alarms on heavily compressed audio. |
| [AASIST4](https://huggingface.co/lab260/AASIST4) | Promising for offline multilingual files. The 2.3 GB FP32 weights alone are a poor fit for the [3.8 GiB WSL host](https://github.com/kahlanzzi/voice-spoofing-detection/blob/bb5c93b3aa4d091e7ab67988bb6fc9f15d49cf93/docs/report/p4.md#L58-L62). Its authors exclude streaming and replay from scope. |

Tamarillo reports 21.2% synthetic recall with 0.4% false alarms on genuine speech on the commercial TTS benchmark at the default threshold. Its 71.8% recall figure allowed 5% false alarms. Neither figure predicts VoiceCheck performance. Do not copy either setting into the application.

## Before running

1. Record team agreement on a separate exploratory study. The [project scope](https://github.com/kahlanzzi/voice-spoofing-detection/blob/bb5c93b3aa4d091e7ab67988bb6fc9f15d49cf93/AGENTS.md#L47-L61) excludes this model from the frozen release. [D48, D66, D69, D74 and D75](https://github.com/kahlanzzi/voice-spoofing-detection/blob/bb5c93b3aa4d091e7ab67988bb6fc9f15d49cf93/docs/decisions/README.md#L55-L82) apply. No DEEP-VOICE access, saved-score analysis, FoR test reuse, deployment or combined model.
2. Select licensed human and synthetic clips in the intended language, with comparable duration, content and recording quality. Include the kind of generator that failed. For an English pilot, use the English portion of [MLAAD-tiny and M-AILABS](https://huggingface.co/datasets/mueller91/MLAAD-tiny/blob/main/README.md) after checking licences and overlap. Avoid comparing German fakes with English humans. An English pilot cannot establish Tunisian Arabic performance.
3. Suggested pilot size is 100 genuine and 100 synthetic clips for development, plus another 100 of each for the final check. Use distinct speakers, source recordings and synthesis systems across sets. Keep all derivatives of one source together. Document any overlap that cannot be ruled out. Freeze the manifest and comparison rules before scoring. Small counts give a screening result only.
4. Pin F5, the candidate, runtime versions, input hashes, CPU thread count and exact command. Save the run log locally. The [publisher file listing](https://huggingface.co/Tamarillo/voice-deepfake-guard-base/tree/cb356ae5ecba92fda33dcc01f1d797230b26f24c/onnx) reports the following metadata. Verify the file on download.

   - Revision `cb356ae5ecba92fda33dcc01f1d797230b26f24c`
   - File `onnx/model_quantized.onnx` · 355,476,066 bytes
   - SHA-256 `b516992c4d866942045d788c33455e2c3fa06bb2d3a5c5ffbf72905af0e45569`

## Run and decide

- Score the same files independently using each detector's own preprocessing. Start with direct files. For the candidate use CPU ONNX, mono 16 kHz, the published normalization and fake class 0. For a first comparison use the same complete 2-second speech intervals as F5 and average candidate fake scores per file. Record any rejected or no-speech file. Preserve the licensed source files under their applicable retention terms. Use an isolated local machine, no production uploads, no personal recordings and no cloud inference. Keep audio and weights out of Git.
- On development data alone, choose candidate cutoffs that minimize synthetic misses within F5's observed genuine false-alarm and overall deferral limits. Break ties by higher synthetic recall. If no setting is viable, stop. Lock the cutoffs before the held-out run. Do not reuse F5's thresholds or display candidate scores as calibrated probabilities.
- Compare direct files, matched codec copies and a small, paired loudspeaker-to-microphone replay sample across both classes. Keep the conditions separate. [ReplayDF](https://www.isca-archive.org/interspeech_2025/muller25_interspeech.html) found substantial degradation after re-recording. Never count these copies as independent speakers.
- Report the full three-way confusion matrix with counts for each condition, synthetic recall, human false alarms, coverage, deferrals by class, and errors. Include paired uncertainty by source or speaker and record median and p95 latency and peak memory. Count whole clips, not windows. A slow CPU or poor recall at matched false alarms is a reason to stop.
- Advance only if held-out AI-to-authentic misses fall and correct AI detections rise without higher human false alarms or higher deferral. Treat small or inconsistent differences as inconclusive. Any live integration would need separate approval, a new versioned policy and a repeat of the capacity checks including the 1.5 s p95 live limit.

## Reporting and fallback

Save the exact command before starting, the code revision, model and data checksums, split lists, runtime and hardware, UTC start and end times, raw outputs, errors and deviations. Keep a separate record for each run. Use pseudonymous clip IDs and publish only permitted aggregate results. Report precision, recall, F1, accuracy, EER and ROC-AUC alongside the three-way outcomes. Never tune on held-out results. Explain any exclusions and include all unsuccessful attempts in the run log.

If data rights, clean splits, CPU capacity or time are insufficient, defer the pilot. If the candidate fails the comparison, retain F5 and report the limitation. Even a positive pilot would support only a follow-up study under its tested conditions. It cannot replace Stage 13 evidence or establish H2 or H8.

## Estimated effort

These are planning estimates assuming approved inputs are ready and one person is working locally. The plan uses the existing CPU and free tools. It assumes no paid compute, no GPU and no model training.

| Activity | Working hours |
|---|---:|
| Verify the download and configure CPU inference | 0.5–1 |
| Connect an isolated local comparison runner | 2–3 |
| Prepare and evaluate the pilot clips | 3–5 |
| Choose cutoffs on development data and compare held-out results | 2–3 |
| Optional local application prototype and tests after a separate decision | 4–8 |
| Document results and check reproducibility | 2–3 |

Allow 3–4 hours for a first technical check and about 10–15 hours for the documented pilot. Including the optional prototype brings the estimate to roughly 14–23 working hours, or 2–3 working days. Data acquisition, approvals, production capacity testing and deployment are outside this estimate.
