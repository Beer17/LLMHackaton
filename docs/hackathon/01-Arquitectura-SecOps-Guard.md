---
title: Arquitectura NightShift-SecOps Guard
date: 2026-12-17
status: diseño
tags:
  - hackathon
  - arquitectura
  - multi-agente
  - nightshift
  - secops
  - ciberseguridad
parent: "[[00-Guia-Maestra]]"
---

# Arquitectura: NightShift-SecOps Guard

## Flujo de ejecución

1. **Omega (Orquestador / Triage de Seguridad):** Escanea PRs abiertos, ramas activas y dependencias; detecta vulnerabilidades, secretos expuestos y CVEs; selecciona tareas de bajo riesgo y persiste el estado tras cada paso.
2. **Tirion (Worker headless de seguridad):** Ejecuta la corrección mínima en una rama aislada (ej. eliminar secreto, actualizar dependencia vulnerable, parchear CVE) y devuelve el *diff* junto con el resultado de tests de seguridad.
3. **SonarQube Cloud / MCP (Verifier de seguridad):** Evalúa el *diff* y los *quality gates*; aprueba solo si hay **0 vulnerabilidades nuevas** y el gate es `PASSED`.
4. **Omega (Reporter de seguridad):** Consolida logs, reintentos, antes/después de riesgo y genera `runs/morning-report-YYYY-MM-DD.md`.

## Estructura del repositorio

```text
nightshift-secops-guard/
├── agents/
│   ├── triage.py          # Detección y priorización de vulnerabilidades (Omega)
│   ├── patch_worker.py    # Wrapper CLI/headless para Tirion (parches de seguridad)
│   ├── verifier.py        # Consulta SonarQube MCP Server (quality gate de seguridad)
│   └── reporter.py        # Genera night-shift.log y Morning Report de seguridad
├── state/
│   └── checkpoint.json    # Estado persistente para resume ante caídas
├── runs/
│   ├── night-shift.log
│   └── morning-report-template.md
└── omega.config.yaml
```

## Contratos de entrada y salida (JSON)

### 1. Omega → Tirion (`task_spec.json`)
Entrada que define el alcance máximo permitido para el parche de seguridad:

```json
{
  "run_id": "ns-2026-12-17-01",
  "task_id": "cve-2026-1234",
  "type": "vulnerability_patch | secret_removal | dependency_bump",
  "severity": "high | medium | low",
  "repo": "org/proyecto",
  "branch": "nightshift/secops/cve-2026-1234",
  "target_files": [
    "src/auth/utils.py",
    "package.json"
  ],
  "constraints": {
    "max_lines_changed": 40,
    "allow_new_deps": false,
    "timeout_seconds": 300,
    "require_zero_new_vulns": true
  }
}
```

### 2. Tirion → Omega / Verifier (`patch_result.json`)
Salida del worker tras intentar la corrección de seguridad:

```json
{
  "run_id": "ns-2026-12-17-01",
  "task_id": "cve-2026-1234",
  "status": "patched | failed | skipped",
  "commit_sha": "a1b2c3d",
  "lines_changed": 14,
  "tests_passed": true,
  "vulnerabilities_fixed": 1,
  "secrets_removed": 0,
  "summary": "Se actualizó lodash de 4.17.20 a 4.17.21 para cerrar CVE-2026-1234",
  "error": null
}
```

### 3. Verifier (SonarQube MCP) → Omega (`gate_result.json`)
Evaluación del quality gate de seguridad antes de abrir PR o notificar:

```json
{
  "run_id": "ns-2026-12-17-01",
  "task_id": "cve-2026-1234",
  "quality_gate": "PASSED | FAILED",
  "new_bugs": 0,
  "new_vulnerabilities": 0,
  "new_code_smells": 1,
  "coverage_on_new_code": 88.5,
  "blocking_reasons": [],
  "security_hotspots": 0
}
```

### 4. Checkpoint y recuperación (`state/checkpoint.json`)
Si el proceso muere en el paso 3, Omega lee este archivo y retoma desde el último `completed_step`:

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

## Enlaces relacionados
[[00-Guia-Maestra]]

[[02-Checkpoints-y-Guardrails-SecOps]]

[[03-SEO-Posicionamiento]]

[[runs/morning-report-template]]
