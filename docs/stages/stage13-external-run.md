# Stage 13 — Guarded external evaluation

| | |
|---|---|
| **Stage** | 13 — DEEP-VOICE external evaluation |
| **Owner** | Khalil Dridi (D26) |
| **Reviewers** | All four team members |
| **Status** | D74 approved 2026-12-12: invalid run, no accepted external result; administrative closure pending all-four disposition brief review and independent reviewer teach-back and its acceptance |
| **Date** | Original brief: 2026-12-02; review corrections: 2026-12-15 |
| **Related PRs** | #133, #138, #147, #149, #197, #200, #205, #206, #207, #249, #259, #266, #269 |

## 1. In one paragraph

[doc] Stage 13 measures how frozen models trained on FoR TTS speech generalize to RVC voice
conversion in DEEP-VOICE. Khalil runs the frozen v1 bundle, frozen v2 bundle and baseline together
under one dataset-wide claim. F5 was verified before the D48 cutoff, so this run uses v1, v2 and
`baseline-v1`; the fallback is not applicable. Under the original procedure, stored scores would
support primary filtered and unfiltered reports, speaker summaries and secondary file-level results.
This brief also records one disputed scoring session and preliminary, unaccepted content in §5.1.
The saved invocation says `official_run_approved: false`, and the exact scoring command was not
preserved. The four direct approvals for D74 / ADR 0021 are recorded on [PR #259](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259); Iheb’s approval was posted after #259 merged as a proposal. The approval/status update was merged in [PR #266](https://github.com/kahlanzzi/voice-spoofing-detection/pull/266) (merge commit `cfa2afb66f142ca52133f7a6bdbd52e9b7b99a51`). The approved disposition declares the run invalid, accepts no external result, establishes neither H2 nor H8, prohibits rerun, further DEEP-VOICE access and saved-score analysis, and requires preservation of the incident artifacts unchanged. Stage 13 is not yet administratively closed: the all-four disposition-brief review and independent reviewer teach-back and its acceptance remain open. See the [incident vote status](../audit_evidence/stage13/20261209-incident-vote-status.md)
and [Execution Plan v3.0 §10](../reference/Execution_Plan_v3.0.md).

## 2. Inputs → outputs

| | Artifact | Source / consumer |
|---|---|---|
| In | Verified F4 bundle and frozen baseline | Donia → Khalil; [F4 evidence](../audit_evidence/stage12_bundle/README.md) |
| In | Verified F5 bundle and freeze record | Donia → Khalil; [F5 hand-off](../audit_evidence/v2_bundle/README.md), [D48](../decisions/0012-model-v2-track-and-joint-external-run.md) |
| In | Hash-pinned metadata manifest | [Frozen manifest](../../data/manifests/deepvoice_frozen_manifest.csv) |
| In | Passing, hash-pinned D58 evidence matching the run runtime | [Config template](../../configs/external_run.yaml) and runner verification |
| In | Reviewed paths, approved durable registry/output target and execution readiness | Team → Khalil |
| Out | One CSV and integrity sidecar per model, with common row columns | Intended procedure only; approved D74 prohibits any further analysis of the disputed run's saved files. |
| Out | Report and finalized dataset-wide claim, with hashes and line count | All-four review; project log and closing evidence PR |

[doc] Paths come from the reviewed configuration. The placeholders in the config template are
not executable defaults. A successful dummy Drive persistence check does not create or authorize
the official claim.

## 3. How it works, in execution order

1. Complete code review and synthetic checks. Before claiming, independently verify the approved
   Drive target's persistence using harmless dummy data and a new runtime. Record the exact paths,
   hashes and approvals; do not create the official claim during this rehearsal.
2. Verify the frozen metadata-manifest hash, F4 and baseline identities, and the selected D48 model
   set. F5 froze before the cutoff, so this run requires the verified v2 bundle and F5 record;
   v1 plus baseline is not a fallback. Use the architecture-aware bundle loader and its verified
   in-memory profile/policy. Recheck D58 against the actual run runtime.
3. `prepare_guarded_run` builds the scorers, creates the dataset-wide claim and verifies its
   persisted bytes **before any external audio read or model inference**. Calling it is an
   irreversible run step, not a harmless readiness check.
4. `score_guarded_dataset` consumes that prepared claim. Each complete, non-overlapping 2-second
   window receives frozen Stage 6 preprocessing separately; the short remainder is dropped.
   Store all complete-window scores and the frozen D17 filter flag so both views use one pass.
5. Validate score/run/artifact identities and complete window membership. Write per-model CSVs,
   sidecars and reports. Finalize the claim as succeeded, or retain an incomplete claim on failure.
   Never automatically retry or resume a partially executed external run.
6. Record final registry SHA-256 and line count immediately, preserve the output bytes and obtain
   all-four review. Downstream external-data analyses read these stored scores, not the audio.

[verified from source at `48aeeb1`] The preparation and scoring order above is implemented in
[`external_run.py`](../../src/evaluation/external_run.py). The actual storage/runtime behavior must
still be demonstrated at the run gate. [ADR 0007](../decisions/0007-stage13-reporting-and-access.md)
defines the durability and failure requirements.

## 4. Key decisions and reporting rules

- **D17/D19:** speech-filtered primary view, unfiltered sensitivity view, per-source-speaker tables.
  Filter rejection is distinct from model deferral.
- **D33:** retain all eight expected source speakers. If any speaker's rate is undefined, its
  equal-speaker mean is undefined with affected IDs/reasons; never average only the defined subset.
- **D34:** average calibrated window probabilities within each file/view, then apply the frozen
  threshold and band. Zero retained windows means no mean and no prediction. File CIs retain
  source-speaker clustering. Baseline raw scores are not calibrated probabilities.
- **D35/D36/D48:** one claim for the dataset across all model sets; one stored-score file per model.
  F5 deadline: **4 December 2026, 23:59 Africa/Tunis**. A different run ID or directory never permits
  another external run. The original plan scheduled 5–6 December; the 8 December
  run is now invalid under D74, with no accepted external result.
- **D58:** baseline MFCC reproduction and exact-runtime evidence precede the claim.
- **D52:** prepare the descriptive live warm-up analysis on simulated val-B calls; retain the
  approved three-kept-window warm-up rule. Report external end-of-call accuracy using D34.

[doc] Report the full D4 metric set, coverage/deferral, counts and clustered uncertainty, not
accuracy alone. Cover H2, H8 (paired v1–v2), RQ2 (CNN versus baseline), filter/drop counts and file
exclusions. State the dataset's documented **87.5% FAKE share and RVC-only scope**; these are not
new measurements from this preparation. Sources: [Protocol](../experimental_protocol.md),
[decision register](../decisions/README.md) and [plan §10](../reference/Execution_Plan_v3.0.md).

## 5. Evidence and remaining gates

- [verified from committed record] F4 manifest SHA-256:
  `edf4a205e12fc948a68575ebaa929145481aaa535d34e3353ef9535f92840efc`.
- [verified from committed record] Baseline artifact SHA-256:
  `42cc4d53a7cd881f56e4fa54fcf4797de8885b404d0a2b31c293555c868df10a`.
  Both identities are in [f4_record.json](../audit_evidence/stage12_bundle/f4_record.json).
- [verified by Khalil, 2026-12-01] F5 hand-off from an independently downloaded Drive copy:
  `python -m src.bundle.f5 verify` printed `architecture: crnn`, manifest SHA-256
  `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484`, and `F5 verify OK`.
  `external_run.verify_f5_artifacts` also accepted the copy and printed the same manifest SHA-256
  and architecture `crnn`. The check ran on clean current main `b52f292` with local CPU Python
  3.13.16; it verifies the hand-off, not the D58 runtime gate.
- [doc] #133 supplies guarded scoring/reporting; #147 corrects optional-Torch synthetic tests.
  #138 supplies the architecture-aware loader and synthetic handover test (Entry 186).
  Code availability does not establish verification of the future real F5 artifacts.
- [doc] Entry 198 / #149 records the earlier scratch-runtime and personal-Drive read-back. The later
  approved-target audit and read-back are recorded separately below and in Entries 235–236.
- [verified preparation audit] The approved folder, exact `registry/` and `output/` paths, probe,
  sharing and read-back are recorded in [the target audit](../audit_evidence/stage13_drive_target/README.md).
  PR #183 records Viewer access for the three reviewers and a byte-identical read-back from a
  separately allocated, read-only CPU Colab runtime. The 259-byte probe hash is
  `3fb7482a130a19c99730655001ec73aeefbc545f631aacfed47024d03c52430b`.
  This proves approved-target visibility and probe persistence only; it does not satisfy D58's T4
  runtime gate or authorize the external run.
- [verified, Drive bytes] A scoring session and its claim/report/score digests are summarized in §5.1 and `docs/audit_evidence/stage13/20261208-run-incident.md`. The saved invocation records `official_run_approved: false`; exact-session approvals are not linked in the operator checklist. Treat this as a governance incident, not retroactive authorization. The claim is preserved; no rerun or additional audio access is allowed.
- [verified from merged decision record] D74 / ADR 0021 is approved and its approval/status update merged in #266. The 8 December run is invalid; no external result is accepted, H2/H8 are not established, and the incident artifacts must remain unchanged. No rerun, further DEEP-VOICE audio access or analysis of saved scores is authorized. Khalil confirmed on 2026-12-12 that he understood and approved the D32 responses below; the wording was assistant-drafted and he authorized its use, so it is not presented as verbatim user-authored wording. All-four disposition-brief review and independent reviewer teach-back and its acceptance remain open before final administrative closeout. Do not commit raw audio, score CSVs, model files or secrets.
- [verified from merged records] PR #197 merged the D48 model-set guard: `prepare_guarded_run`
  refuses a v1-only setup because F5 froze before the cutoff, and its regression test confirms
  refusal occurs before D58 checks or claim creation. The full dependency-inclusive Linux suite
  passed in the CI run recorded by PR #200 (2,788 passed, 1 skipped, 6 warnings; CI source PR #198).
  This resolves the earlier Linux-CI gap for the two log-Mel scorer checks that Windows Application
  Control could not run locally. The same-session D58 report and preflight are recorded for the 8 Dec run in §5.1. D74 resolves how the incident is treated: the run is invalid and its outputs are not accepted. This CI result does not change that disposition.

### 5.1 Scoring session record and approval-state discrepancy (2026-12-08)

- Source commit: `507f87a485926f4dbfb7cf539e1de4e4b88f1766`.
- Runtime boot ID: `dd819a32-236a-4e63-89ae-8842a72bac49`; runtime observed active at `2026-12-08T19:20:55.219487Z`.
- D58 report: `processed/metadata/stage11/dry_run/20261208T192337Z/rehearsal/rehearsal_report.json`; SHA-256 `9bb92e23aed8d50fa2ef9973544082813cf5945b9188d6ab6b4694f8cab2844e`. Runtime reported Python 3.13.16, torch 2.11.0+cu130, Tesla T4.
- Read-only preflight stdout (Drive file ID `1ajdAkyQQV06tkNtMkyhhIxaI-bl6qTKQ`, 1,415 bytes, SHA-256 `f376563703a8cf841037939183e341d579e6fc0dcccb36a638ba720f47b65b93`) and empty stderr were preserved in the session folder. It recorded F4 `edf4a205e12fc948a68575ebaa929145481aaa535d34e3353ef9535f92840efc`, F5 `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484` (`crnn`), baseline `42cc4d53a7cd881f56e4fa54fcf4797de8885b404d0a2b31c293555c868df10a`, and manifest `7c7a3e52ef254841f53bc08018bd3f9fe7ad83d6cd84531832513c616695355f` (64 files).
- Config: `external_run.yaml` (Drive file ID `1Tq9YElvaWExWg9FJgYF9VJYFfL0eUdJ2`, 991 bytes), SHA-256 `5ba5796d07fe9370b40d18e6e3ac8091ed140675ca21f2cd158bd4554e3b4cb9`.
- Invocation: `invocation.json` (Drive file ID `1i6U2s0oSG51KiPMgdwEikBuV0fPRSwnc`, 808 bytes). **SHA-256 `e90ff4ae51ed4a9bc9542a4f4b01d029a6a1f20763e8d78ec801fe9fd247917b`; its recorded field is `official_run_approved: false`.** It records only the preflight command, not the later Terminal code that created the claim and scored; no exact scoring invocation file or digest was retained. The checklist's actual-session approval table has no session confirmations. Khalil reported that the team approved in person before the run; that report is not linked to exact-session approvals in GitHub.
- The recorded approval flag conflicts with the later claim and score writes. This record does not retroactively authorize them. D74 now declares the run invalid; do not reconstruct the missing scoring command or infer authorization from the successful process exit.

#### Durable claim and outputs

- Approved target: Drive folder ID `17BxyuWYp2DUTnHbyUEUuyDA0Gv8HJuJD`; registry and output remain in its approved subfolders.
- Run ID: `00e15c3e29cd499fa1bf38371039bb20`.
- Claim: `registry/claim-c0663eeb14fbe2f86900ed1bc36c60062f040139753d200aa224b01c0137ae57.json`; SHA-256 `7d099700653fd990d0945bed3155fad7c8efea00d2367541249b62904752bb7c`; 705 bytes, 15 lines. It records `status: succeeded`, claimed `19:39:06.653440Z`, finished `19:51:39.261412Z`.
- Report: `output/00e15c3e29cd499fa1bf38371039bb20/report.json` (Drive file ID `1EkVJ3tRaBGTmnrqm8jZDMitEOIkNh5Q7`, 218,179 bytes); SHA-256 `f497a15d78e2d884380c2ba0a0f9b6e692c33e975ef286ddab40647932d1be1a`.
- Score CSVs and sidecars remain in Drive, not Git. Each CSV has 14,960 rows and matches its report/sidecar digest:
  - `baseline-v1.csv`: `69a3e5fcf47c65012b46df3ed20b3e155c90cf316a14675a40a407e1a94c228a`
  - `bundle-v1.csv`: `660fa25a4f7b68efed49e47c9ec06deb6578a0e9e7e78ae21445461eba4f9062`
  - `bundle-v2.csv`: `a7ef27230409cabc5c1ebf49ee4aa88b62c28ec2513f50be534639a5dbb87991`
- Report counts: 14,960 complete windows; 1,275 filter-dropped windows; 1,303,255 dropped samples. All 64 expected files (56 FAKE, 8 REAL) and all eight speakers were evaluable.


### Preserved incident report identity (not accepted research evidence)

The report remains preserved at
`output/00e15c3e29cd499fa1bf38371039bb20/report.json`, SHA-256
`f497a15d78e2d884380c2ba0a0f9b6e692c33e975ef286ddab40647932d1be1a`,
as recorded above. No H8 EER values, differences, confidence intervals or supported
flags are reproduced here. Under approved D74, H2 and H8 are not established;
the report is incident evidence only and must not be accessed or analyzed further.
No pooled D4 reporting or H2 comparison is performed. Brief review, independent
reviewer teach-back and acceptance remain prerequisites for administrative closure.
This documentation correction did not access the report or other incident artifacts.

## 6. Historical D52 val-B warm-up preparation and evidence

The D52 content below records separate FoR val-B work. The approved Stage 13
invalid-run disposition is in section 9; this section grants no external access.

### D52 implementation and sampling convention

`src/evaluation/live_warmup.py` consumes fifteen ordered 2-second slots for one simulated
30-second call. Each slot is a calibrated probability or `None` for a D17-rejected window.
It reports the mean of every kept window and the shared frozen-policy label at 3, 5 and 10
kept windows. Unreached checkpoints are explicit; they are not model deferrals.

This helper does not construct calls, read audio, verify a bundle, or produce accuracy evidence.
The D52 analysis uses same-label val-B sequences, seed 2026, verified model/policy identities and
recorded clip membership. D52 does not specify a call count or replacement policy.
For review, the implementation convention selected on 26 November is:

- Start from the pinned val-B manifest, not a test split. Sort unique clip IDs within each label
  before a deterministic shuffle with seed 2026; record the RNG algorithm and library version.
- Partition each label's shuffled IDs into disjoint groups of fifteen 2-second clips. Use all
  complete groups: `floor(N_label / 15)` calls per label. Do not reuse clips or oversample a class.
- Record the IDs of the fewer-than-fifteen leftover clips per label; never silently discard them
  or pad a call. Record complete ordered call membership and its hash before looking at scores.
- Keep D17-rejected slots in the call as no-speech slots. Do not redraw a call to reach a checkpoint.
- Use exactly the same call membership for any model comparison. Do not claim independence of
  calls merely because clips are disjoint: clips can share speakers or near-duplicate groups.

The convention was submitted explicitly for review in PR #173, approved by Donia
and Malak, and merged; #174 and #175 received their approvals too. This is
implementation acceptance for the sampling convention. It avoids an arbitrary call-count target
and repeated clips while preserving D52's fixed seed, same-label sequences and duration.
Report reached/unreached counts and coverage/deferral alongside checkpoint accuracy; document
the denominator and treatment of uncertain predictions. Do not tune the three-window rule.

The calculation can be checked independently with:

```bash
python -m pytest -q tests/evaluation/test_live_warmup.py
```

### Exporting D52 membership before scoring

`python -m src.evaluation.live_warmup_plan` verifies the exact F2 manifest using
the shared loader, selects only val-B, and exports same-label call membership and
leftovers. It retains each clip's label, group and sample hash. No audio or scores
are read. The sampling convention above was reviewed in PR #173; exporting a plan does not authorize scoring.

From a clean reviewed checkout, obtain the full SHA with `git rev-parse HEAD`, then:

```text
python -m src.evaluation.live_warmup_plan --manifest data/manifests/for2sec_frozen_manifest.csv --output <outside-repo>/d52-call-plan.json --code-commit <full-reviewed-SHA>
```

The parent output directory must already exist. The command refuses to overwrite
an existing file and prints its SHA-256. Preserve that file and digest before
looking at scores. The SHA argument is caller-supplied provenance, not automatic
proof of a clean or approved checkout. Python's version is recorded in the file.
The scoring integration below performs bundle verification, D17 filtering, inference
and descriptive reporting. The completed val-B run and its review are recorded below.

### D52 report preparation

`src/evaluation/live_warmup_report.py` provides `report_from_plan`: supply the
exported plan path, F2 manifest path, expected plan SHA-256, a mapping of planned
clip IDs to calibrated probabilities (or `None` for D17 rejection), and the frozen
threshold and half-width. It re-verifies F2 and deterministic membership. Missing
or extra scores, altered ordering and plan hash mismatches fail. Leftover clips
must not be in the scoring map. The scoring caller remains responsible for bundle,
calibration, audio-hash and speech-filter provenance; this is not an inference runner.

At each of 3/5/10 kept windows, the report gives total/reached/unreached counts,
reached class counts, forced-binary metrics, three-way confusion, coverage/deferral
and non-deferred metrics. Its explicitly named verdict accuracy divides correct
non-deferred verdicts by **all reached calls**, so uncertain verdicts do not count
as correct. Unreached calls are excluded from metrics and counted separately.
EER/AUC are unavailable when fewer than two classes reach the checkpoint.
`report_json` converts undefined metric rates to JSON null. No threshold is fitted.

These are descriptive val-B summaries, not held-out results or a claim of independent
calls; no confidence interval is supplied by this helper. Review the reporting
denominators before using them in evidence. The scoring integration below supplies
provenance. The first real val-B export is recorded in the evidence note below;
its acceptance remains pending. Tests are synthetic.

### D52 frozen-bundle scoring integration

`src/evaluation/live_warmup_scoring.py::score_call_plan` accepts the exported plan,
F2 manifest, audio root, bundle directory, expected plan/bundle SHA-256 values and
caller-supplied clean reviewed code SHA. It validates the plan before audio access,
loads the verified model and uses its in-memory profile and policy. Only planned
val-B clips are decoded through the shared sample-hash verifier; leftovers are not read.
Each slot must be exactly two seconds and mono. D17-rejected slots retain a null
probability and are not inferred. Retained slots receive one raw logit and exactly
one calibration; the report applies the frozen band to their means without recalibration.
The existing frozen loader supports cnn, cnn-aug, crnn and aasist input dispatch.

The returned dictionary contains checkpoint metrics, per-slot sample hashes, speech
fractions, keep flags, raw logits and calibrated probabilities, plus bundle identity,
component versions, architecture and code SHA. It creates no registry claim and writes
no files. Use `report_json` for strict JSON export outside the repository. The caller
is responsible for preserving output bytes, runtime/dependency evidence and their hash.
The code SHA is a caller assertion, not automatic proof of approval or a clean checkout.

[verified, user-run] Linux verification at `9dcff263581e3e8f1416451b96a6939a10451938`:
**2757 passed, 1 skipped, 6 warnings in 454.82s (0:07:34)**, exit 0; PostgreSQL 18.7,
required Torch/PostgreSQL tests enabled. Tests use synthetic inputs; no real D52
result or official external-run permission follows from these checks.

### Saving a D52 report

From the reviewed clean checkout in the approved research runtime, run:

```text
python -m src.evaluation.live_warmup_export --plan-path <plan.json> --manifest-path data/manifests/for2sec_frozen_manifest.csv --audio-root <FoR-root> --bundle-dir <verified-bundle> --expected-plan-sha256 <plan-hash> --expected-bundle-sha256 <bundle-hash> --code-commit <full-reviewed-SHA> --output <outside-repo>/d52-report.json
```

The output parent must exist. The command reserves the output exclusively before
scoring, serializes undefined rates as null, flushes the report and prints the
SHA-256 of its exact bytes. Preserve the report and printed digest together.
It records Python, platform, CPU device and numerical/inference package versions,
plus UTC start/end times. These observations do not certify runtime approval or
replace the requirements pins. The code SHA remains caller-supplied provenance.
An inference failure leaves an empty reservation; a write failure may leave a
partial file. Neither is a completed report: preserve the error and inspect it
before any retry. This is a val-B command, not the official external runner.
No real scoring was performed when adding this command.

### D52 val-B execution evidence (26 November 2026)

The [D52 evidence note](../audit_evidence/d52_warmup/README.md) records the first
real export at merged PR #177, its exact code/input/output hashes, Drive location,
runtime and 3/5/10-kept-window metrics. All 88 constructed calls reached each
checkpoint; correct verdict counts were 75, 74 and 65, with 13, 14 and 23 deferrals.
This is descriptive val-B evidence, not an external result or a change to the
three-window minimum. Donia's independent review (Entry 260) reproduced the hashes,
membership, verdicts and denominators and accepted it as descriptive val-B evidence, with
limitations; the 3.13.18 runtime is the 2026.10 CPU runtime (Entry 159), not a run fault.
Stage 13 remains open and gated.

### External-run limitations

- One claim/run is recorded in §5.1. D74 declares it invalid; its saved outputs are not accepted evidence and must not be analyzed further. No rerun is permitted.
- Synthetic checks exercise behavior, not generalization or real Drive durability.
- The text-based governance allowlist is not a security sandbox; review actual I/O ordering too.
- Eight source speakers and one RVC dataset do not establish performance on all speakers, codecs,
  spoofing methods or fraud scenarios. File means are secondary scores, not newly calibrated risks.
- A failed run retains its claim. Further action requires team review; this brief grants no rerun.

## 7. Questions for the D32 teach-back

1. **Why wait for F5?** All eligible frozen models must share the single untouched external run;
   running v1 early would consume the dataset-wide opportunity (D48).
2. **What must happen before decoding?** Verify artifacts, metadata, runtime and approvals, then
   durably create and read back the claim. Failure before verified persistence prevents scoring.
3. **Is an empty filtered file authentic?** No. It has no mean or prediction; report it separately
   and exclude it from the relevant metric denominator (D34).
4. **How is a file verdict calculated?** Average stored calibrated probabilities for the chosen
   view and apply the frozen band once; do not recalibrate the mean or vote over labels.
5. **What happens after a disconnect?** Preserve the claim and evidence and stop for review;
   changing the output folder or model set does not authorize another attempt.
6. **Can results choose the deployed model?** No. D48 fixes deployment independently of test results.
7. **What may Stage 15 use from this incident?** Under approved D74, no DEEP-VOICE scores from
   this disputed run may be analyzed. Stage 15/16 may use only independently accepted FoR
   evidence; this run establishes no external hypothesis.

### Author-confirmed disposition responses (2026-12-12; not the D32 reviewer teach-back)

**Participant:** Khalil Dridi, Stage 13 operator.
**Record and provenance:** Khalil confirmed in chat on 2026-12-12 that he understood and agreed with these five answers and authorized their use. ChatGPT drafted the wording shown to him; it is not represented as a verbatim response written by Khalil. No corrections were requested. These are the author/operator's confirmed responses. They do not satisfy D32's requirement for a reviewer to answer section 7 without asking the author.

1. **Why wait for F5?** DEEP-VOICE is a one-time external evaluation. F5 had to be frozen first so v1, v2 and baseline could be evaluated together.
2. **What is the Stage 13 outcome?** The run is invalid because the exact scoring command could not be verified. No external result is accepted; H2 and H8 are not established.
3. **What happens to the saved scores?** Preserve the incident evidence unchanged. Do not analyze the saved scores.
4. **Can the run be repeated?** No. Do not rerun or access DEEP-VOICE audio again.
5. **What must the final report say?** There is no accepted external result; H2 and H8 are not established; disclose the approval/recording deviation.

### Disposition brief review records (15 December 2026)

These are conditional acceptances of the brief at
`61dc06167881d47a82a5359132a68d76f7ad34cb`, not session approvals or
independent D32 teach-backs. The requested textual corrections are prepared in
this follow-up; the reviewers must verify them before administrative closure.

| Reviewer | Direct record | Required corrections / remaining gate |
|---|---|---|
| Malak Ben Salem | [Brief review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/273#issuecomment-7734164883) | Accepted subject to replacing section 6's stale proposed-disposition heading with historical D52 context; approved disposition remains in section 9. |
| Iheb Zemzemi (`kahlanzzi`) | [Brief review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/273#issuecomment-7736209201) | Accepted subject to removing H8 values/flags and marking section 8's original procedure historical; editorial corrections also applied. |
| Donia Mabrouk | [Brief review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/273#issuecomment-7736209487) | Accepted subject to removing H8 values/flags, relabelling section 6 and clarifying historical dates; independent D32 still unassigned. |
| Khalil Dridi | Author of this correction branch | No new direct brief-acceptance statement is inferred from authorship or earlier incident votes. |

No final all-four acceptance of this corrected revision is claimed. The independent
reviewer D32 record is below; final administrative closeout remains pending.

### Independent reviewer D32 teach-back — accepted

[Donia's independent record](https://github.com/kahlanzzi/voice-spoofing-detection/pull/289#issuecomment-7809447746)
states that she answered the section 7 questions face to face without the author or AI help.
[Her seven answers](https://github.com/kahlanzzi/voice-spoofing-detection/pull/289#issuecomment-7809486786)
are linked separately. The author-confirmed responses above remain historical preparation.

| Required evidence | Actual record |
|---|---|
| Reviewer | Donia Mabrouk |
| Date/time and revision | 17 Dec 2026, 15:00 Tunis; `0084803` |
| Section 7 answers 1–7 | [Donia's answers](https://github.com/kahlanzzi/voice-spoofing-detection/pull/289#issuecomment-7809486786) |
| Corrections | None reported |
| Acceptance | [Accepted by Donia](https://github.com/kahlanzzi/voice-spoofing-detection/pull/289#issuecomment-7809447746) |

## 8. How to verify

From the repository root with its documented test dependencies, run synthetic checks only:

```bash
python -m pytest -q tests/evaluation/test_external_run.py tests/governance/test_deepvoice_access.py
python -m pytest -q tests/bundle/test_model_loader_v2.py
python -m pytest -q
git diff --check
```

[doc] Record actual pass/skip/failure output, Python/dependency versions and tested commit in the
PR. Follow [setup](../setup.md) for Torch and PostgreSQL requirements; skipped groups are not passes.
The [operator review checklist](stage13-operator-review.md) records the superseded
original run-preparation procedure: it required the exact invocation, configuration,
paths and same-session evidence for four reviewers before the claim. It is historical
context only. Approved D74 prohibits another run, further external audio access and
any analysis of preserved external outputs; section 8 authorizes synthetic code checks
only. Administrative review uses the decision and review records, not the saved scores.

The checklist's [session rule](stage13-operator-review.md#41-session-rule--procedure-approvals-recorded-revision-check-open)
separates fixed inputs from explicitly listed session-dependent fields. It never substitutes for
actual-session approval or permits a retry of a claim. Approved D74 prohibits a rerun; this checklist
does not authorize another claim or any further DEEP-VOICE access.

## 9. Approved invalid-run disposition and administrative closure

[doc] [D74 / ADR 0021](../decisions/0021-stage13-invalid-run-disposition.md)
records the approved disposition. The independent D32 teach-back was accepted by Donia on 17 Dec. The administrative closeout remains subject to review of this record and the brief acceptances.

| Reporting item | Approved disposition |
|---|---|
| Accepted external result | None |
| H2 and H8 | Not established; no supported/refuted claim from this session |
| External CNN/baseline, shift and file-level comparisons | Unavailable as accepted evidence |
| Original claim and outputs | Preserved unchanged as incident evidence |
| Rerun, audio access, further score analysis | Prohibited by approved D74; preserve the incident artifacts unchanged |
| F5 deployment and accepted FoR evidence | Continue under their existing decisions; F5 deployment follows D48 (5) |

Scope note: sections 1–5.1 and the original run-preparation wording in section 8 preserve historical method and incident context. Older references to external reporting, pooled D4/H2 or Stage 15/16 use of these scores do not authorize that work; approved D74 governs. The disputed run has no accepted external outputs.

The original scoring procedure in sections 1–4 documents the intended experiment, and section
5.1 retains the incident record. Neither supplies an accepted external result.

Closure checklist (record actual evidence; never fill by inference):
- [x] All four direct approval positions for D74 are recorded on #259; Iheb's approval was posted after #259 merged as a proposal.
- [x] D74 approval/status update merged in #266; merge commit `cfa2afb66f142ca52133f7a6bdbd52e9b7b99a51`.
- [ ] Confirm final all-four disposition brief acceptance. #273 recorded three conditional reviews; #289 applied the corrections and Donia approved the revised brief.
- [x] Khalil confirmed on 2026-12-12 that he understood and approved the five D32 responses above. The wording was assistant-drafted and authorized for use; no corrections were requested. This is not the independent reviewer teach-back; the independent record follows.
- [x] Donia recorded the independent section 7 teach-back and acceptance at 0084803; evidence is linked above.
- [ ] After review and D32 acceptance, a final closeout updates the roadmap, current plan status and report to administratively closed without an accepted external result, citing the decision and actual review evidence.

No inference or score processing is needed. This administrative closeout requires reviewed merge; Stage 13 has no accepted external result.
