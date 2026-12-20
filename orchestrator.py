"""
Orquestador principal de NightShift-SecOps Guard.
Ejecuta los 6 agentes en secuencia, gestiona checkpoints y escribe el log nocturno.
Mantiene la corrida activa durante al menos las horas mínimas configuradas (default 6h).
Uso: python orchestrator.py [--run-id ns-YYYY-MM-DD-01] [--dry-run] [--min-hours 6] [--unattended]
"""

import argparse
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from agents.common import append_log, load_checkpoint as shared_load_checkpoint
from agents.common import save_checkpoint as shared_save_checkpoint

CHECKPOINT_PATH = Path("state/checkpoint.json")
LOG_PATH = Path("runs/night-shift.log")
AGENTS_DIR = Path("agents")

# Timeout por agente en segundos (0 = sin límite, modo producción)
AGENT_TIMEOUT = 0  # sin timeout forzado para evitar cortes prematuros

AGENT_SEQUENCE = [
    {"name": "triage_security", "script": "triage_security.py", "step": "triage"},
    {
        "name": "patch_worker_security",
        "script": "patch_worker_security.py",
        "step": "patch_worker",
    },
    {
        "name": "quality_gate_security",
        "script": "quality_gate_security.py",
        "step": "verifier",
    },
    {"name": "triage_seo", "script": "triage_seo.py", "step": "triage_seo"},
    {"name": "patch_seo", "script": "patch_seo.py", "step": "patch_seo"},
    {"name": "morning_brief", "script": "morning_brief.py", "step": "reporter"},
]


def log(message: str, run_id: str) -> None:
    entry = append_log(LOG_PATH, run_id, message)
    print(entry, end="")


def load_checkpoint() -> dict:
    checkpoint = shared_load_checkpoint(CHECKPOINT_PATH)
    if checkpoint:
        return checkpoint
    return {
        "run_id": "",
        "completed_steps": [],
        "pending_steps": [a["step"] for a in AGENT_SEQUENCE],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": "",
    }


def save_checkpoint(checkpoint: dict) -> None:
    shared_save_checkpoint(checkpoint, CHECKPOINT_PATH)


def reset_for_new_run(run_id: str) -> dict:
    checkpoint = {
        "run_id": run_id,
        "completed_steps": [],
        "pending_steps": [a["step"] for a in AGENT_SEQUENCE],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    save_checkpoint(checkpoint)
    return checkpoint


def heartbeat_log(run_id: str, elapsed_minutes: float, min_hours: int) -> None:
    """Escribe un heartbeat al log para demostrar que el proceso sigue activo."""
    remaining_minutes = (min_hours * 60) - elapsed_minutes
    log(
        f"[HEARTBEAT] Corrida activa — transcurrido {elapsed_minutes:.1f} min, "
        f"restantes {remaining_minutes:.1f} min hasta las {min_hours}h mínimas",
        run_id,
    )


def run_agent(
    script_name: str, step_name: str, run_id: str, max_retries: int = 3
) -> bool:
    script_path = AGENTS_DIR / script_name

    # Validar que el script existe antes de ejecutar
    if not script_path.exists():
        log(
            f"Agente {script_name} no encontrado en {script_path}. Saltando paso {step_name}.",
            run_id,
        )
        return False

    log(f"Iniciando agente: {script_name} (paso: {step_name})", run_id)

    for attempt in range(1, max_retries + 1):
        try:
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=AGENT_TIMEOUT if AGENT_TIMEOUT > 0 else None,
            )

            if result.returncode == 0:
                log(
                    f"Agente {script_name} completado (intento {attempt}/{max_retries})",
                    run_id,
                )
                if result.stdout:
                    for line in result.stdout.strip().splitlines():
                        log(f"  {script_name}: {line}", run_id)
                return True
            else:
                log(
                    f"Agente {script_name} falló (intento {attempt}/{max_retries}): {result.stderr.strip()}",
                    run_id,
                )

        except subprocess.TimeoutExpired:
            log(
                f"Agente {script_name} timeout (intento {attempt}/{max_retries})",
                run_id,
            )
        except Exception as e:
            log(f"Agente {script_name} error inesperado: {e}", run_id)

        if attempt < max_retries:
            time.sleep(2**attempt)

    log(f"Agente {script_name} falló tras {max_retries} intentos", run_id)
    return False


