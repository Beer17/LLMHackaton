# Integración con Obsidian (Vault)

## Estructura sugerida en tu bóveda

```
Vault/
├── Hackathons/
│   └── NightShift-2026/
│       ├── 00-Guia-Maestra.md
│       ├── 01-Arquitectura-SecOps-Guard.md
│       ├── 02-Checkpoints-y-Guardrails-SecOps.md
│       ├── 03-SEO-Posicionamiento.md
│       ├── 04-Checklist-Reglas-Corrida-Demo.md
│       └── runs/
│           ├── night-shift.log
│           └── morning-report-YYYY-MM-DD.md
```

## Sincronización automática

Para sincronizar los logs y reportes del repositorio con Obsidian:

```bash
# Copiar logs generados a tu vault de Obsidian
cp runs/night-shift.log ~/Vault/Hackathons/NightShift-2026/runs/
cp runs/morning-report-*.md ~/Vault/Hackathons/NightShift-2026/runs/
```

## Plugins recomendados de Obsidian

| Plugin | Propósito |
| :--- | :--- |
| Dataview | Consultar y filtrar logs y reportes por fecha |
| Tasks | Gestionar tareas pendientes de los agentes |
| Templater | Generar plantillas de morning report |
| Git | Hacer commit/push de cambios desde Obsidian |

## Enlaces internos recomendados

- `[[00-Guia-Maestra]]` — Contexto del hackathon
- `[[01-Arquitectura-SecOps-Guard]]` — Arquitectura de agentes
- `[[02-Checkpoints-y-Guardrails-SecOps]]` — Guardrails y recuperación
- `[[03-SEO-Posicionamiento]]` — Estrategia SEO
- `[[04-Checklist-Reglas-Corrida-Demo]]` — Checklist y demo
- `[[runs/morning-report-template]]` — Template de reporte
