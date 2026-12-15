"""Synthetic metadata validation only; tests never read a speech corpus."""
import csv
from pathlib import Path
import pytest
from src.evaluation import for_cue_metadata as cues


def test_frozen_manifest_selects_only_train_and_test():
    rows = cues.verified_manifest(cues.REPO / 'data/manifests/for2sec_frozen_manifest.csv')
    assert len(rows) == 15062
    assert {r['split'] for r in rows} == {'train', 'test'}
    assert rows == sorted(rows, key=lambda r: r['path'])


def test_manifest_change_is_refused_before_audio(tmp_path):
    path = tmp_path / 'bad.csv'
    path.write_text('path,split\na.wav,test\n')
    with pytest.raises(ValueError, match='manifest hash'):
        cues.verified_manifest(path)


def test_config_change_is_refused(tmp_path):
    # Hash validation should precede loading a modified profile.
    from src.preprocessing.profile import PreprocessingError
    path = tmp_path / 'bad.yaml'
    path.write_text('schema_version: 99')
    with pytest.raises(ValueError, match='config hash'):
        cues.frozen_profile(path)


def test_frozen_profile_source_identity():
    profile, source = cues.frozen_profile(cues.REPO / 'configs/preprocessing.yaml')
    assert profile.fingerprint() == cues.PROFILE_FINGERPRINT
    assert len(source) == 64
