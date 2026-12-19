# D76 approval and metadata preflight

Prepared 19 Dec 2026. Owner Khalil. Codex checked public source metadata. The pilot has not reached audio acquisition or scoring.

## Approval record

[All four approvals](approval_record.json) were recorded against protocol `bef3843` after #308 merged as `106682d`. The local gate record was committed as `770360d` before metadata retrieval.

## Metadata findings

The [metadata audit](metadata_eligibility.json) covers only 100 Spark-TTS and 100 Edge-TTS English rows at MLAAD-tiny revision `9143e5ea709575ebab6bec52840a1043aada7bb1`. It makes no claim about the rest of the corpus.

| Group | Named LibriSpeech matches | Unverified source aliases | Verified eligible |
|---|---:|---:|---:|
| Spark-TTS | 57 | 43 | 0 |
| Edge-TTS | 63 | 37 | 0 |

The source narrators Judy Bieber and Elizabeth Klett appear as LibriSpeech IDs 100 and 1259 in train-clean-360. The candidate card lists LibriSpeech training speech. These rows fail D76's source-speaker exclusion.

The source aliases elliot_miller and mary_ann resemble LibriSpeech names Elliott Miller (3717) and MaryAnn (3645). These are unresolved identities. Treat them as unverified and ineligible, not as proven matches or evidence of independence.

## Evidence

- [Pinned MLAAD Spark metadata](https://huggingface.co/datasets/mueller91/MLAAD-tiny/blob/9143e5ea709575ebab6bec52840a1043aada7bb1/fake/en/Spark-TTS-0.5B/meta.csv)
- [Pinned MLAAD Edge metadata](https://huggingface.co/datasets/mueller91/MLAAD-tiny/blob/9143e5ea709575ebab6bec52840a1043aada7bb1/fake/en/Edge-TTS/meta.csv)
- [LibriSpeech speaker-list mirror](https://github.com/oscarknagg/voicemap/blob/master/data/LibriSpeech/SPEAKERS.TXT). A mirror supplied the named matches. The direct OpenSLR metadata URL returned 404. Both attempts are retained.
- [Candidate training sources at the approved revision](https://huggingface.co/Tamarillo/voice-deepfake-guard-base/blob/cb356ae5ecba92fda33dcc01f1d797230b26f24c/README.md).
- [Request log and SHA-256 values](metadata_requests.json). Raw text, audit scripts and logs remain outside Git in the local pilot evidence folder.

## Status and next gate

**Not completed.** No weights or audio have been downloaded and no model inference has run. The data gate has not passed. This is a provenance finding and gives no detection result. The existing model, production, H2/H8 and Stage 13 disposition are unchanged.

Find an alternative licensed source, or a verified eligible subset, with speaker/source evidence satisfying D76. Malak reviews provenance. Do not relax exclusions to reach the target count. Stop by 12:00 Tunis on Mon 21 Dec if held-out results are unavailable. The report deadline remains 18:00.

Governance passed 204 tests at the initial approval-record step. Final metadata checks are recorded in the associated commit and local check log. This preparation remains subject to human review.
