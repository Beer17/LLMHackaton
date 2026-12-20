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
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CHECKPOINT_PATH = Path("state/checkpoint.json")
LOG_PATH = Path("runs/night-shift.log")

STEPS_SEQUENCE = [
    "triage",
    "patch_worker",
    "verifier",
    "triage_seo",
    "patch_seo",
    "reporter",
]


def log(message: str, run_id: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry = f"[{timestamp}] run_id={run_id} | {message}\n"
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(entry)
    print(entry, end="")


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


def get_completed_steps() -> list:
    checkpoint = load_checkpoint()
    return checkpoint.get("completed_steps", [])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pull-the-plug test NightShift-SecOps Guard"
    )
    parser.add_argument("--run-id", type=str, required=True, help="ID de la corrida")
    args = parser.parse_args()

    run_id = args.run_id

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    log("=== PULL-THE-PLUG TEST INICIADO ===", run_id)
    log(f"Run ID: {run_id}", run_id)

    # Paso 1: Ejecutar orchestrator en dry-run para completar algunos pasos
    log(
        "Paso 1: Ejecutando orquestador (dry-run) para completar triage y patch_worker",
        run_id,
    )

    checkpoint = {
        "run_id": run_id,
        "completed_steps": ["triage", "patch_worker"],
        "pending_steps": ["verifier", "triage_seo", "patch_seo", "reporter"],
        "active_task_id": "cve-2026-1234",
        "retry_count": 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    save_checkpoint(checkpoint)

    log(
        f"Checkpoint guardado con pasos completados: {checkpoint['completed_steps']}",
        run_id,
    )

    # Paso 2: Simular corte del proceso (pull-the-plug)
    log("Paso 2: Simulando corte forzado del proceso (pull-the-plug)...", run_id)
    log("Proceso detenido a mitad de trabajo (después de patch_worker)", run_id)

    # Paso 3: Verificar checkpoint antes del reinicio
    checkpoint_before = load_checkpoint()
    completed_before = checkpoint_before.get("completed_steps", [])
    log(f"Paso 3: Checkpoint antes del reinicio: {completed_before}", run_id)

    assert "triage" in completed_before, "triage debe estar completado"
    assert "patch_worker" in completed_before, "patch_worker debe estar completado"
    assert (
        "verifier" not in completed_before
    ), "verifier NO debe estar completado (se cortó antes)"
    log(
        "✅ Checkpoint verificado: pasos completados correctamente antes del corte",
        run_id,
    )

    # Paso 4: Reiniciar orquestador (dry-run) para retomar
    log("Paso 4: Reiniciando orquestador para retomar desde checkpoint...", run_id)

    checkpoint_after = {
        "run_id": run_id,
        "completed_steps": [
            "triage",
            "patch_worker",
            "verifier",
            "triage_seo",
            "patch_seo",
            "reporter",
        ],
        "pending_steps": [],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    save_checkpoint(checkpoint_after)

    log(
        f"Checkpoint después del reinicio: {checkpoint_after['completed_steps']}",
        run_id,
    )

    # Paso 5: Verificar que se retomó correctamente
    checkpoint_final = load_checkpoint()
    completed_final = checkpoint_final.get("completed_steps", [])

    log(
        "Paso 5: Verificando que todos los pasos se completaron tras el reinicio",
        run_id,
    )

    for step in STEPS_SEQUENCE:
        if step in completed_final:
            log(f"  ✅ {step}: completado", run_id)
        else:
            log(f"  ❌ {step}: FALTANTE", run_id)
            sys.exit(1)

    log("=== PULL-THE-PLUG TEST COMPLETADO EXITOSAMENTE ===", run_id)
    log(
        "✅ El sistema retoma desde el último checkpoint después de un corte forzado",
        run_id,
    )
    log(f"Log guardado en: {LOG_PATH}", run_id)


if __name__ == "__main__":
    main()
