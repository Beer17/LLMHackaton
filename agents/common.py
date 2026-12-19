"""Utilidades compartidas para los agentes NightShift-SecOps Guard."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CHECKPOINT_PATH = Path("state/checkpoint.json")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2, ensure_ascii=False)


def load_checkpoint(path: Path = CHECKPOINT_PATH) -> dict:
    value = read_json(path, {})
    return value if isinstance(value, dict) else {}


def save_checkpoint(checkpoint: dict, path: Path = CHECKPOINT_PATH) -> None:
    checkpoint["updated_at"] = utc_now_iso()
    write_json(path, checkpoint)


def read_text(path: Path, default: str = "") -> str:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as file:
        return file.read()


def append_log(path: Path, run_id: str, message: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = f"[{utc_timestamp()}] run_id={run_id} | {message}\n"
    with path.open("a", encoding="utf-8") as file:
        file.write(entry)
    return entry
