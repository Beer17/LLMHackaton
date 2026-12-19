"""
Agente 4 — Triage SEO (Omega)
Rol: Audita meta tags, encabezados, alt texts, ARIA y semántica web en archivos HTML/MD/JS.
Entrada: Cambios del día anterior, archivos modificados, rutas del sitio
Salida: task_spec.json con tipo seo_fix
Stack: Omega (Future AGI)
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
TASK_SPEC_PATH = Path("state/task_spec_seo.json")


def load_checkpoint() -> dict:
    checkpoint = shared_load_checkpoint(CHECKPOINT_PATH)
    if checkpoint:
        return checkpoint
    return {
        "run_id": f"ns-seo-{utc_now_iso()[:10]}-01",
        "completed_steps": [],
        "pending_steps": ["triage_seo", "patch_seo", "reporter"],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": utc_now_iso(),
    }


def save_checkpoint(checkpoint: dict) -> None:
    shared_save_checkpoint(checkpoint, CHECKPOINT_PATH)


def audit_seo_targets() -> list[dict]:
    """
    Audita archivos HTML/MD/JS en busca de problemas de SEO y accesibilidad.
    Placeholder: integrar con linters de SEO (axe, lighthouse, etc.)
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
        "type": task["tipo"],
        "repo": os.getenv("GITHUB_REPOSITORY", "org/proyecto"),
        "branch": f"nightshift/seo/{task['task_id']}",
        "target_files": task["target_files"],
        "constraints": task["constraints"],
    }


def main() -> None:
    checkpoint = load_checkpoint()

    if "triage_seo" in checkpoint.get("completed_steps", []):
        print("[triage_seo] Paso ya completado, saltando.")
        return

    tasks = audit_seo_targets()

    if not tasks:
        print("[triage_seo] No se encontraron tareas de SEO esta noche.")
        checkpoint["completed_steps"].append("triage_seo")
        save_checkpoint(checkpoint)
        return

    task = tasks[0]
    task_spec = generate_task_spec(task, checkpoint["run_id"])

    write_json(TASK_SPEC_PATH, task_spec)

    checkpoint["completed_steps"].append("triage_seo")
    checkpoint["active_task_id"] = task["task_id"]
    save_checkpoint(checkpoint)

    print(f"[triage_seo] Tarea generada: {task['task_id']} -> state/task_spec_seo.json")


if __name__ == "__main__":
    main()
