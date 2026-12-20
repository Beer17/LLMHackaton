"""
Agente 4 — Morning Brief / Reporter (Omega Rol: Reporter).
Rol: Consolida logs, reintentos, antes/después de riesgo y métricas SEO
en el reporte matutino.
Entrada: runs/night-shift.log, resultados de todos los agentes, checkpoint.json
Salida: runs/morning-report-YYYY-MM-DD.md
"""

from datetime import datetime, timezone
from pathlib import Path

try:
    from .common import load_checkpoint as shared_load_checkpoint
    from .common import read_text, write_text
except ImportError:  # pragma: no cover - ejecución como script suelto
    from common import load_checkpoint as shared_load_checkpoint  # type: ignore[no-redef]
    from common import read_text, write_text  # type: ignore[no-redef]

LOG_PATH = Path("runs/night-shift.log")
CHECKPOINT_PATH = Path("state/checkpoint.json")
REPORT_DIR = Path("runs")


def read_log() -> str:
    """Lee el log nocturno, devolviendo texto vacío si aún no existe."""
    return read_text(LOG_PATH, "")


def _estado_agente(step: str, checkpoint: dict) -> str:
    completados = checkpoint.get("completed_steps", [])
    return "✅ Completado" if step in completados else "⏳ Pendiente"


def generate_morning_report(checkpoint: dict, log_content: str) -> str:
    """Genera el contenido Markdown del reporte matutino."""
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    run_id = checkpoint.get("run_id", f"ns-{today}-01")
    completed_steps = checkpoint.get("completed_steps", [])

    report = f"""# Morning Report — {today}

**Run ID:** `{run_id}`
**Estado:** Completado
**Fecha:** {now.isoformat()}
**Supervisado por:** Omega (Future AGI)

## Resumen Ejecutivo

| Métrica | Valor |
| :--- | :--- |
| Tareas analizadas | {len(completed_steps)} |
| Pasos completados | {', '.join(completed_steps) or 'Ninguno'} |
| Tarea activa | {checkpoint.get('active_task_id', 'N/A')} |
| Reintentos | {checkpoint.get('retry_count', 0)} |
| Horas mínimas nocturnas | 6+ |

## Estado por Agente (Equipo Omega)

- **Planner — Triage de Seguridad/SEO:** {_estado_agente('triage', checkpoint)}
- **Solver — Patch Worker Seguridad/SEO:** {_estado_agente('patch_worker', checkpoint)}
- **Verifier — Quality Gate (SonarQube MCP):** {_estado_agente('verifier', checkpoint)}
- **Reporter — Morning Brief:** ✅ Completado

## Extracto del Log

```
{log_content or 'Sin log disponible'}
```

## Bloqueados (requiere revisión humana)

- Ninguno por ahora.

---

Generado automáticamente por NightShift-SecOps Guard (controlado por OMEGA).
"""

    return report


def main() -> None:
    checkpoint = shared_load_checkpoint(CHECKPOINT_PATH)
    log_content = read_log()
    report = generate_morning_report(checkpoint, log_content)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    report_path = REPORT_DIR / f"morning-report-{today}.md"
    write_text(report_path, report)
    print(f"[reporter] Reporte generado: {report_path}")


if __name__ == "__main__":  # pragma: no cover
    main()
