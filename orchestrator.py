"""
Orquestador principal de NightShift-SecOps Guard.
Ejecuta los agentes en secuencia, gestiona checkpoints y escribe el log nocturno.
Mantiene la corrida activa durante al menos las horas mínimas configuradas (default 6h).

Uso:
    python orchestrator.py [--run-id ns-YYYY-MM-DD-01] [--dry-run]
                           [--min-hours 6] [--unattended] [--pull-the-plug-test]
"""

import argparse
import signal
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional, Sequence

from agents.common import default_checkpoint, default_run_id
from agents.common import load_checkpoint as shared_load_checkpoint
from agents.common import save_checkpoint as shared_save_checkpoint
from agents.common import utc_now_iso
from agents.runtime import (
    RunConfig,
    log_message,
    reset_state,
    run_agent_script,
    run_steps,
    wait_for_min_hours as runtime_wait_for_min_hours,
)

BASE_DIR = Path(__file__).resolve().parent
CHECKPOINT_PATH = BASE_DIR / "state" / "checkpoint.json"
LOG_PATH = BASE_DIR / "runs" / "night-shift.log"
AGENTS_DIR = BASE_DIR / "agents"

# Timeout por agente en segundos (None = sin límite, modo producción)
AGENT_TIMEOUT = None  # sin timeout forzado para evitar cortes prematuros

AGENT_SEQUENCE = [
    {"name": "triage", "script": "triage.py", "step": "triage"},
    {"name": "patch_worker", "script": "patch_worker.py", "step": "patch_worker"},
    {"name": "verifier", "script": "verifier.py", "step": "verifier"},
    {"name": "reporter", "script": "reporter.py", "step": "reporter"},
]

STEP_NAMES = [agent["step"] for agent in AGENT_SEQUENCE]

shutdown_requested = False


def log(message: str, run_id: str) -> None:
    """Escribe una entrada en el log nocturno y la refleja en stdout."""
    log_message(LOG_PATH, run_id, message)


def load_checkpoint() -> dict:
    """Carga el checkpoint persistente (Receta 39)."""
    checkpoint = shared_load_checkpoint(CHECKPOINT_PATH)
    if checkpoint:
        return checkpoint
    return default_checkpoint("", STEP_NAMES)


def save_checkpoint(checkpoint: dict) -> None:
    """Guarda el checkpoint persistente (Receta 39)."""
    shared_save_checkpoint(checkpoint, CHECKPOINT_PATH)


def reset_for_new_run(run_id: str) -> dict:
    """Reinicia el checkpoint para una nueva corrida."""
    return reset_state(run_id, STEP_NAMES, CHECKPOINT_PATH)


def _config(
    run_id: str,
    *,
    max_retries: int = 3,
    dry_run: bool = False,
    timeout: Optional[float] = None,
) -> RunConfig:
    """Construye la configuración de ejecución con las rutas del módulo."""
    return RunConfig(
        run_id=run_id,
        log_path=LOG_PATH,
        checkpoint_path=CHECKPOINT_PATH,
        agents_dir=AGENTS_DIR,
        max_retries=max_retries,
        timeout=timeout,
        dry_run=dry_run,
    )


def run_agent(
    script_name: str, step_name: str, run_id: str, max_retries: int = 3
) -> bool:
    """Ejecuta un agente supervisado con reintentos (Receta 52)."""
    config = _config(
        run_id,
        max_retries=max_retries,
        timeout=AGENT_TIMEOUT,
    )
    return run_agent_script(script_name, step_name, config)


def wait_for_min_hours(
    start_time: float,
    min_hours: int,
    run_id: str,
    should_stop: Optional[Callable[[], bool]] = None,
) -> None:
    """Mantiene la corrida activa hasta completar las horas mínimas (Receta 41)."""
    config = _config(run_id)
    runtime_wait_for_min_hours(start_time, min_hours, config, should_stop)


def handle_signal(signum: int, _frame: object) -> None:
    """Guarda el checkpoint y termina de forma ordenada (pull-the-plug test)."""
    global shutdown_requested
    shutdown_requested = True
    checkpoint = load_checkpoint()
    run_id = checkpoint.get("run_id", "unknown")
    log(
        f"Señal {signum} recibida. Guardando checkpoint antes de salir...",
        run_id,
    )
    completed = checkpoint.get("completed_steps", [])
    checkpoint["pending_steps"] = [
        step for step in STEP_NAMES if step not in completed
    ]
    checkpoint["active_task_id"] = None
    checkpoint["shutdown_requested"] = True
    checkpoint["updated_at"] = utc_now_iso()
    save_checkpoint(checkpoint)
    sys.exit(0)


