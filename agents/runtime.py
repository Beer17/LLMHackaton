"""Runtime compartido para supervisar agentes y persistir checkpoints.

Concentra la lógica que antes estaba duplicada entre ``main.py``,
``orchestrator.py`` y los scripts de demostración: ejecución supervisada de
subprocesos, reintentos con backoff, heartbeats y avance del checkpoint.
"""

import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional, Sequence

try:
    from .common import (
        append_log,
        default_checkpoint,
        load_checkpoint,
        save_checkpoint,
    )
except ImportError:  # pragma: no cover - ejecución como script suelto
    from common import (  # type: ignore[no-redef]
        append_log,
        default_checkpoint,
        load_checkpoint,
        save_checkpoint,
    )

DEFAULT_AGENTS_DIR = Path("agents")


@dataclass(frozen=True)
class RunConfig:
    """Configuración inmutable de una corrida supervisada."""

    run_id: str
    log_path: Path
    checkpoint_path: Path
    label: str = ""
    agents_dir: Path = DEFAULT_AGENTS_DIR
    max_retries: int = 3
    timeout: Optional[float] = None
    dry_run: bool = False
    wait_seconds: Optional[Callable[[dict], int]] = None


def log_message(log_path: Path, run_id: str, message: str) -> None:
    """Escribe una entrada en el log nocturno y la refleja en stdout."""
    entry = append_log(log_path, run_id, message)
    print(entry, end="")


def load_state(checkpoint_path: Path, run_id: str, steps: Iterable[str]) -> dict:
    """Carga el checkpoint existente o crea uno nuevo."""
    checkpoint = load_checkpoint(checkpoint_path)
    return checkpoint if checkpoint else default_checkpoint(run_id, steps)


def save_state(checkpoint: dict, checkpoint_path: Path) -> None:
    """Persiste el checkpoint en disco."""
    save_checkpoint(checkpoint, checkpoint_path)


def reset_state(run_id: str, steps: Iterable[str], checkpoint_path: Path) -> dict:
    """Reinicia el checkpoint para una corrida nueva."""
    checkpoint = default_checkpoint(run_id, steps)
    save_state(checkpoint, checkpoint_path)
    return checkpoint


def run_agent_script(script_name: str, step_name: str, config: RunConfig) -> bool:
    """Ejecuta un agente como subproceso supervisado (sin involucrar un shell)."""
    script_path = config.agents_dir / script_name

    if not script_path.exists():
        log_message(
            config.log_path,
            config.run_id,
            f"{config.label}Agente {script_name} no encontrado en {script_path}. "
            f"Saltando paso {step_name}.",
        )
        return False

    log_message(
        config.log_path,
        config.run_id,
        f"{config.label}Iniciando agente: {script_name} (paso: {step_name})",
    )

    for attempt in range(1, config.max_retries + 1):
        try:
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=config.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            log_message(
                config.log_path,
                config.run_id,
                f"{config.label}Agente {script_name} timeout "
                f"(intento {attempt}/{config.max_retries})",
            )
        except (OSError, ValueError, RuntimeError) as error:
            log_message(
                config.log_path,
                config.run_id,
                f"{config.label}Agente {script_name} error inesperado: {error}",
            )
        else:
            if result.returncode == 0:
                log_message(
                    config.log_path,
                    config.run_id,
                    f"{config.label}Agente {script_name} completado "
                    f"(intento {attempt}/{config.max_retries})",
                )
                _log_stdout(result.stdout, script_name, config)
                return True
            log_message(
                config.log_path,
                config.run_id,
                f"{config.label}Agente {script_name} falló "
                f"(intento {attempt}/{config.max_retries}): {result.stderr.strip()}",
            )

        if attempt < config.max_retries:
            backoff = 2**attempt
            log_message(
                config.log_path,
                config.run_id,
                f"{config.label}Reintentando en {backoff}s...",
            )
            time.sleep(backoff)

    log_message(
        config.log_path,
        config.run_id,
        f"{config.label}Agente {script_name} falló tras {config.max_retries} intentos",
    )
    return False


def _log_stdout(stdout: Optional[str], script_name: str, config: RunConfig) -> None:
    """Reenvía la salida del agente al log nocturno."""
    if not stdout:
        return
    for line in stdout.strip().splitlines():
        log_message(
            config.log_path,
            config.run_id,
            f"  {config.label}{script_name}: {line}",
        )


def wait_for_min_hours(
    start_time: float,
    min_hours: int,
    config: RunConfig,
    should_stop: Optional[Callable[[], bool]] = None,
) -> None:
    """Mantiene la corrida viva hasta cumplir las horas mínimas."""
    min_seconds = min_hours * 3600
    heartbeat_interval = 300

    while should_stop is None or not should_stop():
        elapsed = time.time() - start_time
        if elapsed >= min_seconds:
            break

        remaining_minutes = (min_seconds - elapsed) / 60
        elapsed_minutes = elapsed / 60
        log_message(
            config.log_path,
            config.run_id,
            f"{config.label}[HEARTBEAT] Corrida desatendida activa — "
            f"transcurrido {elapsed_minutes:.1f} min, "
            f"restantes {remaining_minutes:.1f} min hasta las {min_hours} h mínimas",
        )
        wait_time = min(heartbeat_interval, min_seconds - elapsed)
        time.sleep(wait_time)


def run_steps(
    steps: Sequence[dict],
    checkpoint: dict,
    config: RunConfig,
) -> tuple[int, int]:
    """Ejecuta una secuencia de agentes respetando el checkpoint.

    Devuelve ``(pasos_completados, pasos_fallidos)``.
    """
    success_count = 0
    fail_count = 0

    for index, step in enumerate(steps):
        step_name = step["step"]

        if step_name in checkpoint.get("completed_steps", []):
            log_message(
                config.log_path,
                config.run_id,
                f"{config.label}Paso {step_name} ya completado, saltando.",
            )
            continue

        if config.dry_run:
            log_message(
                config.log_path,
                config.run_id,
                f"{config.label}[DRY-RUN] Simulando agente: {step['script']} "
                f"(paso: {step_name})",
            )
            _mark_completed(checkpoint, step_name, config.checkpoint_path)
            success_count += 1
            continue

        if run_agent_script(step["script"], step_name, config):
            _mark_completed(checkpoint, step_name, config.checkpoint_path)
            success_count += 1
        else:
            checkpoint["retry_count"] = checkpoint.get("retry_count", 0) + 1
            save_state(checkpoint, config.checkpoint_path)
            fail_count += 1
            log_message(
                config.log_path,
                config.run_id,
                f"{config.label}Deteniendo corrida tras fallo en paso: {step_name}",
            )
            break

        if config.wait_seconds is not None and index < len(steps) - 1:
            wait = config.wait_seconds(step)
            if wait > 0:
                log_message(
                    config.log_path,
                    config.run_id,
                    f"{config.label}Esperando {wait}s antes del siguiente paso...",
                )
                time.sleep(wait)

    return success_count, fail_count


def _mark_completed(checkpoint: dict, step_name: str, checkpoint_path: Path) -> None:
    """Marca un paso como completado y elimina su pendiente."""
    checkpoint.setdefault("completed_steps", []).append(step_name)
    pending = checkpoint.get("pending_steps", [])
    if step_name in pending:
        pending.remove(step_name)
    save_state(checkpoint, checkpoint_path)
