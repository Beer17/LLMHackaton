"""
Agente 1 — Triage de Seguridad/SEO (Omega Rol: Planner, Receta 45).
Rol: Lee issues, fallos de CI o tareas pendientes, decide cuáles son
seguros para automatizar y hace handoff al agente correcto (patch_worker o reporter).
Omega supervisa este paso antes de tocar cualquier código.
"""

import os
from pathlib import Path

try:
    from .common import load_checkpoint as shared_load_checkpoint
    from .common import save_checkpoint as shared_save_checkpoint
    from .common import utc_now_iso, write_json
except ImportError:
    from common import load_checkpoint as shared_load_checkpoint
    from common import save_checkpoint as shared_save_checkpoint
    from common import utc_now_iso, write_json

CHECKPOINT_PATH = Path("state/checkpoint.json")
TASK_SPEC_PATH = Path("state/task_spec.json")
TASK_SPEC_SEO_PATH = Path("state/task_spec_seo.json")


def load_checkpoint() -> dict:
    checkpoint = shared_load_checkpoint(CHECKPOINT_PATH)
    if checkpoint:
        return checkpoint
    return {
        "run_id": f"ns-{utc_now_iso()[:10]}-01",
        "completed_steps": [],
        "pending_steps": ["triage", "patch_worker", "verifier", "reporter"],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": utc_now_iso(),
    }


def save_checkpoint(checkpoint: dict) -> None:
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


def main() -> None:
    checkpoint = load_checkpoint()

    if "triage" in checkpoint.get("completed_steps", []):
        print("[triage] Paso ya completado, saltando.")
        return

    # Omega decide qué tipo de triage ejecutar según el contexto
    security_tasks = scan_security_targets()
    seo_tasks = audit_seo_targets()

    if security_tasks:
        task = security_tasks[0]  # Tarea de mayor prioridad
        task_spec = generate_task_spec(task, checkpoint["run_id"])
        write_json(TASK_SPEC_PATH, task_spec)
        print(f"[triage] Tarea de seguridad generada: {task['task_id']} -> state/task_spec.json")
    elif seo_tasks:
        task = seo_tasks[0]
        task_spec = generate_task_spec(task, checkpoint["run_id"])
        write_json(TASK_SPEC_SEO_PATH, task_spec)
        print(f"[triage] Tarea de SEO generada: {task['task_id']} -> state/task_spec_seo.json")
    else:
        print("[triage] No se encontraron tareas esta noche.")
        checkpoint["completed_steps"].append("triage")
        save_checkpoint(checkpoint)
        return

    checkpoint["completed_steps"].append("triage")
    checkpoint["active_task_id"] = task["task_id"]
    save_checkpoint(checkpoint)


if __name__ == "__main__":
    main()
