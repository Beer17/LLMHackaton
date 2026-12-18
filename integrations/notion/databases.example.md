# Bases de datos sugeridas en Notion

## 1. Vulnerabilidades Detectadas
| Propiedad | Tipo | Descripción |
| :--- | :--- | :--- |
| Task ID | Texto | Identificador de la tarea (ej. cve-2026-1234) |
| Severidad | Select | high, medium, low |
| Tipo | Select | vulnerability_patch, secret_removal, dependency_bump |
| Estado | Select | pendiente, parcheado, bloqueado, revisión humana |
| Fecha detectada | Fecha | Fecha de detección |
| Archivos | Texto | Archivos afectados |
| Run ID | Texto | Identificador de la corrida nocturna |

## 2. Parches Aplicados
| Propiedad | Tipo | Descripción |
| :--- | :--- | :--- |
| Task ID | Texto | Identificador de la tarea |
| Commit SHA | Texto | Hash del commit en GitHub |
| Líneas cambiadas | Número | Cantidad de líneas modificadas |
| Vulnerabilidades corregidas | Número | Count de CVEs cerrados |
| Tests pasados | Checkbox | ¿Los tests pasaron? |
| Fecha aplicada | Fecha | Fecha del parche |
| Run ID | Texto | Identificador de la corrida nocturna |

## 3. Morning Reports
| Propiedad | Tipo | Descripción |
| :--- | :--- | :--- |
| Fecha | Fecha | Fecha del reporte |
| Run ID | Texto | Identificador de la corrida |
| Estado global | Select | PASSED, PARTIAL, FAILED |
| Tareas analizadas | Número | Count de tareas |
| Parches aplicados | Número | Count de parches |
| Bloqueados | Número | Count de tareas bloqueadas |
| Link al reporte | URL | Enlace al archivo en runs/ |
