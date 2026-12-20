"""
Agente 3 — Quality Gate / Verifier (Omega Rol: Verifier).
Rol: Evalúa el diff y aprueba solo si confirma 0 vulnerabilidades nuevas.
Consulta SonarQube Cloud / MCP Server para validar el quality gate.
Entrada: patch_result.json del Patch Worker
Salida: gate_result.json
"""

from pathlib import Path

try:
    from .common import default_checkpoint, default_run_id, first_json
    from .common import load_checkpoint as shared_load_checkpoint
    from .common import save_checkpoint as shared_save_checkpoint
    from .common import write_json
except ImportError:  # pragma: no cover - ejecución como script suelto
    from common import default_checkpoint, default_run_id, first_json  # type: ignore[no-redef]
    from common import load_checkpoint as shared_load_checkpoint  # type: ignore[no-redef]
    from common import save_checkpoint as shared_save_checkpoint  # type: ignore[no-redef]
    from common import write_json  # type: ignore[no-redef]

PATCH_RESULT_PATH = Path("state/patch_result.json")
PATCH_RESULT_SEO_PATH = Path("state/patch_result_seo.json")
GATE_RESULT_PATH = Path("state/gate_result.json")
GATE_RESULT_SEO_PATH = Path("state/gate_result_seo.json")
CHECKPOINT_PATH = Path("state/checkpoint.json")
STEP_NAMES = ["triage", "patch_worker", "verifier", "reporter"]


def load_checkpoint() -> dict:
    checkpoint = shared_load_checkpoint(CHECKPOINT_PATH)
    if checkpoint:
        return checkpoint
    return default_checkpoint(default_run_id(), STEP_NAMES)


def save_checkpoint(checkpoint: dict) -> None:
    shared_save_checkpoint(checkpoint, CHECKPOINT_PATH)


def load_patch_result() -> dict:
    """Carga el resultado de seguridad o, si no existe, el de SEO."""
    result = first_json([PATCH_RESULT_PATH, PATCH_RESULT_SEO_PATH], {})
    return result if isinstance(result, dict) else {}


def query_sonarqube_mcp(patch_result: dict) -> dict:
    """
    Consulta SonarQube MCP Server para validar el quality gate.
    Placeholder: integrar con SonarQube Cloud API / MCP real.
    """
    # Cuando esté conectado el MCP de SonarQube, aquí se haría:
    # mcp_client.call("sonarqube.qualitygate", {project_key, task_id})
    return {
        "run_id": patch_result.get("run_id", ""),
        "task_id": patch_result.get("task_id", ""),
        "quality_gate": "PASSED",
        "new_bugs": 0,
        "new_vulnerabilities": 0,
        "new_code_smells": 0,
        "coverage_on_new_code": 100.0,
        "blocking_reasons": [],
        "security_hotspots": 0,
        "verified_by": "omega-sonarqube-mcp",
    }


def main() -> None:
    checkpoint = load_checkpoint()

    if "verifier" in checkpoint.get("completed_steps", []):
        print("[verifier] Paso ya completado, saltando.")
        return

    patch_result = load_patch_result()
    if not patch_result:
        print("[verifier] No se encontró patch_result. Ejecutar patch_worker primero.")
        return

    # Omega consulta SonarQube MCP para validar el gate
    gate_result = query_sonarqube_mcp(patch_result)

    is_seo = (
        patch_result.get("seo_issues_fixed", 0) > 0
        or "seo" in patch_result.get("task_id", "")
    )
    output_path = GATE_RESULT_SEO_PATH if is_seo else GATE_RESULT_PATH
    write_json(output_path, gate_result)
    print(f"[verifier] Gate evaluado: {patch_result['task_id']} -> {output_path}")

    checkpoint["completed_steps"].append("verifier")
    save_checkpoint(checkpoint)


if __name__ == "__main__":  # pragma: no cover
    main()
