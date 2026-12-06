"""The real analyzer: a frozen ModelBundle behind the §8 seam (D48 (1), D59 (5), D60; docs/api_design.md §8).

Built once per pool worker by the start-up hook (api/pool.py); raising here refuses the start. Each worker
verifies the whole bundle with load_bundle_model, checks its manifest SHA-256 against the pinned value and runs
one warm-up, so a file, library or cache-folder problem stops the start instead of failing the first upload
(librosa loads numba, which needs a writable cache folder, only at its first use).

An upload is scored per window (D63, ADR 0016): decode with soundfile (float32); cut every complete,
non-overlapping 2 s window (src.preprocessing.windows, the bundle profile's duration; short tail dropped);
preprocess each window once with LoadedBundle.profile (never profile_path); keep it if D17 holds
(speech fraction >= 0.50); score each kept window as the research path does at batch 1 (log-Mel, apply_bin_stats,
one forward in eval mode under no_grad): src.tuning.risk_run.score_clips for cnn (F4) and
src.tuning.v2_risk_run.score_clips for crnn (F5); calibrate each kept logit once with the bundled policy's
calibration; then src.risk.aggregate labels every window and takes the file decision with three_way_decisions on
the unrounded mean p. RiskPolicy.decide() is never called on that path: it would calibrate p again. No kept window
raises NoSpeech (422 no_speech). tests/api/test_api_bundle_analyzer.py checks the logit against both references.

A live window (window_p, §4.9) takes the same per-window path (_kept_logit, shared with analyze()) on one window
of mono pcm_s16le, decoded as soundfile decodes an upload, and is calibrated once if kept, so a live session and
an upload of the same samples give the same p (D52 (5)).

The start check refuses a max_duration_s whose recordings could have more windows than D63 stores (30).

The API process imports this module to name the factory, so nothing heavy is imported at the top. The API process
may import src.risk (numpy only, shared with uploads for D52 (5)); torch, librosa, numba, safetensors and the rest
of src load in workers only.
"""
from __future__ import annotations

import math
from pathlib import Path

from api.analyzer import AnalysisOutcome, AnalyzerInfo, NoSpeech
from api.windows_schema import MAX_WINDOWS

# F4 (cnn, D60) and F5 (crnn, D66) share preprocessing-v1 and the log-Mel input, so one scoring path serves both;
# the pinned manifest SHA-256 decides which bundle is served.
SERVED_ARCHITECTURES = ("cnn", "crnn")
WARMUP_RATE = 44100   # not the profile's rate, so the warm-up also runs the resampler
WARMUP_SECONDS = 2


