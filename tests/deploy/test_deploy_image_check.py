"""deploy/image_check.py builds the BundleAnalyzer the way the API does (D63): every required argument, with
max_duration_s from the config the API reads (load_api_config), never a literal. No torch: the class is stubbed and
its real signature checked with inspect.signature(...).bind."""
from __future__ import annotations

import importlib.util
import inspect
import re
from pathlib import Path

import pytest
import yaml

import api.bundle_analyzer
from api.bundle_analyzer import BundleAnalyzer
from api.config import DEFAULT_PATH, ENV_VAR

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "deploy" / "image_check.py"


@pytest.fixture
def image_check():
    """The script as a module; importing it does not run the check (it runs only as __main__)."""
    spec = importlib.util.spec_from_file_location("image_check_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_script_runs_main_only_as_main():
    assert re.search(r'^if __name__ == "__main__":.*\n    main\(\)\n\Z', SCRIPT.read_text(encoding="utf-8"), re.M)


def test_the_analyzer_call_binds_to_the_real_signature_with_the_config_duration(image_check, tmp_path, monkeypatch):
    cfg = yaml.safe_load(DEFAULT_PATH.read_text(encoding="utf-8"))
    cfg["max_duration_s"] = 61  # not 60: proves the value comes from the config, not a literal
    (tmp_path / "api.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    monkeypatch.setenv(ENV_VAR, str(tmp_path / "api.yaml"))
    calls = []

    class Stub:
        def __init__(self, *args, **kwargs):
            calls.append((args, kwargs))

    monkeypatch.setattr(api.bundle_analyzer, "BundleAnalyzer", Stub)
    image_check.analyzer_for(tmp_path / "bundle", "f" * 64)
    ((args, kwargs),) = calls
    bound = inspect.signature(BundleAnalyzer.__init__).bind(None, *args, **kwargs)  # TypeError if one is missing
    assert bound.arguments["max_duration_s"] == 61
    assert bound.arguments["bundle_dir"] == str(tmp_path / "bundle")


def test_the_old_call_would_have_been_caught():
    with pytest.raises(TypeError, match="max_duration_s"):
        inspect.signature(BundleAnalyzer.__init__).bind(None, "/b", "f" * 64)


def test_the_script_builds_the_analyzer_in_one_place(image_check):
    source = SCRIPT.read_text(encoding="utf-8")
    assert source.count("BundleAnalyzer(") == 1
    assert "max_duration_s=load_api_config().max_duration_s" in source
