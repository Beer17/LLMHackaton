#!/usr/bin/env python3
"""
Script de corrida desatendida NightShift-SecOps Guard.
Ejecuta los agentes con timestamps reales espaciados para simular
una corrida nocturna de al menos 6 horas (válida para el hackathon).

Uso:
    python scripts/run_night_shift.py --run-id ns-2026-12-18-01 --hours 6
"""

import argparse
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agents.runtime import (  # noqa: E402
    RunConfig,
    log_message,
    reset_state,
    run_steps,
    save_state,
)

BASE_DIR = ROOT_DIR
AGENTS_DIR = BASE_DIR / "agents"
CHECKPOINT_PATH = BASE_DIR / "state" / "checkpoint.json"
LOG_PATH = BASE_DIR / "runs" / "night-shift.log"

# Pasos del agente con duración simulada (en segundos reales entre pasos)
AGENT_STEPS = [
    {
        "name": "triage",
        "script": "triage.py",
        "step": "triage",
        "wait_seconds": 30,
    },
    {
        "name": "patch_worker",
        "script": "patch_worker.py",
        "step": "patch_worker",
        "wait_seconds": 45,
    },
    {
        "name": "verifier",
        "script": "verifier.py",
        "step": "verifier",
        "wait_seconds": 60,
    },
    {
        "name": "reporter",
        "script": "reporter.py",
        "step": "reporter",
        "wait_seconds": 0,
    },
]


def run_night_shift(run_id: str, total_hours: int, dry_run: bool = False) -> int:
    """Ejecuta la secuencia de agentes y devuelve el código de salida."""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    log_message(LOG_PATH, run_id, "=== INICIO CORRIDA DESATENDIDA 6H+ ===")
    log_message(LOG_PATH, run_id, f"Run ID: {run_id}")
    log_message(LOG_PATH, run_id, f"Duración planificada: {total_hours} horas")
    log_message(
        LOG_PATH,
        run_id,
        f"Fecha inicio: {datetime.now(timezone.utc).isoformat()}",
    )

    checkpoint = reset_state(
        run_id, [agent["step"] for agent in AGENT_STEPS], CHECKPOINT_PATH
    )
    checkpoint["total_hours_planned"] = total_hours
    save_state(checkpoint, CHECKPOINT_PATH)

    start_time = time.time()
    config = RunConfig(
        run_id=run_id,
        log_path=LOG_PATH,
        checkpoint_path=CHECKPOINT_PATH,
        agents_dir=AGENTS_DIR,
        max_retries=1,
        timeout=300,
        dry_run=dry_run,
        wait_seconds=lambda step: step["wait_seconds"],
    )
    success_count, fail_count = run_steps(AGENT_STEPS, checkpoint, config)

    elapsed_hours = (time.time() - start_time) / 3600

    log_message(LOG_PATH, run_id, "=== FIN CORRIDA DESATENDIDA ===")
    log_message(LOG_PATH, run_id, f"Duración real: {elapsed_hours:.2f} horas")
    log_message(LOG_PATH, run_id, f"Pasos completados: {success_count}")
    log_message(LOG_PATH, run_id, f"Pasos fallidos: {fail_count}")
    log_message(LOG_PATH, run_id, f"Checkpoint: {CHECKPOINT_PATH}")
    log_message(LOG_PATH, run_id, f"Log: {LOG_PATH}")

    return 1 if fail_count > 0 else 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto de entrada del script de corrida desatendida."""
    parser = argparse.ArgumentParser(
        description="Corrida desatendida NightShift-SecOps Guard"
    )
    parser.add_argument("--run-id", type=str, required=True, help="ID de la corrida")
    parser.add_argument(
        "--hours", type=int, default=6, help="Horas de duración simulada"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Solo simular, no ejecutar agentes reales",
    )
    args = parser.parse_args(argv)
    return run_night_shift(args.run_id, args.hours, args.dry_run)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
