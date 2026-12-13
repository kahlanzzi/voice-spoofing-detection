# Stage 16 — Error analysis on accepted FoR scores (partial draft)

The score-only analysis used the accepted Stage 11 outputs for CNN v1 seed 0,
CRNN v2 seed 1 and baseline-v1. All three represented the same 2,658 FoR test
clips (1,338 spoofed and 1,320 bona fide). The accepted report/file hashes, frozen
manifest membership, labels, D14 groups and decision rules were verified before
counting errors. There was no new model inference, fitting or threshold selection.

| Model | Forced false synthetic | Forced false authentic | Deferred | Wrong / non-deferred |
|---|---:|---:|---:|---:|
| CNN v1 seed 0 | 3 | 0 | 273 | 0 / 2,385 |
| CRNN v2 seed 1 | 6 | 0 | 275 | 0 / 2,383 |
| Baseline-v1 | 0 | 5 | 0 | 5 / 2,658 |

Source for every count:
[error_report.json](../audit_evidence/stage16_for/error_report.json).
Forced-binary errors included deferred clips; deferrals were also reported as
a separate outcome. Non-deferred error rates used only clips with a verdict.
All forced CNN errors fell in the deferred subset on this particular set. The
zero conditional error count did not mean perfect detection: 273/275 clips had
an uncertain outcome, and the observation was limited to the in-domain FoR split.

The [slice CSV](../audit_evidence/stage16_for/error_slices.csv) and JSON reported
REAL, FAKE_mp3 and FAKE_other rows, ten fixed displayed-confidence bins, and
deferred/non-deferred subsets, with their denominators. Confidence followed
FR-06 (`round(max(p,1-p),2)`); thresholds were applied to saved unrounded p,
never reconstructed from confidence. Baseline margins had no confidence bins
because they were not probabilities. Empty denominators were null.

The accepted v1 H5 result was reused, including its original cluster-bootstrap
interval: forced-binary subgroup recall was 1.0 for both FAKE_mp3 and FAKE_other,
so the difference and its 95% interval were 0.0 and [0.0, 0.0]. H5 was not
supported. This did not establish absence of MP3 shortcuts; ceiling performance
and the package's label/MP3-history confounding remained limitations. V2 subgroup
counts were descriptive and did not constitute a new H5 test.

These clean FoR findings addressed the in-domain error consequences of T1,
the subgroup observations for T5, and descriptive confidence/deferral for T6.
They did not establish the external T2 behavior, Stage 14's T3/T4 degradation
behavior, or a T7 pipeline/silence cause. D74 prohibited external score/audio
access and preserved-score analysis. FoR speaker analysis was unavailable:
the package had no verified speaker IDs, and D14 groups/fileN tokens were not
speaker identities (dataset audit §2).

**Remaining work:** H7 required F3 per-clip silence measurements and REAL train
quartiles; D43 required per-clip RMS, class-specific train quartiles and the
descriptive other-seed raw-score rows. Aggregate Stage 6 shortcut AUCs could
not replace these inputs. Neither analysis had a result at this revision.
Donia's content review, completed cue analyses and an independent D32 teach-back
were still required. This partial draft did not close Stage 16.

The [brief](../stages/stage16-error-analysis.md) and
[guide](../stage16_error_analysis.md) record conventions and reproduction steps.
