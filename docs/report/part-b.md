# Part B — Data partition and preprocessing (Stages 4–6)

**Author:** Malak Ben Salem (D26) · **Reviewer:** Donia Mabrouk (the Part B consumer, D26) · **Status:** draft for report review · **Sources:** the accepted [Stage 4](../stages/stage04-split.md), [Stage 5](../stages/stage05-dataset-freeze.md), and [Stage 6](../stages/stage06-preprocessing.md) briefs and the evidence linked below.

| § | Content | Primary evidence |
|---|---|---|
| B.0 | Purpose and data roles | [Stage 1 dataset audit](../dataset_audit.md) |
| B.1 | Leakage-aware split | [Stage 4 split report](../audit_evidence/stage4_split/for2sec_split_report.md) |
| B.2 | Dataset freeze (F2) | [Stage 5 freeze report](../audit_evidence/stage5_freeze/freeze_report.md) |
| B.3 | Preprocessing profile (F3) | [Stage 6 profile report](../audit_evidence/stage6_preprocessing/profile_report.md) |
| B.4 | Hand-over and limitations | Stage 4–6 briefs, D26 |

## B.0 Purpose and data roles

Part B established the data identity and preprocessing contract used by model development and evaluation. Malak owned the split, manifest freeze, and preprocessing profile; Donia reviewed their hand-over to Part C (D26). The input was the audited FoR-2sec inventory from Stage 1. The split assigned recordings before model choices were made; F2 froze the membership and partition fields; F3 froze the waveform and feature transformations. Part B did not train a detector or measure its accuracy.

The pinned FoR inventory contained **17,721** recordings: **8,800 REAL** and **8,921 FAKE** (**7,592 FAKE_mp3**, **1,329 FAKE_other**). The [Stage 1 dataset audit](../dataset_audit.md) records the class totals and codec subgroup counts directly. The externally reserved DEEP-VOICE material was represented at this stage by file-level metadata only (D20). Part B made no external performance claim.

## B.1 Stage 4 — Leakage-aware FoR split

### B.1.1 Method

The packaged dataset split was not used. D13 required a controlled project split from the pinned Stage 1 metadata inventory. Speaker identifiers were unavailable, so D14 used the `neardup_group_095` near-duplicate component as the indivisible assignment unit: all members of one component went to the same partition. This limits the identified near-duplicate leakage risk without claiming speaker independence.

With seed **2026**, the splitter allocated those groups while stratifying **REAL**, **FAKE_mp3**, and **FAKE_other** (D16). It targeted **70% train, 7.5% val-A, 7.5% val-B, and 15% test**. D9 assigned distinct jobs to the validation partitions: val-A for model/configuration selection and val-B for threshold and calibration decisions. The test portion was reserved for the guarded one-time measurement. The assignment was checked for complete and unique paths, valid labels and splits, group isolation, and class/subgroup proportions within one percentage point ([split report](../audit_evidence/stage4_split/for2sec_split_report.md)).

### B.1.2 Result and limits

| Partition | Recordings | Intended role |
|---|---:|---|
| train | 12,404 | Fit models and train-only statistics |
| val-A | 1,330 | Choose model configuration, epoch, and seed |
| val-B | 1,329 | Choose threshold and calibration |
| test | 2,658 | Guarded, once-only FoR evaluation |

The [official split report](../audit_evidence/stage4_split/for2sec_split_report.md) recorded all checks as passing and a maximum class/subgroup proportion deviation of **0.034537 percentage points**. A clean rerun produced the same **17,721-row** assignment SHA-256, `853d947499e76c4cc9da5b69df384588f0023c21ed93f6a2dec1940f8988aa20`. The assignment CSV remained on Drive rather than in Git; Stage 5 consumed it as a candidate, not as an already frozen manifest.

This metadata-driven grouping was a proxy for leakage control. Without speaker IDs, it cannot establish that every same-speaker recording stayed in one partition. Stratification addressed only the three registered class/subgroup labels, not every recording source or future traffic.

## B.2 Stage 5 — Dataset freeze (F2)

Stage 5 joined each pinned FoR inventory row to exactly one approved Stage 4 assignment. It rejected missing or duplicate paths, inconsistent labels, invalid groups or partitions, count mismatches, and hash mismatches. It wrote the FoR manifest with path, label, subgroup, group, split, and sample hash fields needed downstream. It also wrote a separate external-test manifest from the metadata permitted by D20; no external audio was decoded ([Stage 5 brief](../stages/stage05-dataset-freeze.md), [freeze report](../audit_evidence/stage5_freeze/freeze_report.md)).

