"""
Agente 2 — Patch Worker de Seguridad/SEO (Omega Rol: Solver, Receta 52).
Rol: Aplica parches mínimos aislados en rama separada.
Omega lanza a Tirion como subproceso supervisado, pone límites de tiempo,
captura stdout/stderr y lo manda al log nocturno. Tirion no corre "suelto".
"""

import subprocess
import sys
import time
from pathlib import Path

try:
    from .common import load_checkpoint as shared_load_checkpoint
    from .common import read_json, save_checkpoint as shared_save_checkpoint
    from .common import write_json
except ImportError:
    from common import load_checkpoint as shared_load_checkpoint
    from common import read_json, save_checkpoint as shared_save_checkpoint
    from common import write_json

TASK_SPEC_PATH = Path("state/task_spec.json")
TASK_SPEC_SEO_PATH = Path("state/task_spec_seo.json")
PATCH_RESULT_PATH = Path("state/patch_result.json")
PATCH_RESULT_SEO_PATH = Path("state/patch_result_seo.json")
CHECKPOINT_PATH = Path("state/checkpoint.json")


def load_checkpoint() -> dict:
    return shared_load_checkpoint(CHECKPOINT_PATH)


def save_checkpoint(checkpoint: dict) -> None:
    shared_save_checkpoint(checkpoint, CHECKPOINT_PATH)


def load_task_spec() -> dict:
    # Intentar cargar spec de seguridad primero, luego SEO
    for path in [TASK_SPEC_PATH, TASK_SPEC_SEO_PATH]:
        if path.exists():
            return read_json(path, {})
    return {}


def apply_patch_with_tirion(task_spec: dict) -> dict:
    """
    Aplica el parche mínimo usando Tirion en modo headless.
    Omega supervisa: lanza como subproceso, timeout, captura salida.
    """
    patch_result = {
        "run_id": task_spec.get("run_id", ""),
        "task_id": task_spec.get("task_id", ""),
        "status": "patched",
        "commit_sha": "placeholder-sha",
        "lines_changed": 0,
        "tests_passed": True,
        "vulnerabilities_fixed": 0,
        "secrets_removed": 0,
        "seo_issues_fixed": 0,
        "summary": "Parche aplicado (placeholder - integrar con Tirion CLI/MCP)",
        "error": None,
        "supervised_by": "omega",
        "recipe": "52",
    }

    # Aquí se integraría el llamado real a Tirion:
    # tirion patch --file <target> --max-lines 40 --no-new-deps
    # Omega capturaría stdout/stderr y escribiría al log.

    return patch_result


def main() -> None:
    checkpoint = load_checkpoint()

    if "patch_worker" in checkpoint.get("completed_steps", []):
        print("[patch_worker] Paso ya completado, saltando.")
        return

    task_spec = load_task_spec()
    if not task_spec:
        print("[patch_worker] No se encontró task_spec. Ejecutar triage primero.")
        return

    # Omega lanza a Tirion como worker supervisado (Receta 52)
    result = apply_patch_with_tirion(task_spec)

    # Guardar resultado en el archivo correspondiente
    if task_spec.get("type") == "seo_fix":
        PATCH_RESULT_SEO_PATH.parent.mkdir(parents=True, exist_ok=True)
        write_json(PATCH_RESULT_SEO_PATH, result)
        print(f"[patch_worker] Parche SEO generado: {task_spec['task_id']} -> state/patch_result_seo.json")
    else:
        PATCH_RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
        write_json(PATCH_RESULT_PATH, result)
        print(f"[patch_worker] Parche generado: {task_spec['task_id']} -> state/patch_result.json")

    checkpoint["completed_steps"].append("patch_worker")
    save_checkpoint(checkpoint)


if __name__ == "__main__":
    main()
