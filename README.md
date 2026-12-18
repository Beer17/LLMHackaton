# NightShift-SecOps Guard — SEO y Ciberseguridad

Agente autónomo de **CIberseguridad + SEO** para el **Night Shift Hackathon 2026** (WeMakeDevs).
Ejecuta tareas de seguridad y posicionamiento mientras duermes: detecta vulnerabilidades, elimina secretos expuestos, aplica parches mínimos y optimiza contenido para buscadores, todo con trazabilidad, recuperación ante fallos y verificación de calidad.

## 🎯 Propósito

Un pequeño equipo de agentes de IA que trabaja de noche en repositorios de software:

| Agente | Rol | Enfoque |
| :--- | :--- | :--- |
| **Triage de Seguridad (Omega)** | Escanea PRs, ramas y dependencias en busca de vulnerabilidades, secretos expuestos y CVEs | 🔒 Ciberseguridad |
| **Patch Worker (Tirion headless)** | Aplica parches mínimos aislados para cerrar vulnerabilidades o eliminar secretos | 🔒 Ciberseguridad |
| **Quality Gate (SonarQube Cloud / MCP)** | Aprueba solo si confirma **0 vulnerabilidades nuevas** y `quality_gate: PASSED` | 🔒 Ciberseguridad |
| **Triage SEO (Omega)** | Audita meta tags, encabezados, alt texts, ARIA y semántica web | 🔍 SEO |
| **Patch SEO (Tirion headless)** | Corrige problemas de accesibilidad y SEO en archivos HTML/MD/JS | 🔍 SEO |
| **Morning Brief (Omega)** | Reporte ejecutivo con antes/después de riesgo, vulnerabilidades cerradas y métricas SEO | 📊 Ambos |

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
│   └── .gitkeep                   # Lógica de los agentes (Omega / Tirion)
├── state/
│   └── checkpoint.example.json    # Estado persistente para resume ante caídas
├── runs/
│   └── .gitkeep                   # Logs nocturnos y morning reports
└── docs/
    ├── obsidian-links.md          # Referencia a notas del vault de Obsidian
    └── hackathon/                 # Información del hackathon (subida al repo)
        ├── 00-Guia-Maestra.md
        ├── 01-Arquitectura-SecOps-Guard.md
        ├── 02-Checkpoints-y-Guardrails-SecOps.md
        ├── 03-SEO-Posicionamiento.md
        └── morning-report-template.md
```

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

## 📞 Soporte

- Discord de WeMakeDevs (canal del hackathon)
- Canales de GitHub/comunidad de Tirion, Sonar y Omega

---

**Night Shift Hackathon 2026** • WeMakeDevs • Sonar • Future AGI • SEO + Ciberseguridad