| Frozen artifact | Rows | SHA-256 |
|---|---:|---|
| FoR manifest | 17,721 | `badfe948fb7b833357783dd18be00f6bb36253cf8699dc4c4beb4df2b07706f8` |
| External metadata-only manifest | 64 | `7c7a3e52ef254841f53bc08018bd3f9fe7ad83d6cd84531832513c616695355f` |
| Hash ledger | — | `c9fc2e230c0883028459d0b2b8de4f6ee537676cd5a4e259e9d0f545c60943cc` |

The [freeze report](../audit_evidence/stage5_freeze/freeze_report.md) recorded **14** validation checks as passing. Two clean runs from the same implementation commit reproduced all five freeze outputs byte for byte ([determinism check](../audit_evidence/stage5_freeze/determinism_check.json)). After Donia's review, D28 approved the exact manifest and ledger hashes as F2. Changing a frozen pin, path, label, subgroup, group, partition, or sample hash therefore requires a new decision.

The freeze proves identity and reproducibility for the recorded inputs and implementation. A matching file hash does not independently prove the scientific correctness of an upstream label. The 64-row external manifest identifies files; it supplies no evidence about their audio quality or model performance.

## B.3 Stage 6 — Preprocessing profile (F3)

### B.3.1 Waveform and features

Stage 6 first checked the F2 manifest and each FoR sample hash. The frozen D39/F3 profile then averaged channels to mono, resampled with `soxr_hq` to **16 kHz**, and trimmed only leading and trailing frames below **−50 dBFS** using **20 ms** frame-RMS windows. It kept all-silent input and centre-padded or cropped each clip to **32,000 samples**, exactly two seconds ([Stage 6 brief](../stages/stage06-preprocessing.md), [`configs/preprocessing.yaml`](../../configs/preprocessing.yaml)).

The CNN feature path computed **64 natural-log Mel bands** from 0 to **7.6 kHz**, with a 512-point FFT, 400-sample Hann window, 160-sample hop, no centring, power 1, and epsilon `1e-6`. The resulting feature shape was `(1, 64, 197)`. The evaluation-only MFCC baseline used **20 DCT-II coefficients**, summarized by each coefficient's mean and standard deviation into **40 values**. Baseline train-only standardization was a separate D37 decision, not part of F3.

### B.3.2 Validation and compute

The final validation checked all **17,721** F2 rows and their sample hashes ([profile report](../audit_evidence/stage6_preprocessing/profile_report.md)). D18's invariance check converted **90** FoR clips (ten per subgroup, each to 40, 44.1, and 48 kHz stereo) and compared both log-Mel and MFCC features after the same preprocessing: **180 comparisons**. The maximum relative L2 error was **0.0021238185** against a **0.01** limit, and the minimum cosine similarity was **0.9999977627** against a **0.999** minimum over those 180 comparisons ([profile report](../audit_evidence/stage6_preprocessing/profile_report.json), [`invariance.csv`](../audit_evidence/stage6_preprocessing/invariance.csv)).

The train-only FAKE-versus-REAL RMS separability AUC was **0.698602**, below the preregistered **0.75** threshold, so D39 left loudness normalization off. The train-only FAKE_other-versus-REAL silence AUC was **0.749901** (LOW). Its all-split value, **0.750071** (MODERATE), included test rows and was descriptive only; it was not a gate or a reason to tune the profile ([shortcut screen](../audit_evidence/stage6_preprocessing/shortcut_screen.csv), D39). The validation also reported padding by class and subgroup because trim-and-pad behavior could otherwise be a shortcut.

Two corrected validation runs produced byte-identical outputs ([determinism check](../audit_evidence/stage6_preprocessing/determinism.json)). A separate Tesla T4 compute-only benchmark selected batch size **256** as the largest successful candidate within 80% of available VRAM; it performed no optimizer steps and saved no checkpoint ([benchmark](../audit_evidence/stage6_preprocessing/benchmark.md), D39). That benchmark did not measure training convergence or model quality.

### B.3.3 Limits

The first D18 candidate used an 8 kHz Mel edge and failed its resampling check; the 7.6 kHz edge was chosen after examining the same converted clips. Its later pass is therefore not an independent test of that choice. The D18 conversions began with 16 kHz FoR audio, so they do not establish anti-alias behavior for native wideband recordings. Edge trimming leaves internal pauses intact. These limitations were retained with F3 rather than changed after model results ([Stage 6 brief §6](../stages/stage06-preprocessing.md)).

## B.4 Hand-over to model building

The D26 B→C hand-over supplied the F2 manifests and the F3 preprocessing inputs and outputs to Donia's Part C. Later training and evaluation used those identities and transformations rather than recreating a split or feature profile. The Part C report describes model fitting and FoR test results separately; Stage 14 reports robustness separately. The external dataset was not used to choose Part B settings.
