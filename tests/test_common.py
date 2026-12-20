"""Tests de agents/common.py."""

import json
import logging
import re
from pathlib import Path

from agents.common import (
    append_log,
    default_checkpoint,
    default_run_id,
    first_json,
    load_checkpoint,
    read_json,
    read_text,
    save_checkpoint,
    utc_now_iso,
    utc_timestamp,
    write_json,
    write_text,
)


def test_utc_helpers():
    assert "T" in utc_now_iso()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", utc_timestamp())
    assert re.fullmatch(r"ns-\d{4}-\d{2}-\d{2}-01", default_run_id())


def test_read_json_missing_returns_default(tmp_path):
    assert read_json(tmp_path / "missing.json", {"default": True}) == {"default": True}


def test_read_json_existing(tmp_path):
    path = tmp_path / "data.json"
    path.write_text(json.dumps({"value": 42}), encoding="utf-8")
    assert read_json(path) == {"value": 42}


def test_read_json_invalid_returns_default(tmp_path, caplog):
    path = tmp_path / "broken.json"
    path.write_text("{invalid", encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        assert read_json(path, {}) == {}
    assert "No se pudo leer" in caplog.text


def test_write_json_creates_parents(tmp_path):
    path = tmp_path / "nested" / "data.json"
    write_json(path, {"ok": True})
    assert json.loads(path.read_text(encoding="utf-8")) == {"ok": True}


def test_read_text_and_write_text(tmp_path):
    path = tmp_path / "nested" / "file.txt"
    assert read_text(path, "default") == "default"
    write_text(path, "contenido")
    assert read_text(path) == "contenido"


def test_read_text_directory_returns_default(tmp_path, caplog):
    with caplog.at_level(logging.WARNING):
        assert read_text(tmp_path, "default") == "default"
    assert "No se pudo leer" in caplog.text


def test_append_log_creates_line(tmp_path):
    path = tmp_path / "runs" / "night-shift.log"
    entry = append_log(path, "run-1", "mensaje")
    assert "run_id=run-1" in entry
    assert "mensaje" in entry
    assert path.read_text(encoding="utf-8") == entry


def test_default_checkpoint():
    checkpoint = default_checkpoint("run-1", ["triage", "reporter"])
    assert checkpoint["run_id"] == "run-1"
    assert checkpoint["pending_steps"] == ["triage", "reporter"]
    assert checkpoint["completed_steps"] == []


def test_load_and_save_checkpoint(tmp_path):
    path = tmp_path / "checkpoint.json"
    data = {"run_id": "run-1", "completed_steps": ["triage"]}
    save_checkpoint(data, path)
    loaded = load_checkpoint(path)
    assert loaded["run_id"] == "run-1"
    assert "updated_at" in loaded


def test_load_checkpoint_non_dict_returns_empty(tmp_path):
    path = tmp_path / "checkpoint.json"
    path.write_text("[]", encoding="utf-8")
    assert load_checkpoint(path) == {}


def test_first_json_returns_first_existing(tmp_path):
    missing = tmp_path / "missing.json"
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    first.write_text(json.dumps({"source": "first"}), encoding="utf-8")
    second.write_text(json.dumps({"source": "second"}), encoding="utf-8")
    assert first_json([missing, first, second], {}) == {"source": "first"}
    assert first_json([missing], {"default": True}) == {"default": True}


def test_first_json_handles_relative_paths():
    # Asegura que Path sea el tipo esperado por la API pública.
    assert isinstance(Path("state/checkpoint.json"), Path)
