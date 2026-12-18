"""
Agente 4 — Triage SEO (Omega)
Rol: Audita meta tags, encabezados, alt texts, ARIA y semántica web en archivos HTML/MD/JS.
Entrada: Cambios del día anterior, archivos modificados, rutas del sitio
Salida: task_spec.json con tipo seo_fix
Stack: Omega (Future AGI)
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path


CHECKPOINT_PATH = Path("state/checkpoint.json")
TASK_SPEC_PATH = Path("state/task_spec_seo.json")


def load_checkpoint() -> dict:
    if CHECKPOINT_PATH.exists():
        with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "run_id": f"ns-seo-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-01",
        "completed_steps": [],
        "pending_steps": ["triage_seo", "patch_seo", "reporter"],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def save_checkpoint(checkpoint: dict) -> None:
    CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
    checkpoint["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(CHECKPOINT_PATH, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, indent=2, ensure_ascii=False)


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

    TASK_SPEC_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(TASK_SPEC_PATH, "w", encoding="utf-8") as f:
        json.dump(task_spec, f, indent=2, ensure_ascii=False)

    checkpoint["completed_steps"].append("triage_seo")
    checkpoint["active_task_id"] = task["task_id"]
    save_checkpoint(checkpoint)

    print(f"[triage_seo] Tarea generada: {task['task_id']} -> state/task_spec_seo.json")


if __name__ == "__main__":
    main()
