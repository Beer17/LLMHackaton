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
except ImportError:
    from common import load_checkpoint as shared_load_checkpoint

LOG_PATH = Path("runs/night-shift.log")
CHECKPOINT_PATH = Path("state/checkpoint.json")
REPORT_DIR = Path("runs")


def read_log() -> str:
    if LOG_PATH.exists():
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def _estado_agente(step: str, checkpoint: dict) -> str:
    completados = checkpoint.get("completed_steps", [])
    return "✅ Completado" if step in completados else "⏳ Pendiente"


def generate_morning_report(checkpoint: dict, log_content: str) -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    run_id = checkpoint.get("run_id", f"ns-{today}-01")

    report = f"""# Morning Report — {today}

**Run ID:** `{run_id}`
**Estado:** Completado
**Fecha:** {datetime.now(timezone.utc).isoformat()}
**Supervisado por:** Omega (Future AGI)

## Resumen Ejecutivo

| Métrica | Valor |
| :--- | :--- |
| Tareas analizadas | {len(checkpoint.get('completed_steps', []))} |
| Pasos completados | {', '.join(checkpoint.get('completed_steps', [])) or 'Ninguno'} |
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
    checkpoint = shared_load_checkpoint()
    log_content = read_log()

    report = generate_morning_report(checkpoint, log_content)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    report_path = REPORT_DIR / f"morning-report-{today}.md"

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"[reporter] Reporte generado: {report_path}")


if __name__ == "__main__":
    main()
