---
title: Checkpoints y Guardrails SecOps
date: 2026-12-17
status: diseño
tags:
  - hackathon
  - guardrails
  - resiliencia
  - nightshift
  - secops
  - ciberseguridad
parent: "[[00-Guia-Maestra]]"
---

# Checkpoints y Guardrails — NightShift-SecOps Guard

## Propósito
Definir los límites automáticos que evitan que el agente de seguridad nocturo exponga datos, rompa producción o introduzca nuevas vulnerabilidades, y el protocolo para retomar tras una caída forzada.

## 1. Guardrails de seguridad (reglas de bloqueo)

### Quality Gate de SonarQube (enfoque seguridad)
- `quality_gate` debe ser `PASSED` antes de abrir PR o notificar.
- **Bloqueo automático y permanente** si: `new_vulnerabilities > 0` o `new_bugs > 0` en código de seguridad.
- **Bloqueo temporal / revisión humana** si: `new_code_smells > 3` o `security_hotspots > 0`.

### Límites de diff (Tirion)
- `max_lines_changed`: **40 líneas por tarea de seguridad**.
- `allow_new_deps`: `false` por defecto. Nunca se añaden dependencias nuevas sin aprobación humana.
- Solo se pueden modificar los archivos listados en `target_files`; ningún archivo fuera del alcance.
- Nunca se pueden tocar archivos de configuración de producción (`.env`, `config.prod.yaml`, claves de despliegue) salvo para eliminar un secreto expuesto bajo estricta supervisión.

### Riesgo y tipo de tarea
- Solo se aceptan tareas `vulnerability_patch`, `secret_removal` y `dependency_bump` de severidad `high`, `medium` o `low`.
- Tareas con `severity: critical` en lógica de negocio van directamente a `requiere_revision_humana`.

## 2. Matriz de decisiones (SecOps)

| Resultado SonarQube | Nuevas vulnerabilidades | Límites de diff | Acción |
| :--- | :--- | :--- | :--- |
| `PASSED` | 0 | Dentro de límites | Crear PR automático de seguridad |
| `PASSED` | 0 | Excede `max_lines_changed` | Bloquear + reporte humano |
| `FAILED` | > 0 | Cualquiera | Rechazar parche, notificar inmediatamente |
| `PASSED` | 0 | Dentro de límites | Pero `security_hotspots > 0` → revisión humana |

## 3. Checkpoint y recuperación ante caídas

### Archivo: `state/checkpoint.json`
```json
{
  "run_id": "ns-2026-12-17-01",
  "completed_steps": ["triage", "patch_worker"],
  "pending_steps": ["verifier", "reporter"],
  "active_task_id": "cve-2026-1234",
  "retry_count": 1,
  "updated_at": "2026-12-17T03:13:00Z"
}
```

### Protocolo de resume
1. Al iniciar cada paso, Omega escribe el paso actual en `checkpoint.json`.
2. Si el proceso muere, al reiniciar Omega lee `completed_steps` y salta todo lo ya hecho.
3. `retry_count` se incrementa por fallo; si llega a **3**, la tarea se mueve a `requiere_revision_humana`.
4. `updated_at` debe actualizarse en cada transición de paso.
5. Si el corte ocurre durante `patch_worker`, al reiniciar se debe verificar que la rama aislada no quede en estado intermedio; de lo contrario, descartarla y regenerar el parche.

## 4. Pruebas de caída forzada (Chaos tests SecOps)

Antes del cierre del hackathon, validar cada escenario:

- [ ] **Corte en `triage`:** matar proceso tras detectar vulnerabilidad. Al reiniciar, debe retomar desde `triage` sin perder el hallazgo.
- [ ] **Corte en `patch_worker`:** interrumpir durante ejecución de Tirion en rama aislada. Al reiniciar, debe limpiar la rama intermedia y regenerar el parche o reutilizar el `commit_sha` si es válido.
- [ ] **Corte en `verifier`:** caída justo antes de la respuesta de SonarQube. Debe volver a consultar el gate, **nunca asumir aprobado**.
- [ ] **Corte en `reporter`:** fallo al generar el morning report. Debe reutilizar `runs/night-shift.log` y volver a generar el reporte.
- [ ] **Fallo de proveedor (Tirion/SonarQube caído):** activar fallback, incrementar `retry_count` y notificar en el reporte matutino con el motivo.
- [ ] **Secreto expuesto detectado:** detener ejecución automática y escalar a humano inmediatamente (no parchear automáticamente claves de producción).

## 5. Logs y trazabilidad de seguridad

- `runs/night-shift.log`: bitácora cronológica de cada paso, timestamp y resultado.
- Cada entrada debe incluir: `HH:MM`, `componente`, `evento`, `run_id`, `task_id`, `severidad`.

Ejemplo:
```log
02:14 triage     12 PRs y ramas analizados, 3 vulnerabilidades detectadas (1 high, 2 medium)
02:41 patch      cve-2026-1234 parcheado (+10/-4 líneas), tests de seguridad pasados
03:12 system     proceso interrumpido en paso verifier
03:13 system     retomado desde state/checkpoint.json (intento 1/2)
05:47 sonarqube  quality gate: PASSED | new_vulnerabilities: 0
06:15 report     morning report de seguridad generado
```

## 6. Configuración sugerida (`omega.config.yaml` fragmento)

```yaml
nightshift:
  project: secops-guard
  max_lines_changed: 40
  allow_new_deps: false
  max_retries: 3
  require_zero_new_vulns: true
  block_on_security_hotspots: true
  checkpoint_path: state/checkpoint.json
  log_path: runs/night-shift.log
  notify_channel: "#secops-alerts"
```

## Enlaces relacionados
[[00-Guia-Maestra]]

[[01-Arquitectura-SecOps-Guard]]

[[03-SEO-Posicionamiento]]

[[runs/morning-report-template]]