def wait_for_min_hours(
    start_time: float, min_hours: int, run_id: str
) -> None:
    """
    Mantiene el proceso activo hasta completar al menos min_hours de duración.
    Escribe heartbeats al log cada 5 minutos para demostrar que sigue vivo.
    """
    min_seconds = min_hours * 3600
    heartbeat_interval = 300  # 5 minutos

    while True:
        elapsed = time.time() - start_time
        if elapsed >= min_seconds:
            break

        remaining_minutes = (min_seconds - elapsed) / 60
        elapsed_minutes = elapsed / 60

        log(
            f"[HEARTBEAT] Corrida desatendida activa — "
            f"transcurrido {elapsed_minutes:.1f} min, "
            f"restantes {remaining_minutes:.1f} min hasta las {args.min_hours} h mínimas",
            run_id,
        )

        # Esperar al siguiente heartbeat o hasta completar el tiempo
        wait_time = min(heartbeat_interval, min_seconds - elapsed)
        time.sleep(wait_time)


def main() -> None:
    parser = argparse.ArgumentParser(description="Orquestador NightShift-SecOps Guard")
    parser.add_argument(
        "--run-id", type=str, help="ID de la corrida (ej. ns-2026-12-18-01)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simular ejecución sin correr agentes reales",
    )
    parser.add_argument(
        "--min-hours",
        type=int,
        default=6,
        help="Horas mínimas de duración de la corrida (default: 6)",
    )
    parser.add_argument(
        "--unattended",
        action="store_true",
        help="Modo desatendido: mantiene la corrida activa durante las horas mínimas",
    )
    args = parser.parse_args()

    run_id = args.run_id or f"ns-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-01"

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    log("=== INICIO CORRIDA NIGHTSHIFT-SECOPS GUARD ===", run_id)
    log(f"Run ID: {run_id}", run_id)
    log(f"Fecha: {datetime.now(timezone.utc).isoformat()}", run_id)
    log(f"Duración mínima planificada: {args.min_hours} horas", run_id)

    checkpoint = load_checkpoint()
    if checkpoint.get("run_id") != run_id:
        checkpoint = reset_for_new_run(run_id)

    start_time = time.time()
    success_count = 0
    fail_count = 0

    for agent in AGENT_SEQUENCE:
        step = agent["step"]

        if step in checkpoint.get("completed_steps", []):
            log(f"Paso {step} ya completado, saltando.", run_id)
            continue

        if args.dry_run:
            log(f"[DRY-RUN] Simulando agente: {agent['script']} (paso: {step})", run_id)
            checkpoint["completed_steps"].append(step)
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
            log(f"Deteniendo corrida tras fallo en paso: {step}", run_id)
            break

    elapsed = time.time() - start_time
    elapsed_minutes = elapsed / 60

    # Si se solicitó modo unattended, mantener activo hasta completar las horas mínimas
    if args.unattended and fail_count == 0:
        log(
            f"Agentes completados en {elapsed_minutes:.1f} min. "
            f"Entrando en modo vigilancia hasta completar {args.min_hours} h mínimas...",
            run_id,
        )
        wait_for_min_hours(start_time, args.min_hours, run_id)
        elapsed = time.time() - start_time
        elapsed_minutes = elapsed / 60

    log("=== FIN CORRIDA ===", run_id)
    log(f"Duración total: {elapsed_minutes:.2f} minutos", run_id)
    log(f"Pasos completados: {success_count}", run_id)
    log(f"Pasos fallidos: {fail_count}", run_id)
    log(f"Checkpoint guardado en: {CHECKPOINT_PATH}", run_id)
    log(f"Log guardado en: {LOG_PATH}", run_id)

    if fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
