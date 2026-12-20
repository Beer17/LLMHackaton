"""Fixtures compartidos para la suite de tests."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture()
def project_paths(tmp_path, monkeypatch):
    """Aísla state/, runs/ y los archivos generados en un tmp_path."""
    state_dir = tmp_path / "state"
    runs_dir = tmp_path / "runs"
    agents_dir = tmp_path / "agents"
    state_dir.mkdir()
    runs_dir.mkdir()
    agents_dir.mkdir()

    paths = SimpleNamespace(
        root=tmp_path,
        state_dir=state_dir,
        runs_dir=runs_dir,
        agents_dir=agents_dir,
        checkpoint=state_dir / "checkpoint.json",
        log=runs_dir / "night-shift.log",
        task_spec=state_dir / "task_spec.json",
        task_spec_seo=state_dir / "task_spec_seo.json",
        patch_result=state_dir / "patch_result.json",
        patch_result_seo=state_dir / "patch_result_seo.json",
        gate_result=state_dir / "gate_result.json",
        gate_result_seo=state_dir / "gate_result_seo.json",
        custom_tasks=state_dir / "custom_tasks.json",
        integrations=state_dir / "integrations.json",
    )

    from agents import patch_worker, reporter, triage, verifier

    monkeypatch.setattr(triage, "CHECKPOINT_PATH", paths.checkpoint)
    monkeypatch.setattr(triage, "TASK_SPEC_PATH", paths.task_spec)
    monkeypatch.setattr(triage, "TASK_SPEC_SEO_PATH", paths.task_spec_seo)

    monkeypatch.setattr(patch_worker, "CHECKPOINT_PATH", paths.checkpoint)
    monkeypatch.setattr(patch_worker, "TASK_SPEC_PATH", paths.task_spec)
    monkeypatch.setattr(patch_worker, "TASK_SPEC_SEO_PATH", paths.task_spec_seo)
    monkeypatch.setattr(patch_worker, "PATCH_RESULT_PATH", paths.patch_result)
    monkeypatch.setattr(patch_worker, "PATCH_RESULT_SEO_PATH", paths.patch_result_seo)

    monkeypatch.setattr(verifier, "CHECKPOINT_PATH", paths.checkpoint)
    monkeypatch.setattr(verifier, "PATCH_RESULT_PATH", paths.patch_result)
    monkeypatch.setattr(verifier, "PATCH_RESULT_SEO_PATH", paths.patch_result_seo)
    monkeypatch.setattr(verifier, "GATE_RESULT_PATH", paths.gate_result)
    monkeypatch.setattr(verifier, "GATE_RESULT_SEO_PATH", paths.gate_result_seo)

    monkeypatch.setattr(reporter, "CHECKPOINT_PATH", paths.checkpoint)
    monkeypatch.setattr(reporter, "LOG_PATH", paths.log)
    monkeypatch.setattr(reporter, "REPORT_DIR", paths.runs_dir)

    import orchestrator

    monkeypatch.setattr(orchestrator, "CHECKPOINT_PATH", paths.checkpoint)
    monkeypatch.setattr(orchestrator, "LOG_PATH", paths.log)
    monkeypatch.setattr(orchestrator, "AGENTS_DIR", paths.agents_dir)

    import app as web_app

    monkeypatch.setattr(web_app, "CHECKPOINT_PATH", paths.checkpoint)
    monkeypatch.setattr(web_app, "LOG_PATH", paths.log)
    monkeypatch.setattr(web_app, "REPORT_DIR", paths.runs_dir)
    monkeypatch.setattr(web_app, "CUSTOM_TASKS_PATH", paths.custom_tasks)
    monkeypatch.setattr(web_app, "INTEGRATIONS_PATH", paths.integrations)

    import scripts.pull_the_plug_test as pull_test
    import scripts.run_night_shift as night_shift

    monkeypatch.setattr(night_shift, "CHECKPOINT_PATH", paths.checkpoint)
    monkeypatch.setattr(night_shift, "LOG_PATH", paths.log)
    monkeypatch.setattr(night_shift, "AGENTS_DIR", paths.agents_dir)
    monkeypatch.setattr(pull_test, "CHECKPOINT_PATH", paths.checkpoint)
    monkeypatch.setattr(pull_test, "LOG_PATH", paths.log)

    return paths
