import sys
from pathlib import Path

from surveil_deploy.steps import s07_deploy_function


def test_pip_install_uses_the_cli_interpreter_not_path_lookup():
    # Regression test: step 7 used to call bare "pip", which only resolves when
    # the venv is activated. Running `.venv/bin/surveil-deploy deploy` directly
    # (as CLAUDE.md documents) failed with "No such file or directory: 'pip'".
    command = s07_deploy_function._pip_install_command(Path("/fn"), Path("/fn/pkgs"))

    assert command[:4] == [sys.executable, "-m", "pip", "install"]
    assert "--target" in command and "/fn/pkgs" in command


def test_blobs_extension_key_read_is_retried_until_the_host_creates_it(monkeypatch):
    # Regression test: right after `az functionapp restart` the host has not
    # indexed AnalyzeFrame yet, so `keys list` has no "blobs_extension" system
    # key. Step 7 read it once and failed with KeyError: 'blobs_extension'.
    responses = iter([
        {"systemKeys": {}},
        {"systemKeys": {}},
        {"systemKeys": {"blobs_extension": "the-key"}},
    ])
    monkeypatch.setattr(s07_deploy_function, "run_json", lambda *a, **k: next(responses))
    sleeps = []
    monkeypatch.setattr(s07_deploy_function.time, "sleep", sleeps.append)

    key = s07_deploy_function._blobs_extension_key("func-x", "rg-x")

    assert key == "the-key"
    assert len(sleeps) == 2
