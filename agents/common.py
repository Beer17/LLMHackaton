"""Utilidades compartidas para los agentes NightShift-SecOps Guard."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

LOGGER = logging.getLogger(__name__)

CHECKPOINT_PATH = Path("state/checkpoint.json")


def utc_now_iso() -> str:
    """Devuelve la fecha/hora actual en UTC con formato ISO-8601."""
    return datetime.now(timezone.utc).isoformat()


def utc_timestamp() -> str:
    """Devuelve un timestamp UTC compacto para las líneas de log."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_run_id() -> str:
    """Genera el identificador de corrida por defecto (ns-YYYY-MM-DD-01)."""
    return f"ns-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-01"


def read_json(path: Path, default: Any = None) -> Any:
    """Lee un JSON y devuelve ``default`` si no existe o no es válido."""
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError) as error:
        LOGGER.warning("No se pudo leer %s: %s", path, error)
        return default


def write_json(path: Path, payload: Any) -> None:
    """Escribe ``payload`` como JSON, creando los directorios necesarios."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2, ensure_ascii=False)


def read_text(path: Path, default: str = "") -> str:
    """Lee un archivo de texto y devuelve ``default`` si no existe."""
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as file:
            return file.read()
    except OSError as error:
        LOGGER.warning("No se pudo leer %s: %s", path, error)
        return default


def write_text(path: Path, content: str) -> None:
    """Escribe texto en ``path``, creando los directorios necesarios."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        file.write(content)


def append_log(path: Path, run_id: str, message: str) -> str:
    """Agrega una entrada al log nocturno y devuelve la línea escrita."""
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = f"[{utc_timestamp()}] run_id={run_id} | {message}\n"
    with path.open("a", encoding="utf-8") as file:
        file.write(entry)
    return entry


def default_checkpoint(run_id: str, steps: Iterable[str]) -> dict:
    """Construye un checkpoint limpio para una corrida nueva."""
    return {
        "run_id": run_id,
        "completed_steps": [],
        "pending_steps": list(steps),
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": utc_now_iso(),
    }


def load_checkpoint(path: Path = CHECKPOINT_PATH) -> dict:
    """Carga el checkpoint y garantiza que el resultado sea un diccionario."""
    value = read_json(path, {})
    return value if isinstance(value, dict) else {}


def save_checkpoint(checkpoint: dict, path: Path = CHECKPOINT_PATH) -> None:
    """Guarda el checkpoint actualizando su marca de tiempo."""
    checkpoint["updated_at"] = utc_now_iso()
    write_json(path, checkpoint)


def first_json(paths: Iterable[Path], default: Any = None) -> Any:
    """Devuelve el contenido del primer archivo existente de ``paths``."""
    for path in paths:
        if path.exists():
            return read_json(path, default)
    return default
