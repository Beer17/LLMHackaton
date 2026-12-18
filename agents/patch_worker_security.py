"""
Agente 2 — Patch Worker de Seguridad (Tirion headless)
Rol: Aplica parches mínimos aislados en rama separada para cerrar vulnerabilidades o eliminar secretos.
Entrada: task_spec.json del Triage de Seguridad
Salida: patch_result.json
Stack: Tirion (Sonar) - modo headless o MCP
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path


TASK_SPEC_PATH = Path("state/task_spec.json")
PATCH_RESULT_PATH = Path("state/patch_result.json")
CHECKPOINT_PATH = Path("state/checkpoint.json")


def load_checkpoint() -> dict:
    if CHECKPOINT_PATH.exists():
        with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_checkpoint(checkpoint: dict) -> None:
    CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
    checkpoint["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(CHECKPOINT_PATH, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, indent=2, ensure_ascii=False)


def load_task_spec() -> dict:
    with open(TASK_SPEC_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def apply_patch(task_spec: dict) -> dict:
    """
    Aplica el parche mínimo usando Tirion en modo headless.
    Placeholder: integrar con Tirion CLI / MCP.
    """
    return {
        "run_id": task_spec["run_id"],
        "task_id": task_spec["task_id"],
        "status": "patched",
        "commit_sha": "placeholder-sha",
        "lines_changed": 0,
        "tests_passed": True,
        "vulnerabilities_fixed": 1,
        "secrets_removed": 0,
        "summary": "Parche aplicado (placeholder - integrar con Tirion)",
        "error": None,
    }


def main() -> None:
    checkpoint = load_checkpoint()

    if "patch_worker" in checkpoint.get("completed_steps", []):
        print("[patch_worker_security] Paso ya completado, saltando.")
        return

    if not TASK_SPEC_PATH.exists():
        print("[patch_worker_security] No se encontró task_spec.json. Ejecutar triage primero.")
        return

    task_spec = load_task_spec()
    result = apply_patch(task_spec)

    PATCH_RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(PATCH_RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    checkpoint["completed_steps"].append("patch_worker")
    save_checkpoint(checkpoint)

    print(f"[patch_worker_security] Parche generado: {task_spec['task_id']} -> state/patch_result.json")


if __name__ == "__main__":
    main()
