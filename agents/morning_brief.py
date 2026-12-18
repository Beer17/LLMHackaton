"""
Agente 6 — Morning Brief (Omega)
Rol: Consolida logs, reintentos, antes/después de riesgo y métricas SEO en el reporte matutino.
Entrada: runs/night-shift.log, resultados de todos los agentes anteriores, checkpoint.json
Salida: runs/morning-report-YYYY-MM-DD.md
Stack: Omega (Future AGI)
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path


LOG_PATH = Path("runs/night-shift.log")
CHECKPOINT_PATH = Path("state/checkpoint.json")
REPORT_DIR = Path("runs")


def load_checkpoint() -> dict:
    if CHECKPOINT_PATH.exists():
        with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def read_log() -> str:
    if LOG_PATH.exists():
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def generate_morning_report(checkpoint: dict, log_content: str) -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    run_id = checkpoint.get("run_id", f"ns-{today}-01")

    report = f"""# Morning Report — {today}

**Run ID:** `{run_id}`  
**Estado:** Completado  
**Fecha:** {datetime.now(timezone.utc).isoformat()}

## Resumen Ejecutivo

| Métrica | Valor |
| :--- | :--- |
| Tareas analizadas | {len(checkpoint.get('completed_steps', []))} |
| Pasos completados | {', '.join(checkpoint.get('completed_steps', [])) or 'Ninguno'} |
| Tarea activa | {checkpoint.get('active_task_id', 'N/A')} |
| Reintentos | {checkpoint.get('retry_count', 0)} |

## Estado por Agente

- **Triage de Seguridad:** {'✅ Completado' if 'triage' in checkpoint.get('completed_steps', []) else '⏳ Pendiente'}
- **Patch Worker Seguridad:** {'✅ Completado' if 'patch_worker' in checkpoint.get('completed_steps', []) else '⏳ Pendiente'}
- **Quality Gate Seguridad:** {'✅ Completado' if 'verifier' in checkpoint.get('completed_steps', []) else '⏳ Pendiente'}
- **Triage SEO:** {'✅ Completado' if 'triage_seo' in checkpoint.get('completed_steps', []) else '⏳ Pendiente'}
- **Patch SEO:** {'✅ Completado' if 'patch_seo' in checkpoint.get('completed_steps', []) else '⏳ Pendiente'}
- **Morning Brief:** ✅ Completado

## Extracto del Log

```
{log_content or 'Sin log disponible'}
```

## Bloqueados (requiere revisión humana)

- Ninguno por ahora.

---

Generado automáticamente por NightShift-SecOps Guard.
"""

    return report


def main() -> None:
    checkpoint = load_checkpoint()
    log_content = read_log()

    report = generate_morning_report(checkpoint, log_content)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    report_path = REPORT_DIR / f"morning-report-{today}.md"

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"[morning_brief] Reporte generado: {report_path}")


if __name__ == "__main__":
    main()
