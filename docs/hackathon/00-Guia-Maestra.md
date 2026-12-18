---
title: Night Shift Hackathon - Guía Maestra
date: 2026-12-17
deadline: 2026-12-23T23:59:00+05:30
status: en-progreso
tags:
  - hackathon
  - agents
  - wemakedevs
  - sonar
  - future-agi
  - secops
  - ciberseguridad
project: NightShift-SecOps-Guard
---

# Night Shift Hackathon (WeMakeDevs)

## Resumen ejecutivo
- **Ventana:** 17–23 dic 2026 (cierre de entregas: 23 dic, 23:59 IST).
- **Modalidad:** Remoto, gratuito, individual o equipos de hasta 4 personas.
- **Reto central:** Construir un pequeño equipo de agentes de IA que ejecute tareas tediosas de ingeniería mientras duermes, con trazabilidad, recuperación ante fallos y verificación de calidad.
- **Patrocinadores:** Sonar y Future AGI.
- **Premios:** $5,000 USD + AirPods 5 al mejor *morning report* + teclado Keychron al mejor post en redes + sorteo Apple HomeView.

## Stack oficial
| Herramienta | Rol | Formato |
| :--- | :--- | :--- |
| **Omega** (Future AGI) | Orquestación, *handoffs*, programación nocturna y *resume* tras caídas | CLI npm / cliente Python |
| **Tirion** (Sonar) | Escritura y ejecución de tareas de código (modo headless o vía MCP) | CLI / MCP |
| **SonarQube Cloud / MCP Server** | Análisis estático y *quality gates* | Cloud + MCP |

## Idea seleccionada: NightShift-SecOps Guard
Enfoque: ciberseguridad automatizada de noche.

1. **Triage de Seguridad (Omega):** Escanea PRs, ramas activas y dependencias en busca de vulnerabilidades comunes, secretos expuestos y CVEs; prioriza por severidad.
2. **Patch Worker de Seguridad (Tirion headless):** Aplica parches mínimos aislados en rama separada para cerrar vulnerabilidades o eliminar secretos expuestos.
3. **Quality Gate de Seguridad (SonarQube MCP):** Aprueba solo si confirma **0 vulnerabilidades nuevas** y `quality_gate: PASSED`.
4. **Morning Brief:** Reporte ejecutivo con antes/después de riesgo, vulnerabilidades cerradas y bloqueos para revisión humana.

## Checkpoints operativos
- [ ] Validar instalación de Omega, Tirion y proyecto en SonarQube Cloud.
- [ ] Probar corte forzado y reanudación desde el último *checkpoint*.
- [ ] Definir umbrales de vulnerabilidad (0 nuevas críticas/altas) y reglas de bloqueo.
- [ ] Generar `runs/night-shift.log` y borrador del *morning report*.
- [ ] Publicar post en redes con estrategia SEO (ver [[03-SEO-Posicionamiento]]).
- [ ] Grabar demo E2E y enviar antes del cierre.

## Enlaces relacionados
- [[01-Arquitectura-SecOps-Guard]]
- [[02-Checkpoints-y-Guardrails-SecOps]]
- [[03-SEO-Posicionamiento]]
- [[runs/morning-report-template]]
