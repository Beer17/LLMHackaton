"""
Agente 1 — Triage de Seguridad (Omega)
Rol: Detecta y prioriza vulnerabilidades, secretos expuestos y CVEs en PRs, ramas y dependencias.
Entrada: PRs abiertos, ramas activas, dependencias, alertas de seguridad
Salida: task_spec.json
Stack: Omega (Future AGI)
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path


CHECKPOINT_PATH = Path("state/checkpoint.json")
TASK_SPEC_PATH = Path("state/task_spec.json")


def load_checkpoint() -> dict:
    if CHECKPOINT_PATH.exists():
        with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "run_id": f"ns-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-01",
        "completed_steps": [],
        "pending_steps": ["triage", "patch_worker", "verifier", "reporter"],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def save_checkpoint(checkpoint: dict) -> None:
    CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
    checkpoint["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(CHECKPOINT_PATH, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, indent=2, ensure_ascii=False)


def scan_security_targets() -> list[dict]:
    """
    Escanea PRs, ramas y dependencias en busca de vulnerabilidades.
    Retorna lista de tareas candidatas.
    """
    # Placeholder: implementar con Omega + GitHub API + dependency scanner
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


def generate_task_spec(task: dict, run_id: str) -> dict:
    return {
        "run_id": run_id,
        "task_id": task["task_id"],
        "type": task["tipo"],
        "severity": task["severidad"],
        "repo": os.getenv("GITHUB_REPOSITORY", "org/proyecto"),
        "branch": f"nightshift/secops/{task['task_id']}",
        "target_files": task["target_files"],
        "constraints": task["constraints"],
    }


def main() -> None:
    checkpoint = load_checkpoint()

    if "triage" in checkpoint.get("completed_steps", []):
        print("[triage_security] Paso ya completado, saltando.")
        return

    tasks = scan_security_targets()

    if not tasks:
        print("[triage_security] No se encontraron tareas de seguridad esta noche.")
        checkpoint["completed_steps"].append("triage")
        save_checkpoint(checkpoint)
        return

    task = tasks[0]  # Seleccionar tarea de mayor prioridad
    task_spec = generate_task_spec(task, checkpoint["run_id"])

    TASK_SPEC_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(TASK_SPEC_PATH, "w", encoding="utf-8") as f:
        json.dump(task_spec, f, indent=2, ensure_ascii=False)

    checkpoint["completed_steps"].append("triage")
    checkpoint["active_task_id"] = task["task_id"]
    save_checkpoint(checkpoint)

    print(f"[triage_security] Tarea generada: {task['task_id']} -> state/task_spec.json")


if __name__ == "__main__":
    main()
