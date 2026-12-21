# DFADD comparison after the D76 deadline

**Future-work evidence only · Khalil · 21 December 2026**

The [D76 pilot](../../cpu-detector-proposal.md) was **not completed** by noon Tunis. DeepSpeak access was pending and the team had no verified speaker crosswalk. Khalil extended the local work until midnight and delegated the choice of a separate comparison. Codex selected DFADD with cross-corpus speaker overlap explicitly unknown. The [original approvals](approval_record.json) did not cover those changes. This exercise did not change accepted results, establish H2 or H8 under D74, or support deployment. Production stayed on v0.3.1 under D69 (4).

## What the detectors returned

Each row used the same 100 genuine and 100 synthetic held-out clips. The compressed copies used the same recordings again. Detection meant an explicit synthetic verdict. The three synthetic columns sum to 100. One genuine clip received no speech verdict from either system in both conditions.

| Input | System | Synthetic detected | Synthetic called authentic | Synthetic deferred | Genuine flagged synthetic | All unanswered / 200 | Median CPU ms/window |
|---|---|---:|---:|---:|---:|---:|---:|
| Original | F5 | 0 | 88 | 12 | 0 | 13 | 10.50 |
| Original | Tamarillo | 60 | 40 | 0 | 0 | 1 | 1031.81 |
| Vorbis | F5 | 0 | 70 | 30 | 0 | 34 | 10.40 |
| Vorbis | Tamarillo | 65 | 35 | 0 | 0 | 1 | 1036.61 |

Tamarillo flagged more synthetic clips but still called 40 original synthetic clips authentic. Its median time per original window was about 98 times F5's. The comparison included different decision policies. It could not isolate the effect of changing the model. Zero observed false alarms did not establish a zero false-alarm rate.

| Input | System | Answered accuracy | Synthetic precision | F1 | EER | ROC AUC |
|---|---|---:|---:|---:|---:|---:|
| Original | F5 | 0.5294 | undefined | 0.0000 | 0.2323 | 0.8610 |
| Original | Tamarillo | 0.7990 | 1.0000 | 0.7500 | 0.1100 | 0.9628 |
| Vorbis | F5 | 0.5783 | undefined | 0.0000 | 0.2727 | 0.8228 |
| Vorbis | Tamarillo | 0.8241 | 1.0000 | 0.7879 | 0.1000 | 0.9715 |

Answered accuracy excluded deferrals and missing speech. F1 counted unanswered synthetic clips as undetected. EER and AUC used the 199 clips scored by both models in each condition. F5 made no positive predictions. Its synthetic precision was undefined.

## Scope and method

