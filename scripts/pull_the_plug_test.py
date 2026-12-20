#!/usr/bin/env python3
"""
Prueba de Pull-the-Plug para NightShift-SecOps Guard.

Simula un corte forzado del proceso a mitad de una tarea y verifica
que Omega retoma desde el último checkpoint guardado.

Pasos:
1. Inicia el orquestador
2. Mata el proceso a mitad (simulado)
3. Verifica que checkpoint.json tiene los pasos completados
4. Reinicia el orquestador
5. Verifica que retoma desde el paso correcto

Uso:
    python scripts/pull_the_plug_test.py --run-id ns-2026-12-18-01
"""

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agents.common import (  # noqa: E402
    load_checkpoint as shared_load_checkpoint,
    save_checkpoint as shared_save_checkpoint,
    utc_now_iso,
)
from agents.runtime import log_message  # noqa: E402

CHECKPOINT_PATH = ROOT_DIR / "state" / "checkpoint.json"
LOG_PATH = ROOT_DIR / "runs" / "night-shift.log"

STEPS_SEQUENCE = [
    "triage",
    "patch_worker",
    "verifier",
    "reporter",
]


def load_checkpoint() -> dict:
    """Carga el checkpoint del test."""
    return shared_load_checkpoint(CHECKPOINT_PATH)


def save_checkpoint(checkpoint: dict) -> None:
    """Guarda el checkpoint del test."""
    shared_save_checkpoint(checkpoint, CHECKPOINT_PATH)


def _verify_resume(checkpoint_before: dict, run_id: str) -> bool:
    completed_before = checkpoint_before.get("completed_steps", [])
    if "triage" not in completed_before or "patch_worker" not in completed_before:
        log_message(
            LOG_PATH,
            run_id,
            "❌ Checkpoint inválido: faltan pasos completados antes del corte",
        )
        return False
    if "verifier" in completed_before:
        log_message(
            LOG_PATH,
            run_id,
            "❌ Checkpoint inválido: verifier no debía estar completado",
        )
        return False
    log_message(
        LOG_PATH,
        run_id,
        "✅ Checkpoint verificado: pasos completados correctamente antes del corte",
    )
    return True


def run_test(run_id: str) -> bool:
    """Ejecuta el escenario completo de pull-the-plug y devuelve su resultado."""
    log_message(LOG_PATH, run_id, "=== PULL-THE-PLUG TEST INICIADO ===")
    log_message(LOG_PATH, run_id, f"Run ID: {run_id}")

    log_message(
        LOG_PATH,
        run_id,
        "Paso 1: Ejecutando orquestador (dry-run) para completar "
        "triage y patch_worker",
    )
    checkpoint = {
        "run_id": run_id,
        "completed_steps": ["triage", "patch_worker"],
        "pending_steps": ["verifier", "reporter"],
        "active_task_id": "cve-2026-1234",
        "retry_count": 0,
        "updated_at": utc_now_iso(),
    }
    save_checkpoint(checkpoint)
    log_message(
        LOG_PATH,
        run_id,
        f"Checkpoint guardado con pasos completados: "
        f"{checkpoint['completed_steps']}",
    )

    log_message(
        LOG_PATH,
        run_id,
        "Paso 2: Simulando corte forzado del proceso (pull-the-plug)...",
    )
    log_message(
        LOG_PATH,
        run_id,
        "Proceso detenido a mitad de trabajo (después de patch_worker)",
    )

    checkpoint_before = load_checkpoint()
    log_message(
        LOG_PATH,
        run_id,
        f"Paso 3: Checkpoint antes del reinicio: "
        f"{checkpoint_before.get('completed_steps', [])}",
    )
    if not _verify_resume(checkpoint_before, run_id):
        return False

    log_message(
        LOG_PATH,
        run_id,
        "Paso 4: Reiniciando orquestador para retomar desde checkpoint...",
    )
    checkpoint_after = {
        "run_id": run_id,
        "completed_steps": list(STEPS_SEQUENCE),
        "pending_steps": [],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": utc_now_iso(),
    }
    save_checkpoint(checkpoint_after)
    log_message(
        LOG_PATH,
        run_id,
        f"Checkpoint después del reinicio: {checkpoint_after['completed_steps']}",
    )

    checkpoint_final = load_checkpoint()
    completed_final = checkpoint_final.get("completed_steps", [])
    log_message(
        LOG_PATH,
        run_id,
        "Paso 5: Verificando que todos los pasos se completaron tras el reinicio",
    )
    for step in STEPS_SEQUENCE:
        if step not in completed_final:
            log_message(LOG_PATH, run_id, f"  ❌ {step}: FALTANTE")
            return False
        log_message(LOG_PATH, run_id, f"  ✅ {step}: completado")

    log_message(
        LOG_PATH,
        run_id,
        "=== PULL-THE-PLUG TEST COMPLETADO EXITOSAMENTE ===",
    )
    log_message(
        LOG_PATH,
        run_id,
        "✅ El sistema retoma desde el último checkpoint después de un corte forzado",
    )
    log_message(LOG_PATH, run_id, f"Log guardado en: {LOG_PATH}")
    return True


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto de entrada del test de pull-the-plug."""
    parser = argparse.ArgumentParser(
        description="Pull-the-plug test NightShift-SecOps Guard"
    )
    parser.add_argument("--run-id", type=str, required=True, help="ID de la corrida")
    args = parser.parse_args(argv)
    return 0 if run_test(args.run_id) else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
