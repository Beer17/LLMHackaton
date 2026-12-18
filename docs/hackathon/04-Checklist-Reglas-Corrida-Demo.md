---
title: Checklist de Reglas, Corrida 6h y Demo
date: 2026-12-18
deadline: 2026-12-23T23:59:00+05:30
status: en-progreso
tags:
  - hackathon
  - nightshift
  - checklist
  - demo
parent: "[[00-Guia-Maestra]]"
---

# Checklist de Reglas, Corrida 6h y Video Demo

> **Estado actual:** Hacking activo (17–23 dic 2026).  
> **Cierre de entregas:** 23 de diciembre, 11:59 PM IST.

## 1. Checklist de las 9 reglas del hackathon

- [ ] **Regla 01 — Equipo:** Participación individual o equipo de máximo 4 personas (cada integrante en un solo equipo).
- [ ] **Regla 02 — Ventana de creación:** Todo el código, agentes y el proyecto de SonarQube se crearon **durante** el hackathon (17–23 dic 2026).
- [ ] **Regla 03 — Stack obligatorio:** El proyecto está construido con **Tirion** y los agentes corren sobre **Omega**.
- [ ] **Regla 04 — Repositorio público:** Repo público con licencia *open-source* (ej. `MIT`), `README.md` claro y **cero secretos** en el historial de commits (`.env` en `.gitignore`).
- [ ] **Regla 05 — SonarQube Quality Gate:** La rama `main` pasa el *quality gate* del evento sin modificarlo ni debilitarlo.
- [ ] **Regla 06 — Corrida desatendida (6h+):** Los agentes corrieron sin supervisión durante **al menos 6 horas** durante el hackathon y existe un log verificable (`runs/night-shift.log`).
- [ ] **Regla 07 — Video demo + Feedback form:** Video de **máximo 3 minutos** mostrando Tirion, agentes corriendo y el *pull-the-plug test*. Llenar el *feedback form* al enviar.
- [ ] **Regla 08 — Sin código de terceros/empleo:** No se usó código, datos ni secretos de empleadores o clientes.
- [ ] **Regla 09 — Cero trampas:** Logs reales (sin editar ni simular), demo genuina y proyecto nuevo (sin reciclar).

---

## 2. Plan para la corrida desatendida de 6 horas (`runs/night-shift.log`)

Para que la corrida sea válida y fácil de auditar en la entrega:

1. **Preparación antes de dormir / ausentarse:**
   - Confirmar que el equipo o servidor local **no se suspenda** (desactivar ahorro de energía / usar `tmux` o `nohup`).
   - Verificar espacio en disco, variables de entorno cargadas y conexión a internet estable.
   - Limpiar `runs/night-shift.log` solo al inicio de la corrida real (con *timestamps* UTC o locales consistentes).
2. **Estructura mínima que debe quedar en el log:**
   - Marca de tiempo de inicio y `run_id`.
   - Cada transición de agente (`triage`, `patch_worker`, `verifier`, `reporter`).
   - Guardado de `state/checkpoint.json` tras cada paso.
   - Al menos un evento real de interrupción o reintento (si aplica) y cierre con resumen final.
3. **Verificación a la mañana siguiente:**
   - [ ] Confirmar duración real $\ge$ 6 horas entre la primera y última línea del log.
   - [ ] Revisar que el log no contenga API keys, tokens ni credenciales.
   - [ ] Generar y adjuntar el *Morning Report* en `runs/morning-report-YYYY-MM-DD.md`.
   - [ ] Hacer commit y push del log/reporte limpio (sin secretos) al repo público.

---

## 3. Guion del video demo (máximo 3:00 min)

| Tiempo | Sección | Qué mostrar en pantalla | Qué decir (idea central) |
| :--- | :--- | :--- | :--- |
| **0:00 – 0:25** | **Gancho y problema** | Portada/README + arquitectura rápida de **NightShift-SecOps Guard** | Qué tarea tediosa automatiza tu equipo de agentes mientras duermes y qué stack usa (Omega + Tirion + SonarQube). |
| **0:25 – 1:05** | **Tirion + Omega corriendo** | Terminal o IDE ejecutando Omega; invocación a **Tirion** en modo *headless* generando un parche real | Mostrar cómo Omega orquesta el *handoff* hacia Tirion y cómo se guarda `state/checkpoint.json` en tiempo real. |
| **1:05 – 1:55** | **Pull-the-plug test (obligatorio)** | Matar el proceso manualmente (`Ctrl+C` o `kill -9`), mostrar el estado en `checkpoint.json` y relanzar | Demostrar que el sistema **no empieza desde cero**: detecta el último paso completado y retoma justo donde quedó. |
| **1:55 – 2:35** | **SonarQube + Log de 6h** | Dashboard de SonarQube Cloud (`main` en **PASSED**) + extracto de `runs/night-shift.log` (mostrando inicio y fin $\ge$ 6h) | Confirmar que no se debilitó el *quality gate* y que la corrida nocturna fue real y trazable. |
| **2:35 – 2:55** | **Morning Report y cierre** | Vista del `morning-report.md` generado + link al repo público | Qué se resolvió, qué quedó bloqueado para revisión humana y cierre limpio antes de los 3:00 min. |

### Checklist rápido antes de grabar
- [ ] Fuente de terminal grande y legible (1080p).
- [ ] Ocultar notificaciones, correos y archivos `.env`.
- [ ] Cronómetro en pantalla o recorte final para asegurar **≤ 3:00 min**.
- [ ] Subir el video (YouTube no listado o plataforma permitida) y probar el enlace en ventana de incógnito.

## Enlaces relacionados
- [[00-Guia-Maestra]]
- [[01-Arquitectura-SecOps-Guard]]
- [[runs/morning-report-template]]
