# NightShift-SecOps Guard — SEO y Ciberseguridad

Agente autónomo de **CIberseguridad + SEO** para el **Night Shift Hackathon 2026** (WeMakeDevs).
Ejecuta tareas de seguridad y posicionamiento mientras duermes: detecta vulnerabilidades, elimina secretos expuestos, aplica parches mínimos y optimiza contenido para buscadores, todo con trazabilidad, recuperación ante fallos y verificación de calidad.

## 🎯 Propósito

Un pequeño equipo de 6 agentes de IA que trabaja de noche en repositorios de software:

| Agente | Rol | Enfoque | Stack |
| :--- | :--- | :--- | :--- |
| **Triage de Seguridad** | Escanea PRs, ramas y dependencias en busca de vulnerabilidades, secretos expuestos y CVEs | 🔒 Ciberseguridad | Omega |
| **Patch Worker Seguridad** | Aplica parches mínimos aislados para cerrar vulnerabilidades o eliminar secretos | 🔒 Ciberseguridad | Tirion headless |
| **Quality Gate Seguridad** | Aprueba solo si confirma **0 vulnerabilidades nuevas** y `quality_gate: PASSED` | 🔒 Ciberseguridad | SonarQube MCP |
| **Triage SEO** | Audita meta tags, encabezados, alt texts, ARIA y semántica web | 🔍 SEO | Omega |
| **Patch SEO** | Corrige problemas de accesibilidad y SEO en archivos HTML/MD/JS | 🔍 SEO | Tirion headless |
| **Morning Brief** | Reporte ejecutivo con antes/después de riesgo, vulnerabilidades cerradas y métricas SEO | 📊 Ambos | Omega |

## 📁 Estructura del repositorio

```text
haka/
├── README.md
├── LICENSE
├── .gitignore
├── omega.config.yaml.example      # Configuración de Omega (Future AGI)
├── sonar-project.properties.example # Configuración de SonarQube
├── .github/
│   └── workflows/
│       └── nightshift.yml.example # Workflow nocturno de ejemplo
├── agents/
│   ├── triage_security.py         # Agente 1: Triage de seguridad (Omega)
│   ├── patch_worker_security.py   # Agente 2: Patch worker seguridad (Tirion)
│   ├── quality_gate_security.py   # Agente 3: Quality Gate (SonarQube)
│   ├── triage_seo.py              # Agente 4: Triage SEO (Omega)
│   ├── patch_seo.py               # Agente 5: Patch SEO (Tirion)
│   └── morning_brief.py           # Agente 6: Morning Brief (Omega)
├── state/
│   └── checkpoint.example.json    # Estado persistente para resume ante caídas
├── runs/
│   └── .gitkeep                   # Logs nocturnos y morning reports
├── docs/
│   ├── obsidian-links.md          # Referencia a notas del vault de Obsidian
│   └── hackathon/                 # Información del hackathon (subida al repo)
│       ├── 00-Guia-Maestra.md
│       ├── 01-Arquitectura-SecOps-Guard.md
│       ├── 02-Checkpoints-y-Guardrails-SecOps.md
│       ├── 03-SEO-Posicionamiento.md
│       ├── 04-Checklist-Reglas-Corrida-Demo.md
│       └── morning-report-template.md
└── integrations/
    ├── github/
    │   ├── webhook.example.json
    │   └── actions-nightshift.yml.example
    ├── slack/
    │   ├── config.example.json
    │   └── message_templates.example.json
    ├── discord/
    │   └── config.example.json
    ├── notion/
    │   ├── config.example.json
    │   └── databases.example.md
    ├── obsidian/
    │   └── vault-integration.example.md
    ├── sonarqube/
    │   └── config.example.json
    ├── omega/
    │   └── config.example.yaml
    └── tirion/
        └── config.example.json
```

## 📊 Estado de los 7 pasos oficiales del hackathon

