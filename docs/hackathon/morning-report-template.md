---
title: Morning Report - {{date}}
run_id: ns-secops-{{date}}-01
status: completado
tags:
  - nightshift
  - morning-report
  - secops
  - runs
parent: "[[00-Guia-Maestra]]"
---

# Morning Report — {{date}} (NightShift-SecOps Guard)

> **Ventana de ejecución:** `02:00 – 06:30` | **Estado global:** `PASSED / PARTIAL / FAILED` | **Reanudaciones tras fallo:** `0` | **Nuevas vulnerabilidades introducidas:** `0`

## Resumen ejecutivo de seguridad

| Métrica | Valor |
| :--- | :--- |
| PRs y ramas analizados (Triage) | `0` |
| Vulnerabilidades detectadas | `0` |
| Secretos expuestos encontrados | `0` |
| Parches aplicados (Tirion) | `0` |
| Aprobados por Quality Gate (SonarQube) | `0` |
| Bloqueados / Requieren humano | `0` |
| Tiempo total de ejecución | `00m` |

## 1. Resuelto y listo para revisión (Seguridad)
- [ ] **`CVE-####`** — *Severidad:* `high / medium / low` | *Archivo:* `src/...` | *SonarQube:* `PASSED`
  - **Vulnerabilidad:** Qué riesgo se cerró.
  - **Cambio:** Qué se parcheó y por qué es seguro.
  - **Rama / PR:** `nightshift/secops/CVE-####`
- [ ] **Secreto expuesto** — *Archivo:* `.env / config` | *Acción:* Eliminado de historial / reemplazado por variable de entorno.

## 2. Recuperación y reintentos
- `HH:MM` — **Evento:** Ej. proceso interrumpido en paso `verifier`.
- `HH:MM` — **Acción:** Retomado automáticamente desde `state/checkpoint.json` (intento 1/2).

## 3. Bloqueados (requiere decisión humana)
- **`CVE-####`** — *Motivo:* `quality_gate FAILED` / nuevas vulnerabilidades > 0 / excede `max_lines_changed`.
  - **Detalle:** Qué regla de SonarQube o límite impidió avanzar.
  - **Siguiente paso sugerido:** Revisar manualmente el archivo `...`.

## 4. Antes / Después de riesgo
| Área | Antes de la noche | Después de la noche |
| :--- | :--- | :--- |
| Vulnerabilidades críticas/altas | `N` | `N - X` |
| Secretos expuestos en repo | `N` | `N - Y` |
| Dependencias con CVE | `N` | `N - Z` |

## 5. Extracto de `runs/night-shift.log`
```log
02:14 triage     12 PRs analizados, 3 vulnerabilidades detectadas (1 high, 2 medium)
02:41 patch      CVE-2026-1234 parcheado (+10/-4 líneas), tests de seguridad pasados
03:12 system     proceso interrumpido en paso verifier
03:13 system     retomado desde state/checkpoint.json (intento 1/2)
05:47 sonarqube  quality gate: PASSED | new_vulnerabilities: 0
06:30 report     morning report de seguridad generado

<FollowUp label="¿Quieres que agregue alguna nota adicional, como un README del repositorio o un índice MOC para tu vault de Obsidian?"/>