class BundleAnalyzer:
    def __init__(self, bundle_dir: str, expected_manifest_sha256: str, *, max_duration_s: int):
        import torch

        torch.set_num_threads(1)  # D53 (1)
        loaded = self._load(bundle_dir)
        actual = loaded.bundle.manifest_sha256
        if actual != expected_manifest_sha256:
            raise ValueError(f"bundle {bundle_dir}: manifest SHA-256 {actual} is not the pinned "
                             f"{expected_manifest_sha256}")
        if loaded.architecture not in SERVED_ARCHITECTURES:
            raise ValueError(f"bundle {bundle_dir}: architecture {loaded.architecture!r} is not served "
                             f"(only {SERVED_ARCHITECTURES!r})")
        self._model = loaded.model
        self._mean, self._std = loaded.mean, loaded.std
        self._profile = loaded.bundle.profile
        window_s = float(self._profile.waveform["duration_seconds"])
        if math.floor(max_duration_s / window_s) > MAX_WINDOWS:
            raise ValueError(f"max_duration_s {max_duration_s} allows {math.floor(max_duration_s / window_s)} windows "
                             f"of {window_s:g} s; D63 stores at most {MAX_WINDOWS}")
        self._policy = loaded.bundle.policy
        components = loaded.bundle.manifest.components
        self._versions = {"model_version": components["checkpoint"].version,
                          "profile_version": components["profile"].version,
                          "policy_version": components["policy"].version}
        self._manifest_sha256 = actual
        self._warm_up()

    def _load(self, bundle_dir: str):
        from src.bundle.model_loader import load_bundle_model

        return load_bundle_model(Path(bundle_dir))

    def _warm_up(self) -> None:
        import numpy as np

        try:
            self.logit(np.zeros(WARMUP_RATE * WARMUP_SECONDS, dtype=np.float32), WARMUP_RATE)
        except Exception as exc:
            raise RuntimeError(f"bundle warm-up failed: {type(exc).__name__}: {exc}") from exc

    def _prepare(self, waveform, sample_rate: int):
        """The frozen profile's waveform stage (WaveformResult: the 2 s model input and its speech fraction)."""
        from src.preprocessing.waveform import preprocess_waveform

        return preprocess_waveform(waveform, sample_rate, self._profile)

    def _score_prepared(self, prepared_waveform) -> float:
        """The raw score of one prepared 2 s waveform: score_clips at batch 1."""
        import torch
        from src.preprocessing.features import log_mel_spectrogram
        from src.training.normalization import apply_bin_stats

        features = log_mel_spectrogram(prepared_waveform, self._profile)[None]  # (1, 1, 64, 197)
        x = torch.from_numpy(apply_bin_stats(features, self._mean, self._std))
        self._model.eval()
        with torch.no_grad():
            score = self._model(x).cpu()
        return float(score.numpy().astype("float64")[0])

    def _kept_logit(self, samples, sample_rate: int) -> float | None:
        """One window's raw score, or None if the D17 speech filter drops it. Shared by analyze() (uploads) and
        window_p() (live), so both run the same per-window path (D52 (5))."""
        from src.preprocessing.windows import is_kept

        prepared = self._prepare(samples, sample_rate)
        if not is_kept(prepared.speech_fraction, self._profile):
            return None
        return self._score_prepared(prepared.waveform)

    def window_p(self, pcm: bytes, sample_rate: int) -> float | None:
        """One live window (mono pcm_s16le at sample_rate, exactly one window of samples): its calibrated p,
        calibrated once, or None if D17 drops it (§4.9). Decoded as soundfile decodes an upload (T-eq1)."""
        import numpy as np
        from api.live_protocol import pcm_s16le_to_float32
        from src.preprocessing.windows import window_samples

        samples = pcm_s16le_to_float32(pcm)
        expected = window_samples(sample_rate, self._profile)
        if samples.size != expected:
            raise ValueError(f"a live window holds {expected} samples at {sample_rate} Hz, got {samples.size}")
        logit = self._kept_logit(samples, sample_rate)
        if logit is None:
            return None
        calibrated = np.asarray(self._policy.calibration.transform(np.asarray([logit], dtype=np.float64)),
                                dtype=np.float64).reshape(-1)
        if calibrated.size != 1 or not np.all(np.isfinite(calibrated)):
            raise ValueError("calibration must return one finite probability per kept window")
        return float(calibrated[0])

    def logit(self, waveform, sample_rate: int) -> float:
        """The raw score of one decoded clip, preprocessed whole: score_clips at batch 1."""
        return self._score_prepared(self._prepare(waveform, sample_rate).waveform)

    def analyze(self, path: Path) -> AnalysisOutcome:
        import numpy as np
        import soundfile as sf
        from src.preprocessing.windows import complete_windows
        from src.risk.aggregate import file_decision, label_windows

        # As src.preprocessing.validation.read_verified_audio decodes the training and evaluation clips.
        waveform, sample_rate = sf.read(path, dtype="float32", always_2d=False)
        sample_rate = int(sample_rate)
        windows = complete_windows(waveform, sample_rate, self._profile)
        logits = [self._kept_logit(window.samples, sample_rate) for window in windows]  # None: dropped by D17
        kept_logits = [logit for logit in logits if logit is not None]
        if not kept_logits:
            raise NoSpeech()
        calibrated = np.asarray(self._policy.calibration.transform(np.asarray(kept_logits, dtype=np.float64)),
                                dtype=np.float64).reshape(-1)  # one calibration per kept window
        if calibrated.size != len(kept_logits) or not np.all(np.isfinite(calibrated)):
            raise ValueError("calibration must return one finite probability per kept window")
        values = iter(calibrated.tolist())
        p = [None if logit is None else next(values) for logit in logits]
        labels = label_windows(p, self._policy)
        decision = file_decision([value for value in p if value is not None], self._policy)
        policy = self._policy
        return AnalysisOutcome(
            prediction=decision.prediction, confidence=decision.confidence, risk_level=decision.risk_level,
            **self._versions, spoof_probability=decision.spoof_probability, threshold=float(policy.threshold),
            half_width=float(policy.half_width), target_deferral=float(policy.target_deferral),
            deferral_on_fit=float(policy.deferral_on_fit), n_spoof_fit=int(policy.n_spoof_fit),
            n_bonafide_fit=int(policy.n_bonafide_fit), bundle_manifest_sha256=self._manifest_sha256,
            windows=[{"index": w.index, "start_s": w.start_s, "end_s": w.end_s, "p": value, "label": label}
                     for w, value, label in zip(windows, p, labels)])

    def info(self) -> AnalyzerInfo:
        policy = self._policy
        return AnalyzerInfo(ready=True, deferral_on_fit=policy.deferral_on_fit,
                            bundle_manifest_sha256=self._manifest_sha256, mock=False, **self._versions,
                            threshold=float(policy.threshold), half_width=float(policy.half_width),
                            target_deferral=float(policy.target_deferral), n_spoof_fit=int(policy.n_spoof_fit),
                            n_bonafide_fit=int(policy.n_bonafide_fit))