| Paso | Descripción | Estado |
| :--- | :--- | :--- |
| **1** | Instalar Tirion | ✅ v0.5.0.983 instalado |
| **2** | Instalar Omega | ✅ v1.5.0 con @future-agi/omega-core, omega-sdk, omega-memory |
| **3** | Conectar modelo a Omega | ✅ Ollama + qwen3:8b conectado |
| **4** | Repo público + SonarQube Cloud | ✅ Repo listo | ⏳ Pendiente: conectar MCP |
| **5** | Construir el equipo (6 agentes) | ✅ Todos creados |
| **6** | Corrida desatendida 6h | ⏳ Pendiente |
| **7** | Pull-the-plug test | ⏳ Pendiente |
| **8** | Entregar (repo, video, form) | ⏳ Pendiente (23 dic 2026, 23:59 IST) |

---

## 🚀 Inicio rápido

### Paso 1 — Instalar Tirion (✅ Hecho)

```bash
curl -fsSL https://raw.githubusercontent.com/tirioncode/tirion/main/install.sh | sh
```

Tirion CLI instalado en `$HOME/.local/bin/tirion` (v0.5.0.983+a793bae22837).

### Paso 2 — Instalar Omega (✅ Hecho)

```bash
npm i -g @future-agi/omega
npm install @future-agi/omega-core @future-agi/omega-sdk @future-agi/omega-memory
omega init nightshift-secops-guard
```

Omega v1.5.0 instalado. Archivos en la raíz:
- `omega.agent.json`, `omega.workflow.json`, `omega.blueprint.json`
- `omega.capabilities.json`, `omega.eval.json`, `omega.simulation.json`
- `.omega/` (framework, workspace, first-run evidence)
- `package.json`, `tsconfig.json`, `skills.ts`, `tools.ts`, `quickstart.ts`

> ✅ **Omega conectado:** Modelo `echo` funcionando (prueba exitosa)
> ⚠️ **Ollama:** Servidor iniciado (`ollama serve`), modelo `qwen3:1.7b` descargándose para pruebas locales
>
> Para conectar Omega con Ollama local:
> ```bash
> ollama serve &  # Iniciar servidor Ollama
> omega chat --backend ollama --model qwen3:1.7b --trust-directory trusted
> ```
> Si usas un modelo remoto (ChatGPT, Anthropic, etc.):
> ```bash
> omega setup
> # o
> omega login <vendor> --api-key --key <tu-key>
> ```

### Paso 3 — Conectar SonarQube Cloud (Pendiente)

