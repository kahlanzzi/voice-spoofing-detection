# Track V — Model v2 (V1–V5)

| | |
|---|---|
| **Stage** | Track V — model v2: augmentation and selection set (V1), candidates (V2), training and selection (V3), risk-v2 and the v2 FoR test (V4), ModelBundle v2 freeze F5 (V5) |
| **Owner** | Donia Mabrouk (Track V lead, Execution Plan v3.0 §6); V1 by Malak Ben Salem (Execution Plan v3.0 §9 V1, Donia reviewer) |
| **Reviewer(s)** | Khalil Dridi (required: Part C consumer, D26; Stage 13 receives F5); Iheb Zemzemi (F5 consumer, API); Malak Ben Salem (step V1) |
| **Status** | Draft — in review |
| **Date** | 2026-12-06 |
| **Related PRs** | V1: #126, #131, #134, #140, #152, #153, #159, #163 · V2: #127, #129, #130, #137, #138, #156 · V3: #186 · V4: #141, #150, #157, #187, #192 (v2 FoR test: #142, #148, #158, #194, #198, #199) · V5: #144, #195, #196 |

The v2 FoR test run (part of V4) has its own accepted brief: [stage11-for-test.md §9](stage11-for-test.md#9-model-v2-run-track-v-v4-d48-7).
This brief links to it and does not repeat it. Track V was closed in Entry 254 without a brief for
V1–V3 and V5; this file fills that gap for the Stage 19 report.

## 1. In one paragraph

Model v2 answers two of the professor's midterm points (Execution Plan v3.0 §2): move beyond the
plain CNN, and train on audio closer to real calls than FoR's clean studio clips. Three candidates
were fixed before any training (D49, D61): `cnn-aug` (the v1 network, a control that isolates the
effect of augmentation), `crnn` (CNN front-end + bidirectional LSTM) and `aasist` (a published
spoofing-specific model). All three are trained on FoR train only, with on-the-fly waveform
augmentation (noise, rooms, codecs, gain, RawBoost) applied to REAL and FAKE alike and deliberately
without white noise, so Stage 14 keeps one family the model never saw (D50, D56, H9). v1 already
reached val-A EER 0, so clean val-A cannot rank models; v2 is selected on **M**, the mean val-A EER
over five fixed conditions (set S). `crnn` won (M 1.92%), seed 1 became the bundle seed, `risk-v2`
was fitted on val-B, the v2 set had its single FoR test run, and the result was frozen as **F5**
(`64d7464e…`) on Tue 1 Dec, before the Fri 4 Dec cut-off (D48 (4), D66). F5 is the deployed model by
rule, whatever its test results (D48 (5)). Every number below is validation data except the linked
test run; whether v2 generalizes better than v1 is H8 (Stage 13) and H9 (Stage 14), not this stage.

## 2. Inputs → outputs

| | What | From / to | Path |
|---|---|---|---|
| In | F2 FoR manifest (D28) and F3 profile (D39), unchanged from v1 | Stages 5–6 (Malak) | `data/manifests/for2sec_frozen_manifest.csv`, `configs/preprocessing.yaml` |
| In | v1 design and caches: D42 network (for `cnn-aug`), Stage 8 train log-Mel (clean per-bin statistics, D61 (5)), Stage 8 val-A and Stage 10 val-B log-Mel (known answers) | Stages 8–10 (Donia) | `docs/audit_evidence/stage8_cnn/`, `stage10_risk/` |
| In | MUSAN noise (OpenSLR 17) and RIRS_NOISES (OpenSLR 28), licence and hash pinned, split 50/50 by file | V1 (Malak) | `configs/augmentation.yaml`; `docs/audit_evidence/trackV_v1b/` |
| Out | Selection set S (1,330 val-A clips × 5 conditions) and the training-half resource cache | V2–V4 | Drive `processed/v2/`; evidence `docs/audit_evidence/trackV_v1c_build/` |
| Out | Checkpoints `aasist`, `cnn-aug` seed 0; `crnn` seeds 0–2 (bundle seed 1) | V4, F5, Stage 14 | Drive `checkpoints/v2_search/model-v2/`; evidence `docs/audit_evidence/v2_search/` |
| Out | `risk-v2` policy | v2 FoR test, F5 | `docs/audit_evidence/v2_risk/risk_policy.json` |
| Out | **F5** = `bundle-v2`, manifest SHA-256 `64d7464e…8ba484` | **C→E**: API swap (Iheb, PR #207); **C→D**: Stage 13 (Khalil) | Drive `checkpoints/bundle/bundle-v2/`; `docs/audit_evidence/v2_bundle/` |
| Out | Per-clip v2 test scores (3 seeds) | Stage 14 third model set (Malak, D48 (8)) | see [stage11-for-test.md §9.2](stage11-for-test.md#92-inputs--outputs) |

DEEP-VOICE is not an input. The FoR test split is read only in the one v2 `stage11_test` run (§9 of
the Stage 11 brief); val-B only in risk-v2.

## 3. How it works, step by step

```mermaid
flowchart LR
  D["D48–D50, D56, D61<br/>approved before training"] --> V1["V1 augmentation,<br/>corpora, set S"]
  V1 --> V2["V2 three candidates,<br/>batch sizes, resume"]
  V2 --> V3["V3 seed 0 each, M on S<br/>→ crnn; seeds 1–2 → seed 1"]
  V3 --> V4["V4 risk-v2 (val-B)<br/>→ v2 FoR test once"]
  V4 --> V5["V5 F5 built, verified,<br/>handed over (1 Dec)"]
```

1. **Rules before results.** D48–D50 were approved on 10 Nov (PR #111), and D56 (RawBoost algorithm
   1, codec sampling 1/7 each, PR #116) on the same day, both before the v1 FoR test claim (D48 (6)
   ordering gate). D61 (AASIST port details, one logit and BCE for every candidate, clean-train
   statistics) was approved on 13 Nov (PR #127), before any v2 training.
2. **V1, augmentation (Malak).** Module with a strict config: probability 0.8, one family drawn
   uniformly, the same draw for REAL and FAKE, train split only (PR #126, Entry 169;
   [augmentation.md](../augmentation.md)). Corpus and tool pins (PR #131, Entry 180): MUSAN noise
   930 files → 465 training / 465 selection; RIRS 60,325 → 30,162 / 30,163; FFmpeg
   `6.1.1-3ubuntu5`; the S recipe has 6,650 rows. **D64** (PR #140, Entry 205): the recipe had been
   generated with Colab's SciPy 1.16.3 instead of the pinned 1.18.1, so it was regenerated on the
   training runtime; only the 1,330 reverberation hashes changed, and S had not been used yet.
3. **V2, candidates and tooling (Donia).** Models and the v2 checkpoint (PR #127, Entry 170;
   [v2_candidates.md](../v2_candidates.md)); AASIST ported from `clovaai/aasist` `a04c986` with
   credit and licence. Training code (PR #129, Entry 172), batch sizes from a T4 benchmark written
   before training, 256 / 256 / 32 (PR #130, Entry 173), per-epoch resume (PR #137, Entry 184),
   F5 loader dispatch on `architecture` (PR #138, Entry 186), search CLI, rehearsal and notebook 08
   (PR #156, Entry 208). The raw train cache has 0 all-zero clips, so decision D62 was not needed
   (Entry 208).
4. **Inputs on the training runtime** (notebook 08, Sun 22 Nov, Entries 215 and 240): S built and
   all 6,650 waveforms matched to the D64 recipe; resource cache 465 noise / 30,162 RIR entries.
5. **Rehearsal** (Khalil's account, Mon 23 Nov, Entry 240): clean-transform, determinism and
   forced-resume checks passed; worst-case search time 29.5 h against the 95 h available, so
   `aasist` was **kept**, decided before any search result (cut line, Execution Plan v3.0 §7).
6. **V3 search** (Tue 24 – Sun 29 Nov, Entry 240): seed 0 per candidate, at most 30 epochs, early
   stopping on M (strictly lower, patience 5). The free Colab T4 stopped every few hours, so ten
   sessions rotated between the four members' own accounts, one at a time, resuming per epoch; each
   handed-over resume state was re-hashed. A request to use a second account of the same person was
   refused (Colab FAQ). At the end the reports were re-hashed after a Drive remount and again locally.
7. **Selection by code** (D49): lowest M wins (`crnn`, tie rule not needed); `crnn` seeds 1 and 2;
   bundle seed = median M = seed 1. Evidence committed byte for byte (PR #186).
8. **V4 risk-v2** (notebook 10, Tue 1 Dec, Entry 245): Protocol §6 unchanged (Platt with D44, EER
   threshold, widest band with ≤ 10% deferral) on clean val-B, bundle seed only (D45). The runner
   first reproduced M on CPU exactly and checked the val-B cache against the Stage 10 known answer.
   Run on Khalil's account because the GPU was refused to the other three that day (recorded as a
   departure from the plan). Evidence PR #192.
9. **V4 v2 FoR test:** one `stage11_test` claim at `534935f`, after risk-v2 and before F5 (Entry
   248); accepted after the D32 teach-back (Entry 254). Details: Stage 11 brief §9.
10. **V5 F5** (Entry 249): built with `python -m src.bundle.f5 build` from `main` at `c022bc8`
    (holding the v2 test evidence), 54/54 checks, the Drive copy downloaded and verified; D66
    approved (PR #195). Iheb and Khalil verified their own copies (Entry 250, PR #196).

## 4. Key decisions and why

- **D48** — v2 track, one joint DEEP-VOICE run, cut-off 4 Dec, deployment by rule: D35 allows one
  external pass, so v1 and v2 can only be compared on DEEP-VOICE if they are scored together; fixing
  the deployed model in advance stops the test from choosing it.
- **D49** — three pre-declared candidates, one seed each, selected on M over S: clean val-A was
  already at 0 for v1 (Entry 86), S rewards robustness to target-like audio, `cnn-aug` separates
  data from architecture.
- **D50 / D56** — on-the-fly augmentation, REAL and FAKE alike, disjoint from the Stage 14 grid
  (no white noise, no MP3 32/64/128, no plain low-pass); RawBoost algorithm 1 instead of 3, because
  3 starts from white noise and would overlap the held-out family.
- **D61** — AASIST from a pinned reference, but one logit, BCE, 30 epochs and no SWA as for every
  candidate: otherwise the comparison would mix losses and budgets.
- **D64** — re-freeze S under the declared environment rather than keep a second SciPy: evidence
  must match the runtime that trains.
- **D45 / Protocol §6** — risk policy for the bundle seed only, with the v1 method unchanged.
- **D66** — F5 = manifest hash `64d7464e…`: model, profile and policy frozen together before the
  external run; any change is a new bundle and a new decision.
- **D40, D58 (1)** — every training run in W&B (allow-listed keys only); Colab T4 runtime 2026.10
  only, because that runtime reproduces the cached feature bytes.

## 5. Evidence

Validation results unless stated. Sources under `docs/audit_evidence/` unless stated.

- [verified] Selection, seed 0, val-A EER (%) at each candidate's best epoch — `v2_search/search_report.json`:

  | Candidate | Clean | Noise 10 dB | Reverb | Opus 16 | Narrowband | **M** | Best epoch |
  |---|---|---|---|---|---|---|---|
  | `cnn-aug` | 0.30 | 7.91 | 4.55 | 0.45 | 1.34 | 2.91 | 30 / 30 |
  | **`crnn`** | 0.15 | 5.82 | 2.27 | 0.45 | 0.91 | **1.92** | 30 / 30 |
  | `aasist` | 0.45 | 2.58 | 15.82 | 2.84 | 0.61 | 4.46 | 29 / 30 |

  M is the plain mean of the five values (recomputed: equal). Trainable parameters: 97,761 /
  319,585 / 297,705 (`v2_candidates.md`).
- [verified] Selected `crnn`, `tie_rule_decided` false; seeds 0 / 1 / 2: M 1.920% / 2.000% /
  2.132%, best epochs 30 / 23 / 27 → bundle seed 1 — `v2_search/selection_report.json`.
- [verified] Augmentation mix, epoch 1 (all candidates, same seed): 2,522 of 12,404 clean (20.3%),
  1,925–2,018 per family (≈ 16%), as D50 asks (0.2 clean, 0.16 per family) — `search_report.json` history.
- [verified] Rehearsal: epoch ≈ 690 s (`cnn-aug`, `crnn`), 719 s (`aasist`); worst case 29.5 h vs
  95 h — `v2_search/rehearsal_report.json`, Entry 240.
- [verified] `risk-v2`: a 0.97792, b −0.70092, threshold on `p` 0.56916, half-width 0.42882 (band
  0.1403 to 0.9980), deferral 132 / 1,329 (9.93%) — `v2_risk/risk_policy.json`. Diagnostics
  (descriptive only): val-B EER 0.15%, not separable, forced binary 1 FP / 2 FN, uncertain
  6 bonafide and 126 spoof — `v2_risk/diagnostics_report.json`. M reproduced on CPU exactly
  (0.019995477159656255) — `v2_risk/run_report.json`, Entry 245.
- [verified] v2 FoR test (bundle seed, **test**, in-domain): EER 0.0015, 95% CI [0.0000, 0.0037];
  deferral 10.35%; no error on the 2,383 non-deferred clips — `stage11_v2_run/`, Stage 11 brief §9.5.
- [verified] F5 manifest `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484`,
  checkpoint `682c445a…a075e2` (= `crnn_seed1`), policy `acd9ed07…cf908`, 54 checks in
  `v2_bundle/f5_record.json`; Iheb and Khalil: `F5 verify OK` on their copies (Entry 250).

## 6. Limitations

- [verified] **Validation, chosen on the same split.** M comes from val-A copies, the data that
  picked the epoch and the model, so it is optimistic. It is not a test or external result.
- [verified] **Budget edge.** `cnn-aug` and `crnn` seed 0 reached their best M at epoch 30 of 30,
  `aasist` at 29. [hypothesis] All three may still have been improving; the 30-epoch cap is fixed by
  D49 and nothing changes because of it.
- [inference] **One seed per losing candidate.** The `crnn` seeds spread 1.92–2.13%, smaller than
  the gap to `cnn-aug` (2.91%) and `aasist` (4.46%), but the losers have no seed variation of their
  own. The ranking is one pre-declared run per candidate, not a tuned comparison.
- [verified] **The ranking depends on the equal weighting.** `aasist` is best on noise (2.58%) and
  narrowband (0.61%) but worst on reverberation (15.82%). D49 fixed equal weights before training;
  another weighting is not reported as a finding.
- [doc] **No v1–v2 comparison here.** v1 was never scored on S, and the v2 test run tests no
  hypothesis (option A, Entry 197). Whether augmentation and the temporal model help on other audio
  is H8 (Stage 13) and H9 (Stage 14).
- [verified] **Asymmetric deferral, as v1.** 126 of the 132 deferred val-B clips are spoof; on the
  test split FAKE_other is deferred twice as often as FAKE_mp3 (Stage 11 brief §9.6).
- [doc] **GPU determinism observed, not promised.** The rehearsal saw identical weights in two runs
  (D42 makes no claim); the search resumed across accounts relies on hashed resume states, not on
  bit-identical reruns.

## 7. Questions the professor may ask

1. **Q:** Why not select v2 on clean val-A, as v1 was?
   **A:** v1 already had val-A EER 0 for every seed (Entry 86); every candidate could tie at 0.
   M over S adds four degraded copies, which separate the candidates and reward robustness (D49).
2. **Q:** Why is white noise left out of training?
   **A:** So Stage 14 can test a family the model never saw (H9). RawBoost algorithm 3 was replaced
   by algorithm 1 for the same reason: it starts from white noise (D56).
3. **Q:** What is `cnn-aug` for, if it was never going to be deployed?
   **A:** It is the v1 network with only the training data changed, so `crnn` vs `cnn-aug` shows
   the effect of the architecture under the same augmentation (D49). On S, `crnn` was lower
   (1.92% vs 2.91%), one seed each.
4. **Q:** AASIST is a published spoofing model; why did it come last? Is the port wrong?
   **A:** The port matched the reference output exactly (max difference 0, Entry 240). D61 changed
   the output to one logit with BCE, the input to 2 s and the budget to 30 epochs, and it was not
   tuned (one pre-declared configuration). Its weak point was reverberation (15.82%). Why is not
   tested.
5. **Q:** Why seed 1 and not the best seed?
   **A:** The bundle seed is the median-M seed (D11, D49), a typical model, not the luckiest one.
6. **Q:** If v2 does worse than v1 on DEEP-VOICE, will you deploy v1?
   **A:** No. D48 (5) fixed v2 as the deployed model once F5 was verified, whatever the test or
   external results; v1 stays the reference. Otherwise the external set would be choosing the model.
7. **Q:** The search ran on four people's accounts; is it reproducible?
   **A:** Every run is bound to one commit and hashed inputs; each resume state was re-hashed at
   hand-over; the reports were re-hashed after a Drive remount and locally (Entry 240). Each person
   used only their own account (Colab FAQ).
8. **Q:** D64 changed the selection set after it was frozen. Does that affect the result?
   **A:** It changed only the 1,330 reverberation waveform hashes (SciPy 1.16.3 → 1.18.1), before S
   was used by any training or selection; sources, seeds and parameters were identical (Entry 205).

## 8. How to verify or re-run it

Tests (synthetic, no data): `python -m pytest -q tests/models tests/training tests/tuning tests/bundle`.
Check the committed evidence and recompute the selection (prints `True` on every line):

```python
import hashlib, json, statistics
from pathlib import Path
e = Path("docs/audit_evidence"); h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
rec = json.loads((e / "v2_bundle/f5_record.json").read_bytes())
reg = "docs/audit_evidence/run_registry.jsonl"  # append-only: F5 saw its first 4 lines (later claims follow)
for p, want in rec["evidence_sha256"].items():
    got = hashlib.sha256(b"".join(Path(p).read_bytes().splitlines(keepends=True)[:4])).hexdigest() if p == reg else h(p)
    print(p, got == want)
print("54 checks ok", len(rec["checks"]) == 54 and all(c["ok"] for c in rec["checks"]))
print("manifest", h(e / "v2_bundle/bundle_manifest.json") == rec["manifest_sha256"])
rows = json.loads((e / "v2_search/search_report.json").read_bytes())["rows"]
sel = json.loads((e / "v2_search/selection_report.json").read_bytes())
print("winner", min(rows, key=lambda r: r["best_selection_m"])["candidate"] == sel["selected"] == "crnn")
m = {int(k): v["best_selection_m"] for k, v in sel["seeds"].items()}
print("bundle seed", [k for k in m if m[k] == statistics.median(m.values())] == [sel["bundle_seed"]] == [1])
```

Nothing here is re-run: the search, risk-v2, the test run and F5 were each run once. F5 can be
checked on a downloaded copy with `python -m src.bundle.f5 verify --bundle <copy>/bundle-v2 --record
docs/audit_evidence/v2_bundle/f5_record.json` (expected: `manifest_sha256: 64d7464e…8ba484`, `F5 verify OK`).
