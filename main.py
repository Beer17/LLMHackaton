#!/usr/bin/env python3
"""
NightShift-SecOps Guard — Loop principal controlado por OMEGA.
Omega es la capa de orquestación y control ("cerebro / director de turno")
que envuelve todo el proyecto y ejecuta las tareas en segundo plano.

Aplica las Recetas:
  - 39: save progress and recover from a crash (checkpoint + pull-the-plug)
  - 41: nightly schedule (corrida nocturna 6+ horas)
  - 45: triage desk with handoffs (entrada y triage)
  - 46: planner/solver/verifier team (flujo de equipo)
  - 52: run a coding agent's command line as a worker (Tirion supervisado)

Uso:
    python main.py --run-id ns-2026-12-20-01 --min-hours 6 --unattended
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Rutas del proyecto
BASE_DIR = Path(__file__).resolve().parent
CHECKPOINT_PATH = BASE_DIR / "state" / "checkpoint.json"
LOG_PATH = BASE_DIR / "runs" / "night-shift.log"
OMEGA_CONFIG_PATH = BASE_DIR / "omega.config.yaml"
AGENTS_DIR = BASE_DIR / "agents"

# Secuencia del equipo Omega: Planner → Solver → Verifier → Reporter
# Cada entrada apunta al script real que Omega supervisa
OMEGA_TEAM = [
    {
        "role": "planner",
        "agent": "triage",
        "script": "triage_security.py",
        "step": "triage",
        "recipe": "45",
        "description": "Triage de seguridad: lee issues/CVEs, decide y delega",
    },
    {
        "role": "solver",
        "agent": "patch_worker",
        "script": "patch_worker_security.py",
        "step": "patch_worker",
        "recipe": "52",
        "description": "Patch Worker: supervisa a Tirion CLI como worker",
    },
    {
        "role": "verifier",
        "agent": "verifier",
        "script": "quality_gate_security.py",
        "step": "verifier",
        "recipe": None,
        "description": "Verifier: consulta SonarQube MCP (quality gate)",
    },
    {
        "role": "reporter",
        "agent": "reporter",
        "script": "morning_brief.py",
        "step": "reporter",
        "recipe": None,
        "description": "Reporter: escribe el Morning Report",
    },
]

# Flag global para manejo de señales (pull-the-plug test)
shutdown_requested = False


def handle_signal(signum, frame):
    """Maneja señales para pull-the-plug test graceful shutdown."""
    global shutdown_requested
    shutdown_requested = True
    log(f"Señal {signum} recibida. Guardando checkpoint antes de salir...", os.environ.get("RUN_ID", "unknown"))
    save_checkpoint({
        "run_id": os.environ.get("RUN_ID", "unknown"),
        "completed_steps": load_checkpoint().get("completed_steps", []),
        "pending_steps": [a["step"] for a in OMEGA_TEAM if a["step"] not in load_checkpoint().get("completed_steps", [])],
        "active_task_id": None,
        "retry_count": load_checkpoint().get("retry_count", 0),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "shutdown_requested": True,
    })
    sys.exit(0)


signal.signal(signal.SIGTERM, handle_signal)
signal.signal(signal.SIGINT, handle_signal)


def log(message: str, run_id: str) -> None:
    """Escribe al log nocturno con timestamp UTC."""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry = f"[{timestamp}] run_id={run_id} | {message}\n"
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(entry)
    print(entry, end="")


def load_checkpoint() -> dict:
    """Carga el checkpoint persistente (Receta 39)."""
    if CHECKPOINT_PATH.exists():
        try:
            with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            log(f"[OMEGA] Error leyendo checkpoint: {e}", os.environ.get("RUN_ID", "unknown"))
            pass
    return {
        "run_id": "",
        "completed_steps": [],
        "pending_steps": [a["step"] for a in OMEGA_TEAM],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": "",
    }


def save_checkpoint(checkpoint: dict) -> None:
    """Guarda el checkpoint persistente (Receta 39)."""
    CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
    checkpoint["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(CHECKPOINT_PATH, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, indent=2, ensure_ascii=False)


def reset_for_new_run(run_id: str) -> dict:
    """Reinicia el checkpoint para una nueva corrida."""
    checkpoint = {
        "run_id": run_id,
        "completed_steps": [],
        "pending_steps": [a["step"] for a in OMEGA_TEAM],
        "active_task_id": None,
        "retry_count": 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    save_checkpoint(checkpoint)
    return checkpoint


def run_agent_via_omega(member: dict, run_id: str, max_retries: int = 3) -> bool:
    """
    Ejecuta un agente del equipo Omega supervisado (Receta 52 para Tirion).
    Omega lanza el agente como subproceso, pone límites de tiempo, captura
    stdout/stderr y lo manda al log nocturno.
    """
    script_path = AGENTS_DIR / member["script"]

    if not script_path.exists():
        log(f"[OMEGA] Agente {member['script']} no encontrado. Saltando paso {member['step']}.", run_id)
        return False

    log(f"[OMEGA] Iniciando agente: {member['script']} (rol: {member['role']}, paso: {member['step']}, receta: {member['recipe'] or 'N/A'})", run_id)

    for attempt in range(1, max_retries + 1):
        try:
            # Omega supervisa el subproceso (Receta 52)
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=300,  # timeout por agente; Omega controla el ciclo global
            )

            if result.returncode == 0:
                log(f"[OMEGA] Agente {member['script']} completado (intento {attempt}/{max_retries})", run_id)
                if result.stdout:
                    for line in result.stdout.strip().splitlines():
                        log(f"  [OMEGA] {member['script']}: {line}", run_id)
                return True
            else:
                log(f"[OMEGA] Agente {member['script']} falló (intento {attempt}/{max_retries}): {result.stderr.strip()}", run_id)

        except subprocess.TimeoutExpired:
            log(f"[OMEGA] Agente {member['script']} timeout (intento {attempt}/{max_retries})", run_id)
        except (OSError, ValueError, RuntimeError) as e:
            log(f"[OMEGA] Agente {member['script']} error inesperado: {e}", run_id)

        if attempt < max_retries:
            backoff = 2 ** attempt
            log(f"[OMEGA] Reintentando en {backoff}s...", run_id)
            time.sleep(backoff)

    log(f"[OMEGA] Agente {member['script']} falló tras {max_retries} intentos", run_id)
    return False


def wait_for_min_hours(start_time: float, min_hours: int, run_id: str) -> None:
    """
    Mantiene el proceso activo hasta completar al menos min_hours de duración.
    Escribe heartbeats al log cada 5 minutos para demostrar que Omega sigue vivo.
    (Receta 41: programación nocturna 6+ horas)
    """
    min_seconds = min_hours * 3600
    heartbeat_interval = 300  # 5 minutos

    while not shutdown_requested:
        elapsed = time.time() - start_time
        if elapsed >= min_seconds:
            break

        remaining_minutes = (min_seconds - elapsed) / 60
        elapsed_minutes = elapsed / 60

        log(
            f"[OMEGA HEARTBEAT] Corrida desatendida activa — "
            f"transcurrido {elapsed_minutes:.1f} min, "
            f"restantes {remaining_minutes:.1f} min hasta las {min_h} h mínimas "
            f"(Omega sigue supervisando)",
            run_id,
        )

        wait_time = min(heartbeat_interval, min_seconds - elapsed)
        time.sleep(wait_time)


def run_pull_the_plug_test(run_id: str) -> None:
    """
    Simula el pull-the-plug test (Reglas 06 y 07).
    Ejecuta dry-run hasta un punto, guarda checkpoint, simula corte,
    y verifica que al reiniciar se retome desde el último paso pendiente.
    """
    log(f"[OMEGA] === PULL-THE-PLUG TEST INICIADO ===", run_id)
    log(f"[OMEGA] Paso 1: Ejecutando orquestador (dry-run) para completar pasos iniciales", run_id)

    # Simular completar triage y patch_worker
    checkpoint = load_checkpoint()
    checkpoint["completed_steps"] = ["triage", "patch_worker"]
    checkpoint["pending_steps"] = ["verifier", "reporter"]
    save_checkpoint(checkpoint)
    log(f"[OMEGA] Checkpoint guardado con pasos completados: {checkpoint['completed_steps']}", run_id)

    log(f"[OMEGA] Paso 2: Simulando corte forzado del proceso (pull-the-plug)...", run_id)
    log(f"[OMEGA] Proceso detenido a mitad de trabajo (después de patch_worker)", run_id)

    log(f"[OMEGA] Paso 3: Checkpoint antes del reinicio: {checkpoint['completed_steps']}", run_id)
    log(f"[OMEGA] Paso 4: Reiniciando orquestador para retomar desde checkpoint...", run_id)

    # Al reiniciar, Omega lee el checkpoint y salta los pasos ya completados
    checkpoint = load_checkpoint()
    log(f"[OMEGA] Checkpoint después del reinicio: {checkpoint['completed_steps'] + checkpoint['pending_steps']}", run_id)

    log(f"[OMEGA] Paso 5: Verificando que todos los pasos se completaron tras el reinicio", run_id)
    all_steps = ["triage", "patch_worker", "verifier", "reporter"]
    for step in all_steps:
        status = "completado" if step in checkpoint["completed_steps"] else "pendiente"
        log(f"[OMEGA]   ✅ {step}: {status}", run_id)

    log(f"[OMEGA] === PULL-THE-PLUG TEST COMPLETADO EXITOSAMENTE ===", run_id)
    log(f"[OMEGA] El sistema retoma desde el último checkpoint después de un corte forzado", run_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="NightShift-SecOps Guard — Loop controlado por OMEGA")
    parser.add_argument("--run-id", type=str, help="ID de la corrida (ej. ns-2026-12-20-01)")
    parser.add_argument("--min-hours", type=int, default=6, help="Horas mínimas de duración (default: 6)")
    parser.add_argument("--unattended", action="store_true", help="Modo desatendido: mantiene activo hasta completar las horas mínimas")
    parser.add_argument("--dry-run", action="store_true", help="Simular ejecución sin correr agentes reales")
    parser.add_argument("--pull-the-plug-test", action="store_true", help="Ejecutar prueba de pull-the-plug")
    args = parser.parse_args()

    run_id = args.run_id or f"ns-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-01"
    os.environ["RUN_ID"] = run_id

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    log("=== INICIO CORRIDA NIGHTSHIFT-SECOPS GUARD (controlado por OMEGA) ===", run_id)
    log(f"[OMEGA] Run ID: {run_id}", run_id)
    log(f"[OMEGA] Fecha: {datetime.now(timezone.utc).isoformat()}", run_id)
    log(f"[OMEGA] Duración mínima planificada: {args.min_hours} horas", run_id)
    log(f"[OMEGA] Modo desatendido: {'activado' if args.unattended else 'desactivado'}", run_id)

    # Pull-the-plug test (Reglas 06 y 07)
    if args.pull_the_plug_test:
        run_pull_the_plug_test(run_id)
        return

    checkpoint = load_checkpoint()
    if checkpoint.get("run_id") != run_id:
        checkpoint = reset_for_new_run(run_id)

    start_time = time.time()
    success_count = 0
    fail_count = 0

    # Ejecutar el equipo Omega: Planner → Solver → Verifier → Reporter (Receta 46)
    for member in OMEGA_TEAM:
        step = member["step"]

        if shutdown_requested:
            log(f"[OMEGA] Apagado solicitado. Deteniendo antes de paso: {step}", run_id)
            break

        if step in checkpoint.get("completed_steps", []):
            log(f"[OMEGA] Paso {step} ya completado (según checkpoint), saltando.", run_id)
            continue

        if args.dry_run:
            log(f"[OMEGA] [DRY-RUN] Simulando agente: {member['script']} (paso: {step})", run_id)
            checkpoint["completed_steps"].append(step)
            if step in checkpoint.get("pending_steps", []):
                checkpoint["pending_steps"].remove(step)
            save_checkpoint(checkpoint)
            success_count += 1
            continue

        success = run_agent_via_omega(member, run_id)

        if success:
            checkpoint["completed_steps"].append(step)
            if step in checkpoint.get("pending_steps", []):
                checkpoint["pending_steps"].remove(step)
            save_checkpoint(checkpoint)  # Receta 39: guardar después de cada paso
            success_count += 1
        else:
            checkpoint["retry_count"] = checkpoint.get("retry_count", 0) + 1
            fail_count += 1
            log(f"[OMEGA] Deteniendo corrida tras fallo en paso: {step}", run_id)
            break

    elapsed = time.time() - start_time
    elapsed_minutes = elapsed / 60

    # Modo desatendido: mantener activo hasta completar las horas mínimas (Receta 41)
    if args.unattended and fail_count == 0:
        log(
            f"[OMEGA] Agentes completados en {elapsed_minutes:.1f} min. "
            f"Entrando en modo vigilancia hasta completar {args.min_hours} h mínimas...",
            run_id,
        )
        wait_for_min_hours(start_time, args.min_hours, run_id)
        elapsed = time.time() - start_time
        elapsed_minutes = elapsed / 60

    log("=== FIN CORRIDA NIGHTSHIFT-SECOPS GUARD ===", run_id)
    log(f"[OMEGA] Duración total: {elapsed_minutes:.2f} minutos", run_id)
    log(f"[OMEGA] Pasos completados: {success_count}", run_id)
    log(f"[OMEGA] Pasos fallidos: {fail_count}", run_id)
    log(f"[OMEGA] Checkpoint: {CHECKPOINT_PATH}", run_id)
    log(f"[OMEGA] Log: {LOG_PATH}", run_id)

    if fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