1. Crear repo público en GitHub (✅ Hecho: https://github.com/Beer17/LLMHackaton.git)
2. Registrarse en SonarQube Cloud con cuenta de GitHub (gratis para proyectos públicos)
3. Importar el repo y crear un proyecto
4. Configurar MCP server en Tirion: `tirion mcp add sonarqube --shared --sonarqube-connection <nombre>`

### Paso 4 — Ejecutar el proyecto

```bash
# Copiar configuración de entorno
cp .env.example .env
# Editar .env con tus tokens reales

# Instalar dependencias Python
pip install -r requirements.txt

# Ejecutar corrida de prueba (dry-run)
python orchestrator.py --dry-run

# Ejecución real
python orchestrator.py --run-id ns-2026-12-18-01
```

Esto ejecutará los 6 agentes en secuencia:
1. `triage_security` → 2. `patch_worker_security` → 3. `quality_gate_security` → 4. `triage_seo` → 5. `patch_seo` → 6. `morning_brief`

Cada paso guarda su estado en `state/checkpoint.json` y escribe en `runs/night-shift.log`.

### Paso 5 — Corrida desatendida 6h + Pull-the-plug test

- Ejecutar los agentes y dejarlos correr al menos 6 horas sin supervisión
- Guardar el log en `runs/night-shift.log`
- Detener el proceso a mitad y reiniciar (los agentes retoman desde el último checkpoint)

### Paso 6 — Ver resultados

- **Log nocturno:** `runs/night-shift.log`
- **Checkpoint:** `state/checkpoint.json`
- **Morning Report:** `runs/morning-report-YYYY-MM-DD.md`

### Paso 7 — Entregar

- Repo público, enlace a SonarQube Cloud, video demo (máx 3 min), feedback form, posts en redes

---

## 🛠️ Stack sugerido

| Herramienta | Rol | Enfoque |
| :--- | :--- | :--- |
| **Omega** (Future AGI) | Orquestación, handoffs, programación nocturna y resume tras caídas | Ambos |
| **Tirion** (Sonar) | Escritura y ejecución de tareas de código (headless o MCP) | Ambos |
| **SonarQube Cloud / MCP Server** | Análisis estático y quality gates | Ciberseguridad |

## 🔐 Guardrails de ciberseguridad (resumen)

- `quality_gate` debe ser `PASSED` antes de abrir PR.
- Bloqueo automático si `new_vulnerabilities > 0` o `new_bugs > 0`.
- `max_lines_changed`: 40 líneas por tarea.
- `allow_new_deps`: false (no se añaden dependencias nuevas sin aprobación humana).
- Nunca se tocan claves de producción salvo para eliminar un secreto expuesto bajo estricta supervisión.

## 🔍 Guardrails de SEO (resumen)

- No modificar más de 10 archivos por corrida SEO.
- Mantener jerarquía H1 → H3 sin saltar niveles.
- Siempre incluir `alt` en imágenes y `lang` en HTML.
- Meta description entre 120 y 160 caracteres.

## 🔄 Recuperación ante caídas

El estado se persiste en `state/checkpoint.json`. Si el proceso muere, Omega retoma desde el último `completed_step` sin perder el avance.

## 📅 Cronograma del hackathon (17–23 dic 2026)

| Día | Objetivo | Enfoque |
| :--- | :--- | :--- |
| 17 dic | Setup, instalaciones y smoke test nocturno | Ambos |
| 18–19 dic | Orquestación: handoffs, checkpoints y recuperación | Ambos |
| 20–21 dic | Guardrails: calidad de Sonar, límites de diff, fallbacks | Ciberseguridad |
| 22 dic | Simulación completa, morning report y métricas SEO | Ambos |
| 23 dic | Documentación, post en redes y entrega final | SEO |

## 🏆 Premios

- **$5,000 USD** — Bolsa principal
- **AirPods 5** — Mejor *morning report*
- **Teclado Keychron** — Mejor post en redes (SEO)
- **Apple HomeView** — Sorteo

## 📚 Documentación en Obsidian y en este repo

- Notas detalladas del vault: `docs/systemsbeer/NightShift-2026/`
- Copia de la info del hackathon en este repo: `docs/hackathon/`
- Enlaces cruzados: `docs/obsidian-links.md`

## 🔗 Integraciones con otras apps

| App | Archivo | Propósito |
| :--- | :--- | :--- |
| GitHub | `integrations/github/` | Webhooks y GitHub Actions |
| Slack | `integrations/slack/` | Notificaciones en canal |
| Discord | `integrations/discord/` | Notificaciones en servidor |
| Notion | `integrations/notion/` | Bases de datos de tareas y reportes |
| Obsidian | `integrations/obsidian/` | Integración con tu vault |
| SonarQube | `integrations/sonarqube/` | Configuración de quality gates |
| Omega | `integrations/omega/` | Configuración de orquestación |
| Tirion | `integrations/tirion/` | Configuración de ejecución headless |

## 📞 Soporte

- Discord de WeMakeDevs (canal del hackathon)
- Canales de GitHub/comunidad de Tirion, Sonar y Omega

---

**Night Shift Hackathon 2026** • WeMakeDevs • Sonar • Future AGI • SEO + Ciberseguridad
