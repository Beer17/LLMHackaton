"""Guardrails estructurales y de seguridad del repositorio."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SOURCE_FILES = [
    "orchestrator.py",
    "main.py",
    "app.py",
    "agents/common.py",
    "agents/runtime.py",
    "agents/triage.py",
    "agents/patch_worker.py",
    "agents/verifier.py",
    "agents/reporter.py",
    "scripts/run_night_shift.py",
    "scripts/pull_the_plug_test.py",
    "scripts/supabase_connect.py",
]


def test_checkpoint_example_structure():
    checkpoint_path = ROOT / "state" / "checkpoint.example.json"
    assert checkpoint_path.exists()
    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    for key in (
        "run_id",
        "completed_steps",
        "pending_steps",
        "active_task_id",
        "retry_count",
        "updated_at",
    ):
        assert key in checkpoint
    assert isinstance(checkpoint["completed_steps"], list)
    assert isinstance(checkpoint["pending_steps"], list)
    assert isinstance(checkpoint["retry_count"], int)


def test_required_project_files_exist():
    for relative in (
        "agents/common.py",
        "agents/runtime.py",
        "agents/triage.py",
        "agents/patch_worker.py",
        "agents/verifier.py",
        "agents/reporter.py",
        "orchestrator.py",
        "main.py",
        "app.py",
        "requirements.txt",
        ".env.example",
        "sonar-project.properties",
        ".github/workflows/sonar.yml",
    ):
        assert (ROOT / relative).exists(), f"Falta {relative}"


def test_gitignore_ignores_secrets_and_generated_state():
    content = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in content
    assert "state/" in content or "state/*.json" in content
    assert "runs/" in content or "runs/*" in content
    assert "coverage.xml" in content


def test_sonar_properties_configuration():
    content = (ROOT / "sonar-project.properties").read_text(encoding="utf-8")
    assert "sonar.projectKey=Beer17_LLMHackaton" in content
    assert "sonar.organization=Beer17" in content
    assert "sonar.python.coverage.reportPaths=coverage.xml" in content
    for excluded in (
        ".venv",
        "node_modules",
        "runs",
        "state",
        "__pycache__",
    ):
        assert excluded in content


def test_sonar_workflow_validates_authenticated_project():
    content = (ROOT / ".github" / "workflows" / "sonar.yml").read_text(
        encoding="utf-8"
    )
    assert "SONAR_PROJECT_KEY" in content
    assert "SONAR_ORGANIZATION" in content
    assert "api/projects/search" in content
    assert "sonar.qualitygate.wait=true" in content


def test_no_hardcoded_secrets_in_sources():
    secret_patterns = (
        re.compile(r"sk-[A-Za-z0-9]{10,}"),
        re.compile(r"ghp_[A-Za-z0-9]{10,}"),
        re.compile(r"sb_publishable_[A-Za-z0-9_-]{10,}"),
        re.compile(r"github_pat_[A-Za-z0-9_]{10,}"),
    )
    for relative in SOURCE_FILES:
        content = (ROOT / relative).read_text(encoding="utf-8")
        for pattern in secret_patterns:
            assert not pattern.search(content), f"Posible secreto en {relative}"


def test_no_shell_true_in_sources():
    for relative in SOURCE_FILES:
        content = (ROOT / relative).read_text(encoding="utf-8")
        assert "shell=True" not in content, f"shell=True en {relative}"


def test_no_bare_except_in_sources():
    for relative in SOURCE_FILES:
        lines = (ROOT / relative).read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            assert line.strip() != "except:", f"except: en {relative}:{number}"


def test_no_empty_except_blocks():
    for relative in SOURCE_FILES:
        lines = (ROOT / relative).read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            if line.strip().startswith("except") and line.strip().endswith(":"):
                next_line = lines[number] if number < len(lines) else ""
                assert next_line.strip() != "pass", (
                    f"except con pass en {relative}:{number}"
                )
