# 🎬 Guion del Video Demo — NightShift-SecOps Guard

**Duración máxima:** 3:00 minutos  
**Formato:** MP4, 1080p, fuente de terminal grande y legible  
**Plataforma sugerida:** YouTube (no listado), Loom, OBS, o pantalla directa

---

## 📋 Herramientas recomendadas para grabar

| Herramienta | SO | Costo |
| :--- | :--- | :--- |
| **OBS Studio** | Linux/Mac/Windows | Gratis |
| **Loom** | Web/Mac/Windows | Gratis (básico) |
| **QuickTime** | Mac | Gratis (incluido) |
| **Kazam / SimpleScreenRecorder** | Linux | Gratis |

---

## ⏱️ Guion por segundos (total 3:00)

### 0:00 – 0:25 | Gancho y problema (25s)

| Tiempo | Qué mostrar en pantalla | Qué decir |
| :--- | :--- | :--- |
| 0:00–0:05 | Portada del README del repo (GitHub) | "Hola, soy [tu nombre]. Este es NightShift-SecOps Guard, mi proyecto para el Night Shift Hackathon 2026 de WeMakeDevs." |
| 0:05–0:15 | README scroll rápido mostrando los 6 agentes y el stack | "Mientras duermes, un equipo de 6 agentes de IA trabaja por ti: detecta vulnerabilidades, elimina secretos expuestos, aplica parches mínimos y optimiza SEO — todo con trazabilidad y calidad verificada." |
| 0:15–0:25 | Terminal mostrando `omega chat --backend ollama --model qwen3:1.7b` o `echo` | "El stack es Omega de Future AGI para orquestación, Tirion de Sonar para ejecución headless, y SonarQube Cloud para quality gates. Todo de código abierto." |

---

### 0:25 – 1:05 | Tirion + Omega corriendo (40s)

| Tiempo | Qué mostrar en pantalla | Qué decir |
| :--- | :--- | :--- |
| 0:25–0:40 | Ejecutar `python orchestrator.py --run-id ns-2026-12-18-01` en terminal | "Lanzo el orquestador nocturno. El primer agente, Triage de Seguridad, escanea el repo en busca de vulnerabilidades y secretos expuestos." |
| 0:40–0:55 | Mostrar `state/checkpoint.json` actualizándose en tiempo real (abrir en otro panel) | "Omega guarda el estado tras cada paso en `state/checkpoint.json`. Si algo falla, sabemos exactamente dónde retomar." |
| 0:55–1:05 | Mostrar `runs/night-shift.log` con las líneas de progreso | "Cada acción queda registrada en `runs/night-shift.log` para auditoría completa." |

---

### 1:05 – 1:55 | Pull-the-plug test (obligatorio) (50s)

| Tiempo | Qué mostrar en pantalla | Qué decir |
| :--- | :--- | :--- |
| 1:05–1:20 | Ejecutar el orquestador, luego matar el proceso con `Ctrl+C` o `kill -9` | "Ahora hago la prueba de emergencia: detengo el proceso a mitad de trabajo para simular un corte." |
| 1:20–1:35 | Mostrar `state/checkpoint.json` — paso completado hasta `patch_worker` | "Vean: el checkpoint muestra que `triage` y `patch_worker` ya se completaron. No se perdió nada." |
| 1:35–1:55 | Reiniciar `python orchestrator.py --run-id ns-2026-12-18-01` y mostrar que salta directo a `verifier` | "Al reiniciar, Omega retoma justo donde quedó: paso `verifier`. No empieza desde cero. Esto es resiliencia real." |

---

### 1:55 – 2:35 | SonarQube + Log de 6h (40s)

| Tiempo | Qué mostrar en pantalla | Qué decir |
| :--- | :--- | :--- |
| 1:55–2:10 | Dashboard de SonarQube Cloud (pestaña del navegador) mostrando `quality_gate: PASSED` | "El Quality Gate de SonarQube aprobó el cambio: 0 vulnerabilidades nuevas, 0 bugs nuevos. No debilitamos ninguna regla." |
| 2:10–2:25 | Mostrar `runs/night-shift.log` completo con timestamps (inicio y fin ≥ 6h de diferencia) | "El log nocturno muestra que los agentes corrieron desatendidos durante más de 6 horas, con cada transición de agente registrada." |
| 2:25–2:35 | Mostrar `runs/morning-report-2026-12-18.md` generado | "Y al final, el Morning Report consolida todo: qué se resolvió, qué quedó bloqueado, y qué necesita revisión humana." |

---

### 2:35 – 2:55 | Morning Report y cierre (20s)

| Tiempo | Qué mostrar en pantalla | Qué decir |
| :--- | :--- | :--- |
| 2:35–2:45 | Morning Report scroll rápido (resumen ejecutivo + antes/después de riesgo) | "El reporte matutino muestra vulnerabilidades cerradas, secretos eliminados, y métricas SEO mejoradas." |
| 2:45–2:55 | Portada del README + enlace al repo | "Repositorio público en GitHub: Beer17/LLMHackaton. Gracias por ver. ¡Que ganen los mejores agentes nocturnos!" |

---

## ✅ Checklist rápido antes de grabar

- [ ] Fuente de terminal grande y legible (1080p, zoom si es necesario)
- [ ] Ocultar notificaciones, correos, archivos `.env`, credenciales
- [ ] Tener `runs/night-shift.log` ya generado (o generar uno de prueba antes)
- [ ] Tener `state/checkpoint.json` con al menos 2 pasos completados
- [ ] Tener dashboard de SonarQube Cloud listo (o simular con imagen si no está configurado aún)
- [ ] Cronómetro en pantalla o recorte final para asegurar **≤ 3:00 min**
- [ ] Subir el video (YouTube no listado o plataforma permitida) y probar el enlace en ventana de incógnito

---

## 📂 Archivos que deben aparecer en el video

```
runs/
  └── night-shift.log          ← log con ≥ 6h de duración
  └── morning-report-2026-12-18.md  ← reporte matutino
state/
  └── checkpoint.json          ← checkpoint con pasos completados
docs/hackathon/
  └── 04-Checklist-Reglas-Corrida-Demo.md
```

---

## 🎯 Reglas del hackathon que debe cumplir el video

| Regla | Qué mostrar |
| :--- | :--- |
| **Regla 03** | Stack obligatorio: Tirion + Omega + SonarQube |
| **Regla 06** | Corrida desatendida ≥ 6h con log verificable |
| **Regla 07** | Video ≤ 3 min + feedback form + pull-the-plug test |
| **Regla 05** | SonarQube quality gate PASSED sin debilitarlo |
| **Regla 09** | Logs reales, sin editar ni simular |

---

## 📤 Entrega final

Antes del **23 de diciembre de 2026, 23:59 IST**, entregar en la página del hackathon de WeMakeDevs:

1. ✅ Repositorio público: https://github.com/Beer17/LLMHackaton.git
2. ✅ Enlace al proyecto en SonarQube Cloud
3. ✅ Video demo (máx 3 min) — subir y compartir enlace
4. ✅ Feedback form del hackathon
5. ✅ Posts en X y LinkedIn (opcional, para premio Keychron)

---

<FollowUp label="¿Quieres que cree también un storyboard visual o una plantilla de presentación (diapositivas) para acompañar el video?"/>