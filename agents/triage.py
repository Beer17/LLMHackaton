"""
Agente 1 — Triage de Seguridad/SEO (Omega Rol: Planner, Receta 45).
Rol: Lee issues, fallos de CI o tareas pendientes, decide cuáles son
seguros para automatizar y hace handoff al agente correcto (patch_worker o reporter).
Omega supervisa este paso antes de tocar cualquier código.
"""

import os
from pathlib import Path
from typing import Optional

try:
    from .common import default_checkpoint, default_run_id
    from .common import load_checkpoint as shared_load_checkpoint
    from .common import save_checkpoint as shared_save_checkpoint
    from .common import write_json
except ImportError:  # pragma: no cover - ejecución como script suelto
    from common import default_checkpoint, default_run_id  # type: ignore[no-redef]
    from common import load_checkpoint as shared_load_checkpoint  # type: ignore[no-redef]
    from common import save_checkpoint as shared_save_checkpoint  # type: ignore[no-redef]
    from common import write_json  # type: ignore[no-redef]

CHECKPOINT_PATH = Path("state/checkpoint.json")
TASK_SPEC_PATH = Path("state/task_spec.json")
TASK_SPEC_SEO_PATH = Path("state/task_spec_seo.json")
STEP_NAMES = ["triage", "patch_worker", "verifier", "reporter"]


def load_checkpoint() -> dict:
    """Carga el checkpoint o devuelve uno inicial si aún no existe."""
    checkpoint = shared_load_checkpoint(CHECKPOINT_PATH)
    if checkpoint:
        return checkpoint
    return default_checkpoint(default_run_id(), STEP_NAMES)


def save_checkpoint(checkpoint: dict) -> None:
    """Guarda el checkpoint compartido."""
    shared_save_checkpoint(checkpoint, CHECKPOINT_PATH)


def scan_security_targets() -> list[dict]:
    """
    Escanea PRs, ramas y dependencias en busca de vulnerabilidades.
    Retorna lista de tareas candidatas para el handoff.
    (Placeholder: integrar con Omega + GitHub API + dependency scanner)
    """
    return [
        {
            "task_id": "cve-example-001",
            "severidad": "high",
            "tipo": "vulnerability_patch",
            "target_files": ["src/auth/utils.py"],
            "constraints": {
                "max_lines_changed": 40,
                "allow_new_deps": False,
                "timeout_seconds": 300,
            },
        }
    ]


def audit_seo_targets() -> list[dict]:
    """
    Audita archivos HTML/MD/JS en busca de problemas de SEO y accesibilidad.
    Retorna lista de tareas candidatas para el handoff.
    (Placeholder: integrar con linters de SEO como axe, lighthouse)
    """
    return [
        {
            "task_id": "seo-meta-001",
            "tipo": "seo_fix",
            "target_files": ["index.html", "README.md"],
            "constraints": {
                "max_files": 10,
                "max_lines_changed": 40,
                "require_alt_text": True,
                "require_lang_attribute": True,
            },
        }
    ]


def generate_task_spec(task: dict, run_id: str) -> dict:
    """Construye el spec de tarea que consumirá el Patch Worker."""
    return {
        "run_id": run_id,
        "task_id": task["task_id"],
        "type": task.get("tipo", "security"),
        "severity": task.get("severidad", "medium"),
        "repo": os.getenv("GITHUB_REPOSITORY", "org/proyecto"),
        "branch": f"nightshift/secops/{task['task_id']}",
        "target_files": task["target_files"],
        "constraints": task["constraints"],
    }


def _select_task(
    security_tasks: list[dict], seo_tasks: list[dict]
) -> tuple[Optional[dict], Optional[Path], str]:
    """Elige la tarea de mayor prioridad y su archivo de salida."""
    if security_tasks:
        return security_tasks[0], TASK_SPEC_PATH, "seguridad"
    if seo_tasks:
        return seo_tasks[0], TASK_SPEC_SEO_PATH, "SEO"
    return None, None, ""


def main() -> None:
    checkpoint = load_checkpoint()

    if "triage" in checkpoint.get("completed_steps", []):
        print("[triage] Paso ya completado, saltando.")
        return

    task, output_path, task_kind = _select_task(
        scan_security_targets(), audit_seo_targets()
    )

    if task is None or output_path is None:
        print("[triage] No se encontraron tareas esta noche.")
        checkpoint["completed_steps"].append("triage")
        save_checkpoint(checkpoint)
        return

    task_spec = generate_task_spec(task, checkpoint["run_id"])
    write_json(output_path, task_spec)
    print(
        f"[triage] Tarea de {task_kind} generada: "
        f"{task['task_id']} -> {output_path}"
    )

    checkpoint["completed_steps"].append("triage")
    checkpoint["active_task_id"] = task["task_id"]
    save_checkpoint(checkpoint)


if __name__ == "__main__":  # pragma: no cover
    main()
