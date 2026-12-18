"""
Agente 5 — Patch SEO (Tirion headless)
Rol: Corrige problemas de accesibilidad y SEO en archivos HTML/MD/JS.
Entrada: task_spec.json del Triage SEO
Salida: patch_result.json
Stack: Tirion (Sonar) - modo headless o MCP
"""

import json
from datetime import datetime, timezone
from pathlib import Path


TASK_SPEC_PATH = Path("state/task_spec_seo.json")
PATCH_RESULT_PATH = Path("state/patch_result_seo.json")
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


def apply_seo_patch(task_spec: dict) -> dict:
    """
    Aplica correcciones de SEO usando Tirion en modo headless.
    Placeholder: integrar con Tirion CLI / MCP.
    """
    return {
        "run_id": task_spec["run_id"],
        "task_id": task_spec["task_id"],
        "status": "patched",
        "commit_sha": "placeholder-seo-sha",
        "lines_changed": 0,
        "tests_passed": True,
        "seo_issues_fixed": 1,
        "summary": "Corrección SEO aplicada (placeholder - integrar con Tirion)",
        "error": None,
    }


def main() -> None:
    checkpoint = load_checkpoint()

    if "patch_seo" in checkpoint.get("completed_steps", []):
        print("[patch_seo] Paso ya completado, saltando.")
        return

    if not TASK_SPEC_PATH.exists():
        print("[patch_seo] No se encontró task_spec_seo.json. Ejecutar triage_seo primero.")
        return

    task_spec = load_task_spec()
    result = apply_seo_patch(task_spec)

    PATCH_RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(PATCH_RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    checkpoint["completed_steps"].append("patch_seo")
    save_checkpoint(checkpoint)

    print(f"[patch_seo] Parche SEO generado: {task_spec['task_id']} -> state/patch_result_seo.json")


if __name__ == "__main__":
    main()