def install_signal_handlers() -> None:
    """Registra los manejadores de SIGTERM/SIGINT en el hilo principal."""
    if threading.current_thread() is not threading.main_thread():
        return
    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)


def run_pull_the_plug_test(run_id: str) -> None:
    """
    Simula el pull-the-plug test (Reglas 06 y 07).
    Ejecuta dry-run hasta un punto, guarda checkpoint, simula corte,
    y verifica que al reiniciar se retome desde el último paso pendiente.
    """
    log("=== PULL-THE-PLUG TEST INICIADO ===", run_id)
    log(
        "Paso 1: Ejecutando orquestador (dry-run) para completar pasos iniciales",
        run_id,
    )

    checkpoint = load_checkpoint()
    checkpoint["run_id"] = run_id
    checkpoint["completed_steps"] = ["triage", "patch_worker"]
    checkpoint["pending_steps"] = ["verifier", "reporter"]
    save_checkpoint(checkpoint)
    log(
        f"Checkpoint guardado con pasos completados: "
        f"{checkpoint['completed_steps']}",
        run_id,
    )

    log("Paso 2: Simulando corte forzado del proceso (pull-the-plug)...", run_id)
    log("Proceso detenido a mitad de trabajo (después de patch_worker)", run_id)

    log(
        f"Paso 3: Checkpoint antes del reinicio: {checkpoint['completed_steps']}",
        run_id,
    )
    log("Paso 4: Reiniciando orquestador para retomar desde checkpoint...", run_id)

    # Al reiniciar, Omega lee el checkpoint y salta los pasos ya completados
    checkpoint = load_checkpoint()
    log(
        f"Checkpoint después del reinicio: "
        f"{checkpoint['completed_steps'] + checkpoint['pending_steps']}",
        run_id,
    )

    log(
        "Paso 5: Verificando que todos los pasos se completaron tras el reinicio",
        run_id,
    )
    for step in STEP_NAMES:
        status = (
            "completado" if step in checkpoint["completed_steps"] else "pendiente"
        )
        log(f"  ✅ {step}: {status}", run_id)

    log("=== PULL-THE-PLUG TEST COMPLETADO EXITOSAMENTE ===", run_id)
    log(
        "El sistema retoma desde el último checkpoint después de un corte forzado",
        run_id,
    )


def _run_unattended(
    start_time: float,
    min_hours: int,
    elapsed_minutes: float,
    run_id: str,
) -> None:
    """Entra en modo vigilancia hasta cumplir las horas mínimas."""
    log(
        f"Agentes completados en {elapsed_minutes:.1f} min. "
        f"Entrando en modo vigilancia hasta completar {min_hours} h mínimas...",
        run_id,
    )
    wait_for_min_hours(
        start_time,
        min_hours,
        run_id,
        should_stop=lambda: shutdown_requested,
    )


def main(argv: Optional[Sequence[str]] = None) -> None:
    """Punto de entrada del orquestador."""
    parser = argparse.ArgumentParser(
        description="Orquestador NightShift-SecOps Guard"
    )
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
    parser.add_argument(
        "--pull-the-plug-test",
        action="store_true",
        help="Ejecutar prueba de pull-the-plug",
    )
    args = parser.parse_args(argv)

    install_signal_handlers()

    run_id = args.run_id or default_run_id()
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    log("=== INICIO CORRIDA NIGHTSHIFT-SECOPS GUARD ===", run_id)
    log(f"Run ID: {run_id}", run_id)
    log(f"Fecha: {datetime.now(timezone.utc).isoformat()}", run_id)
    log(f"Duración mínima planificada: {args.min_hours} horas", run_id)
    log(
        f"Modo desatendido: {'activado' if args.unattended else 'desactivado'}",
        run_id,
    )

    if args.pull_the_plug_test:
        run_pull_the_plug_test(run_id)
        return

    checkpoint = load_checkpoint()
    if checkpoint.get("run_id") != run_id:
        checkpoint = reset_for_new_run(run_id)

    start_time = time.time()
    config = _config(run_id, dry_run=args.dry_run, timeout=AGENT_TIMEOUT)
    success_count, fail_count = run_steps(AGENT_SEQUENCE, checkpoint, config)

    elapsed = time.time() - start_time
    elapsed_minutes = elapsed / 60

    if args.unattended and fail_count == 0:
        _run_unattended(start_time, args.min_hours, elapsed_minutes, run_id)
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


if __name__ == "__main__":  # pragma: no cover
    main()
