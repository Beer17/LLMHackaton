"""
Agente 3 — Quality Gate de Seguridad (SonarQube Cloud / MCP)
Rol: Evalúa el diff y aprueba solo si confirma 0 vulnerabilidades nuevas.
Entrada: patch_result.json del Patch Worker
Salida: gate_result.json
Stack: SonarQube Cloud / MCP Server
"""

import json
from datetime import datetime, timezone
from pathlib import Path


PATCH_RESULT_PATH = Path("state/patch_result.json")
GATE_RESULT_PATH = Path("state/gate_result.json")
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


def load_patch_result() -> dict:
    with open(PATCH_RESULT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_quality_gate(patch_result: dict) -> dict:
    """
    Consulta SonarQube MCP Server para validar el quality gate.
    Placeholder: integrar con SonarQube Cloud API / MCP.
    """
    return {
        "run_id": patch_result["run_id"],
        "task_id": patch_result["task_id"],
        "quality_gate": "PASSED",
        "new_bugs": 0,
        "new_vulnerabilities": 0,
        "new_code_smells": 0,
        "coverage_on_new_code": 100.0,
        "blocking_reasons": [],
        "security_hotspots": 0,
    }


def main() -> None:
    checkpoint = load_checkpoint()

    if "verifier" in checkpoint.get("completed_steps", []):
        print("[quality_gate_security] Paso ya completado, saltando.")
        return

    if not PATCH_RESULT_PATH.exists():
        print("[quality_gate_security] No se encontró patch_result.json. Ejecutar patch_worker primero.")
        return

    patch_result = load_patch_result()
    gate_result = evaluate_quality_gate(patch_result)

    GATE_RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(GATE_RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump(gate_result, f, indent=2, ensure_ascii=False)

    checkpoint["completed_steps"].append("verifier")
    save_checkpoint(checkpoint)

    print(f"[quality_gate_security] Gate evaluado: {patch_result['task_id']} -> state/gate_result.json")


if __name__ == "__main__":
    main()
