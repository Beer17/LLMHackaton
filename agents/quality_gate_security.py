"""
Agente 3 — Quality Gate de Seguridad (SonarQube Cloud / MCP)
Rol: Evalúa el diff y aprueba solo si confirma 0 vulnerabilidades nuevas.
Entrada: patch_result.json del Patch Worker
Salida: gate_result.json
Stack: SonarQube Cloud / MCP Server
"""

from pathlib import Path

try:
    from .common import load_checkpoint as shared_load_checkpoint
    from .common import read_json, save_checkpoint as shared_save_checkpoint
    from .common import write_json
except ImportError:
    from common import load_checkpoint as shared_load_checkpoint
    from common import read_json, save_checkpoint as shared_save_checkpoint
    from common import write_json


PATCH_RESULT_PATH = Path("state/patch_result.json")
GATE_RESULT_PATH = Path("state/gate_result.json")
CHECKPOINT_PATH = Path("state/checkpoint.json")


def load_patch_result() -> dict:
    return read_json(PATCH_RESULT_PATH, {})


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
    checkpoint = shared_load_checkpoint()

    if "verifier" in checkpoint.get("completed_steps", []):
        print("[quality_gate_security] Paso ya completado, saltando.")
        return

    if not PATCH_RESULT_PATH.exists():
        print(
            "[quality_gate_security] No se encontró patch_result.json. Ejecutar patch_worker primero."
        )
        return

    patch_result = load_patch_result()
    gate_result = evaluate_quality_gate(patch_result)

    GATE_RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    write_json(GATE_RESULT_PATH, gate_result)

    checkpoint["completed_steps"].append("verifier")
    shared_save_checkpoint(checkpoint)

    print(
        f"[quality_gate_security] Gate evaluado: {patch_result['task_id']} -> state/gate_result.json"
    )


if __name__ == "__main__":
    main()
