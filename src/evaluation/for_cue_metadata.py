"""Frozen-F3 FoR cue metadata for H7/D43; no feature cache or inference."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.metadata
import inspect
import json
from pathlib import Path
import platform
import subprocess

F3_COMMIT = "6e1718547756ef04744ce0b3b1b73bb839920052"
CONFIG_SHA256 = "7bd35bfdcb9270dd55ea9e73449c7bf6c6a359a80335b2551c0c89dde77c8630"
PROFILE_FINGERPRINT = "5b4f5849a9bb63f9016dd79969ff5bfb9e37006acbff1e26bbfee4ee2bad68f2"
MANIFEST_SHA256 = "badfe948fb7b833357783dd18be00f6bb36253cf8699dc4c4beb4df2b07706f8"
REPO = Path(__file__).resolve().parents[2]
COLUMNS = ("path", "split", "label", "group", "silence_frac", "rms_dbfs")


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verified_manifest(path):
    if digest(path) != MANIFEST_SHA256:
        raise ValueError("frozen FoR manifest hash mismatch")
    with Path(path).open(encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r["split"] in ("train", "test")]
    rows.sort(key=lambda r: r["path"])
    if len(rows) != 15062 or sum(r["split"] == "train" for r in rows) != 12404:
        raise ValueError("FoR train/test membership count mismatch")
    return rows


def frozen_profile(config):
    from src.preprocessing.profile import load_profile
    from src.preprocessing import validation, waveform
    if digest(config) != CONFIG_SHA256:
        raise ValueError("F3 config hash mismatch")
    profile = load_profile(config)
    if profile.fingerprint() != PROFILE_FINGERPRINT:
        raise ValueError("F3 fingerprint mismatch")
    # Verify the exact executable waveform module and shortcut function against F3.
    # The profile parser was refactored later; config/fingerprint bind its values.
    original = subprocess.check_output(["git", "-C", str(REPO), "show",
                                       F3_COMMIT + ":src/preprocessing/waveform.py"])
    normalize = lambda b: b.replace(b"\r\n", b"\n")
    if normalize(Path(waveform.__file__).read_bytes()) != normalize(original):
        raise ValueError("waveform implementation differs from frozen F3")
    old = subprocess.check_output(["git", "-C", str(REPO), "show",
                                  F3_COMMIT + ":src/preprocessing/validation.py"], text=True)
    source = inspect.getsource(validation.shortcut_stats).strip()
    if source not in old:
        raise ValueError("shortcut_stats differs from frozen F3")
    return profile, hashlib.sha256(source.encode()).hexdigest()


def generate(root, manifest, config, out):
    """Read exactly the pinned FoR train/test rows, hash before decoding, export cues only."""
    from src.preprocessing.validation import read_verified_audio, shortcut_stats
    from src.preprocessing.waveform import preprocess_waveform
    import numpy as np
    import pandas as pd
    root, out = Path(root).resolve(), Path(out).resolve()
    if out.exists() or out.is_relative_to(REPO.resolve()):
        raise ValueError("metadata output must be new and outside Git")
    commit = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain"], text=True).strip():
        raise ValueError("metadata requires a clean committed checkout")
    rows = verified_manifest(manifest)
    profile, function_hash = frozen_profile(config)
    output = []
    for index, row in enumerate(rows, 1):
        audio, sr = read_verified_audio(root, pd.Series(row))
        prepared = preprocess_waveform(audio, sr, profile)
        cues = shortcut_stats(prepared.waveform, profile)
        if not np.isfinite([cues["silence_frac"], cues["rms_dbfs"]]).all():
            raise ValueError("nonfinite FoR cue")
        output.append({k: row[k] for k in COLUMNS[:4]} | {
            "silence_frac": repr(float(cues["silence_frac"])),
            "rms_dbfs": repr(float(cues["rms_dbfs"]))})
        if index % 1000 == 0:
            print(f"FoR F3 metadata: {index}/{len(rows)} verified", flush=True)
    out.mkdir(parents=True)
    table = out / "for_f3_cues.csv"
    with table.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    record = {"schema_version": 1, "dataset": "for", "splits": ["train", "test"],
              "rows": len(output), "train_rows": 12404, "test_rows": 2658,
              "manifest_sha256": digest(manifest), "config_sha256": digest(config),
              "profile_fingerprint": profile.fingerprint(), "f3_implementation_commit": F3_COMMIT,
              "shortcut_stats_source_sha256": function_hash, "generator_commit": commit,
              "csv_sha256": digest(table), "every_audio_hash_verified": True,
              "runtime": {"python": platform.python_version(), "platform": platform.platform(),
                          **{name: importlib.metadata.version(name) for name in
                             ("numpy", "pandas", "librosa", "soundfile", "scipy", "soxr", "numba", "llvmlite")}},
              "scope": "F3 waveform cues only; no model inference or persisted waveforms/features"}
    (out / "provenance.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (out / "SHA256SUMS.txt").write_text("".join(f"{digest(out / f)}  {f}\n" for f in
                                                ("for_f3_cues.csv", "provenance.json")), encoding="utf-8", newline="\n")
    print(json.dumps(record, indent=2), flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "manifest", "config", "out"):
        parser.add_argument("--" + key, required=True, type=Path)
    args = parser.parse_args()
    generate(args.root, args.manifest, args.config, args.out)


if __name__ == "__main__":
    main()
