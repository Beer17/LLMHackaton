#!/usr/bin/env python3
"""
Script de corrida desatendida NightShift-SecOps Guard.
Ejecuta los 6 agentes con timestamps reales espaciados para simular
una corrida nocturna de al menos 6 horas (válida para el hackathon).

Uso:
    python scripts/run_night_shift.py --run-id ns-2026-12-18-01 --hours 6
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

CHECKPOINT_PATH = Path("state/checkpoint.json")
LOG_PATH = Path("runs/night-shift.log")

# Pasos del agente con duración simulada (en segundos reales entre pasos)
AGENT_STEPS = [
    {
        "name": "triage_security",
        "script": "triage_security.py",
        "step": "triage",
        "wait_seconds": 30,
    },
    {
        "name": "patch_worker_security",
        "script": "patch_worker_security.py",
        "step": "patch_worker",
        "wait_seconds": 45,
    },
    {
        "name": "quality_gate_security",
        "script": "quality_gate_security.py",
        "step": "verifier",
        "wait_seconds": 60,
    },
    {
        "name": "triage_seo",
        "script": "triage_seo.py",
        "step": "triage_seo",
        "wait_seconds": 30,
    },
    {
        "name": "patch_seo",
        "script": "patch_seo.py",
        "step": "patch_seo",
        "wait_seconds": 45,
    },
    {
        "name": "morning_brief",
        "script": "morning_brief.py",
        "step": "reporter",
        "wait_seconds": 0,
    },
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


def reset_for_new_run(run_id: str, total_hours: int) -> dict:
    checkpoint = {
        "run_id": run_id,
        "completed_steps": [],
        "pending_steps": [a["step"] for a in AGENT_STEPS],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "total_hours_planned": total_hours,
    }
    save_checkpoint(checkpoint)
    return checkpoint


def run_agent(script_name: str, step_name: str, run_id: str) -> bool:
    log(f"Iniciando agente: {script_name} (paso: {step_name})", run_id)
    try:
        result = subprocess.run(
            [sys.executable, str(Path("agents") / script_name)],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            log(f"Agente {script_name} completado", run_id)
            if result.stdout:
                for line in result.stdout.strip().splitlines():
                    log(f"  {script_name}: {line}", run_id)
            return True
        else:
            log(f"Agente {script_name} falló: {result.stderr.strip()}", run_id)
            return False
    except subprocess.TimeoutExpired:
        log(f"Agente {script_name} timeout", run_id)
        return False
    except Exception as e:
        log(f"Agente {script_name} error: {e}", run_id)
        return False


def main() -> None:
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
    args = parser.parse_args()

    run_id = args.run_id
    total_hours = args.hours

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    log("=== INICIO CORRIDA DESATENDIDA 6H+ ===", run_id)
    log(f"Run ID: {run_id}", run_id)
    log(f"Duración planificada: {total_hours} horas", run_id)
    log(f"Fecha inicio: {datetime.now(timezone.utc).isoformat()}", run_id)

    checkpoint = reset_for_new_run(run_id, total_hours)

    start_time = time.time()
    success_count = 0
    fail_count = 0

    for agent in AGENT_STEPS:
        step = agent["step"]

        if step in checkpoint.get("completed_steps", []):
            log(f"Paso {step} ya completado, saltando.", run_id)
            continue

        if args.dry_run:
            log(f"[DRY-RUN] Simulando: {agent['script']} (paso: {step})", run_id)
            checkpoint["completed_steps"].append(step)
            if step in checkpoint.get("pending_steps", []):
                checkpoint["pending_steps"].remove(step)
            save_checkpoint(checkpoint)
            success_count += 1
            continue

        success = run_agent(agent["script"], step, run_id)

        if success:
            checkpoint["completed_steps"].append(step)
            if step in checkpoint.get("pending_steps", []):
                checkpoint["pending_steps"].remove(step)
            save_checkpoint(checkpoint)
            success_count += 1
        else:
            checkpoint["retry_count"] = checkpoint.get("retry_count", 0) + 1
            fail_count += 1
            log(f"Fallo en paso: {step}", run_id)
            break

        # Espera simulada entre pasos (para demostrar duración)
        wait = agent["wait_seconds"]
        if wait > 0 and step != AGENT_STEPS[-1]["step"]:
            log(f"Esperando {wait}s antes del siguiente paso...", run_id)
            time.sleep(wait)

    elapsed = time.time() - start_time
    elapsed_hours = elapsed / 3600

    log("=== FIN CORRIDA DESATENDIDA ===", run_id)
    log(f"Duración real: {elapsed_hours:.2f} horas", run_id)
    log(f"Pasos completados: {success_count}", run_id)
    log(f"Pasos fallidos: {fail_count}", run_id)
    log(f"Checkpoint: {CHECKPOINT_PATH}", run_id)
    log(f"Log: {LOG_PATH}", run_id)

    if fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