- The [DFADD test package](https://huggingface.co/datasets/SpeechAntiSpoofingBenchmarks/DFADD/tree/b1931ebdaab2998a0b50fe337bb08eabf9ca9433) supplied genuine VCTK recordings and synthetic clips. The package cited MIT for DFADD and CC BY 4.0 for [VCTK, Yamagishi, Veaux and MacDonald](https://doi.org/10.7488/ds/2645). The [DFADD paper](https://arxiv.org/abs/2409.08731) described LJSpeech text prompts. The [candidate publisher](https://huggingface.co/Tamarillo/voice-deepfake-guard-base/blob/cb356ae5ecba92fda33dcc01f1d797230b26f24c/README.md) had already benchmarked DFADD.
- A fixed selection used one VCTK speaker for development (p227, prompt indices 1–150, Grad-TTS and Matcha-TTS) and another for evaluation (p228, 151–300, NaturalSpeech 2, PFlow-TTS and StyleTTS 2). Each split used 100 clips per class. Candidates within class and split were sorted by SHA-256 of the UTF-8 string `D76-metadata-feasibility-v1|` followed by the packaged utterance ID. The first 100 were kept. All 400 decoded hashes differed. Distinct indices did not establish transcript independence. The split confounded speaker and generator. Overlap with FoR and candidate training or pretraining speakers remained unknown. A single held-out speaker precluded speaker-level intervals.
- F5 used the frozen bundle and its original uncertainty band. Tamarillo used the pinned INT8 ONNX export, per-window normalization and fake-class softmax averaged over retained windows. Both used the same speech filter on complete two-second 16 kHz windows. Five short clips stayed in the denominators. Development minimized synthetic clips called authentic within F5's false-alarm and deferral counts, then maximized synthetic detections. Both Tamarillo bounds equalled `0.1574332956241728`, leaving no uncertainty band. Scores were uncalibrated. The cutoffs and commands were locked before evaluation.
- Matched copies used SoundFile 0.14.0 and libsndfile 1.2.2 with default Ogg Vorbis encoding and verified sample counts. The local Windows CPU run used Python 3.13.16, ONNX Runtime 1.32.0, one inference thread and Intel family 6 model 191. Timing charged both systems the shared speech filter plus their own scoring time, excluding model startup. These timings did not measure production capacity.

## Attempts and failures

The first download connection failed. Initial preparation stopped before the second shard arrived. Both shard hashes subsequently matched before extraction and scoring. No FoR or DEEP-VOICE audio or Stage 13 evidence entered the comparison.

The replay used the first two eligible held-out clips per class in selection order with at least two seconds of audio. A headset earcup played them to its attached microphone. Recordings were aligned by cross-correlation and resampled from 48 to 16 kHz without added gain. The physical distance and actual volume were unmeasured.

| Attempt | Windows retained / 7 | Outcome |
|---|---:|---|
| Original | 0 | All four clips unanswered |
| Higher-level repeat | 0 | Highest speech fraction 49%, below the fixed 50% minimum |
| Closer-microphone repeat | 3 | Both systems called both synthetic clips authentic. Neither genuine clip received a verdict. |

The last two attempts followed inspection of the earlier failures. They used unchanged cutoffs and stayed separate. These were repeated measurements of four clips from one speaker. They could not estimate replay performance or demonstrate real-world superiority.

## Local evidence index

Codex conducted an automated assessment under Khalil's delegation. No independent eligibility sign-off was inferred. The local runner was `e0ab3b74a65266f30f6f08208a0018b07f5e7992`, with separate follow-up scope, deadline and single-speaker handling beyond #309. This documentation did not ship that code. The local evidence retained commands, receipts, per-window logits, per-clip scores, errors and acquisition details. The hashes below identify those files for local verification. They do not make the private files available through Git.

| Artifact | SHA-256 |
|---|---|
| candidate_sha256 | `b516992c4d866942045d788c33455e2c3fa06bb2d3a5c5ffbf72905af0e45569` |
| f5_manifest_sha256 | `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484` |
| manifest.json | `49ed05ac8963d3bab1b43cb78e37dab20cfe56a7c41f44a6d735e2bcbcb3cdb3` |
| assessment.json | `4c1b3ee0b4bbe62f5f488102a3e6d06415d33345a672568c30933596aa634ce1` |
| commands.json | `decf33a2b714cdcd2df1149a2fcaf29ecd5f2c191148e4632dde266c5c7ff8d3` |
| policy.json | `2f12dbe1dcac3388919e7a047ae44da756736046df376622fb01772190b2b9cf` |
| locked.json | `9ef39cba6621e3b00c8a15d99d265ceb9af503eaf6033540a722f0bd5c74b05b` |
| report.json | `8b8f6b577a26b22053f99524e6976c069b4f7abb8f944c475aa1c8d7d73575d3` |
| verified.json | `17585c42d0234550a1bfa64a407cec46b17054489604d90d7ab48f629e8cdb39` |
| Development scores.jsonl | `35697dc4284618a544eaec5f0cad85c226e177c92961ae89a882d1f2f314ad43` |
| Development windows.jsonl | `6e36cbd4da3de50498db7be34751944765450d1653b3b9c651b83bc07fdcb150` |
| Direct scores.jsonl | `9aeff63eead487890d99beae2e46cfe4a5b86430b089eecdf75def8e462d780e` |
| Direct windows.jsonl | `2929d521c7307916ff6efac1cee1757199a63847525f2962e0cd582bc8a90108` |
| Codec scores.jsonl | `97a9a0174e467717cbae87294411af6cdff29d37e758170810a79f9e86979393` |
| Codec windows.jsonl | `cad103bad113dc63e2f4be8ed9fff1f9f3006a93e40e2f5bc327310e4318fc6c` |
| Replay 1 scores.jsonl | `d72c98d63ed5ddda949623fe8ad01c1e2ccf32f8bf869dacf7424aa18c8ceed1` |
| Replay 1 windows.jsonl | `109c623b24cc3d7f0b1afacd352ad7b222d29fc36d5c71dea8d66f4517cfe92f` |
| Replay 2 scores.jsonl | `048d936687fb3ffb494ca66d5e1f5074a2f80f52c119b200b2f08f8bf2035b50` |
| Replay 2 windows.jsonl | `96cc969d0c3a3c33fa53400d479adf1256804d9f57d14f37f8aeb802dc1a6deb` |
| Replay 3 scores.jsonl | `ecced1bf60ae6365bef16da65cb3d4dd8e01e2ced14a7117c358270e56a1939a` |
| Replay 3 windows.jsonl | `a5d2f7348efe457d62005eec3e249b195d3fa69bc86c9adb4f85ad0257383f99` |
