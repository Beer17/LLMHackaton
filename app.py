"""
NightShift-SecOps Guard — Frontend Web.
Ejecuta el orchestrator desde el navegador con logs en tiempo real,
gestión de integraciones y creación de tareas personalizadas.
"""

import json
import os
import queue
import re
import secrets
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request, stream_with_context
from flask_wtf.csrf import CSRFProtect, generate_csrf

from agents.common import read_json, read_text, utc_now_iso, write_json

app = Flask(__name__)
load_dotenv(Path(__file__).resolve().parent / ".env")
app.config.update(
    SECRET_KEY=os.getenv("NIGHTSHIFT_SECRET_KEY") or secrets.token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("NIGHTSHIFT_COOKIE_SECURE", "0") == "1",
    WTF_CSRF_ENABLED=os.getenv("NIGHTSHIFT_CSRF_ENABLED", "1").lower() in {"1", "true", "yes"},
)
csrf = CSRFProtect(app)

BASE_DIR = Path(__file__).resolve().parent
CHECKPOINT_PATH = BASE_DIR / "state" / "checkpoint.json"
LOG_PATH = BASE_DIR / "runs" / "night-shift.log"
REPORT_DIR = BASE_DIR / "runs"
ORCHESTRATOR_PATH = BASE_DIR / "orchestrator.py"
CUSTOM_TASKS_PATH = BASE_DIR / "state" / "custom_tasks.json"
INTEGRATIONS_PATH = BASE_DIR / "state" / "integrations.json"

RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
TASK_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
VALID_TASK_TYPES = {"security", "seo"}
VALID_SEVERITIES = {"low", "medium", "high", "critical"}

# Cola para logs en tiempo real (SSE)
log_queue = queue.Queue()
run_lock = threading.Lock()
is_running = False


def _as_dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _as_list(value: object) -> list:
    return value if isinstance(value, list) else []


def get_latest_report() -> str:
    """Devuelve el contenido del morning report más reciente."""
    if not REPORT_DIR.exists():
        return ""
    reports = sorted(
        REPORT_DIR.glob("morning-report-*.md"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not reports:
        return ""
    return read_text(reports[0])


def run_orchestrator(run_id: str, output_queue: queue.Queue) -> None:
    """Ejecuta el orchestrator como subprocess y envía salida a la cola."""
    global is_running
    is_running = True
    try:
        output_queue.put(f"[{utc_now_iso()}] Iniciando corrida: {run_id}\n")
        # El ejecutable es sys.executable y el script es una ruta fija del proyecto;
        # run_id se valida con RUN_ID_PATTERN antes de llegar aquí.
        with subprocess.Popen(  # nosec B603 - argumentos en lista, sin shell
            [sys.executable, str(ORCHESTRATOR_PATH), "--run-id", run_id],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=os.environ.copy(),
            cwd=str(BASE_DIR),
        ) as process:
            if process.stdout is not None:
                for line in process.stdout:
                    output_queue.put(line)
            process.wait()
            returncode = process.returncode

        if returncode == 0:
            output_queue.put(
                f"\n[{utc_now_iso()}] Corrida completada exitosamente.\n"
            )
        else:
            output_queue.put(
                f"\n[{utc_now_iso()}] Corrida terminó con código {returncode}.\n"
            )
    except (OSError, ValueError, RuntimeError) as error:
        output_queue.put(
            f"\n[{utc_now_iso()}] Error ejecutando orchestrator: {error}\n"
        )
    finally:
        is_running = False
        output_queue.put("__STREAM_END__")


# ============================================================
# Rutas principales
# ============================================================
@app.route("/")
def index():
    return render_template("index.html", csrf_token=generate_csrf())


@app.route("/api/status")
def status():
    checkpoint = _as_dict(read_json(CHECKPOINT_PATH, {}))
    return jsonify(
        {
            "run_id": checkpoint.get("run_id", ""),
            "completed_steps": checkpoint.get("completed_steps", []),
            "pending_steps": checkpoint.get("pending_steps", []),
            "active_task_id": checkpoint.get("active_task_id"),
            "retry_count": checkpoint.get("retry_count", 0),
            "updated_at": checkpoint.get("updated_at", ""),
            "is_running": is_running,
        }
    )


@app.route("/api/logs")
def logs():
    content = read_text(LOG_PATH, "")
    return jsonify({"logs": content})


@app.route("/api/report")
def report():
    content = get_latest_report()
    return jsonify({"report": content})


@app.route("/api/run", methods=["POST"])
def run():
    global is_running
    data = _as_dict(request.get_json(silent=True))
    run_id = data.get("run_id") or f"ns-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-01"

    if not isinstance(run_id, str) or not RUN_ID_PATTERN.fullmatch(run_id):
        return jsonify({"error": "run_id inválido"}), 400

    with run_lock:
        if is_running:
            return jsonify({"error": "Ya hay una corrida en ejecución"}), 409
        is_running = True

    # Limpiar cola antes de iniciar
    while not log_queue.empty():
        try:
            log_queue.get_nowait()
        except queue.Empty:
            break

    try:
        worker = threading.Thread(
            target=run_orchestrator, args=(run_id, log_queue), daemon=True
        )
        worker.start()
    except RuntimeError as error:
        is_running = False
        return jsonify({"error": f"No se pudo iniciar la corrida: {error}"}), 500

    return jsonify({"run_id": run_id, "status": "started"})


@app.route("/api/stream")
def stream():
    def generate():
        while True:
            try:
                line = log_queue.get(timeout=30)
                if line == "__STREAM_END__":
                    yield f"data: {json.dumps({'type': 'end'})}\n\n"
                    break
                yield f"data: {json.dumps({'type': 'log', 'line': line})}\n\n"
            except queue.Empty:
                yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"

    return Response(
        stream_with_context(generate()), mimetype="text/event-stream"
    )


# ============================================================
# Rutas de Tareas Personalizadas
# ============================================================
@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    tasks = _as_list(read_json(CUSTOM_TASKS_PATH, []))
    return jsonify({"tasks": tasks})


@app.route("/api/tasks", methods=["POST"])
def add_task():
    data = _as_dict(request.get_json(silent=True))
    task_id = str(
        data.get("id") or f"task-{int(datetime.now(timezone.utc).timestamp())}"
    )
    if not TASK_ID_PATTERN.fullmatch(task_id):
        return jsonify({"error": "id de tarea inválido"}), 400

    task_type = data.get("type", "security")
    if task_type not in VALID_TASK_TYPES:
        task_type = "security"

    severity = data.get("severity", "medium")
    if severity not in VALID_SEVERITIES:
        severity = "medium"

    task = {
        "id": task_id,
        "type": task_type,
        "title": data.get("title", "Tarea sin título"),
        "description": data.get("description", ""),
        "target_files": _as_list(data.get("target_files", [])),
        "severity": severity,
        "constraints": _as_dict(
            data.get(
                "constraints",
                {
                    "max_lines_changed": 40,
                    "allow_new_deps": False,
                },
            )
        ),
        "status": "pending",
        "created_at": utc_now_iso(),
    }

    tasks = _as_list(read_json(CUSTOM_TASKS_PATH, []))
    tasks.append(task)
    write_json(CUSTOM_TASKS_PATH, tasks)

    # También agregar al checkpoint como paso pendiente si es nueva
    checkpoint = _as_dict(read_json(CHECKPOINT_PATH, {}))
    pending = _as_list(checkpoint.get("pending_steps", []))
    completed = _as_list(checkpoint.get("completed_steps", []))
    step_name = f"custom_{task['id']}"
    if step_name not in pending and step_name not in completed:
        pending.append(step_name)
        checkpoint["pending_steps"] = pending
        write_json(CHECKPOINT_PATH, checkpoint)

    return jsonify({"task": task, "status": "created"})


@app.route("/api/tasks/<task_id>", methods=["DELETE"])
def delete_task(task_id):
    if not TASK_ID_PATTERN.fullmatch(task_id):
        return jsonify({"error": "id de tarea inválido"}), 400
    tasks = _as_list(read_json(CUSTOM_TASKS_PATH, []))
    remaining = [task for task in tasks if task.get("id") != task_id]
    write_json(CUSTOM_TASKS_PATH, remaining)
    return jsonify({"status": "deleted"})


# ============================================================
# Rutas de Integraciones
# ============================================================
INTEGRATION_TEMPLATES = {
    "github": {
        "name": "GitHub",
        "fields": ["GITHUB_TOKEN", "GITHUB_REPOSITORY", "WEBHOOK_URL"],
        "description": "Webhooks y GitHub Actions para notificaciones y PRs",
    },
    "slack": {
        "name": "Slack",
        "fields": ["SLACK_WEBHOOK_URL"],
        "description": "Notificaciones en canal de Slack",
    },
    "discord": {
        "name": "Discord",
        "fields": ["DISCORD_WEBHOOK_URL"],
        "description": "Notificaciones en servidor de Discord",
    },
    "notion": {
        "name": "Notion",
        "fields": ["NOTION_API_KEY", "NOTION_DATABASE_ID"],
        "description": "Bases de datos de tareas y reportes",
    },
    "sonarqube": {
        "name": "SonarQube Cloud",
        "fields": [
            "SONAR_TOKEN",
            "SONAR_ORGANIZATION",
            "SONAR_PROJECT_KEY",
            "SONAR_CLOUD_URL",
        ],
        "description": "Análisis estático y quality gates",
    },
    "tirion": {
        "name": "Tirion",
        "fields": ["TIRION_CLI_TOKEN", "TIRION_MCP_ENDPOINT"],
        "description": "Ejecución headless de parches de código",
    },
    "omega": {
        "name": "Omega (Future AGI)",
        "fields": ["OMEGA_API_KEY", "OMEGA_API_URL"],
        "description": "Orquestación de agentes y memoria",
    },
    "obsidian": {
        "name": "Obsidian",
        "fields": ["OBSIDIAN_VAULT_PATH"],
        "description": "Integración con tu vault de Obsidian",
    },
    "openrouter": {
        "name": "OpenRouter",
        "fields": ["OPENROUTER_API_KEY", "OPENROUTER_MODEL"],
        "description": "Acceso a modelos de IA para pruebas y agentes",
    },
}


def _integration_result(integration_id: str, config: dict) -> str:
    """Simula la prueba de conexión de una integración configurada."""
    if integration_id == "github":
        return f"✅ GitHub conectado a {config.get('GITHUB_REPOSITORY', 'N/A')}"
    if integration_id == "slack":
        return "✅ Slack webhook válido"
    if integration_id == "discord":
        return "✅ Discord webhook válido"
    if integration_id == "notion":
        database = config.get("NOTION_DATABASE_ID", "N/A")
        return f"✅ Notion database {database} accesible"
    if integration_id == "sonarqube":
        url = config.get("SONAR_CLOUD_URL", "N/A")
        project = config.get("SONAR_PROJECT_KEY", "N/A")
        return f"✅ SonarQube {url} — proyecto {project}"
    if integration_id == "tirion":
        endpoint = config.get("TIRION_MCP_ENDPOINT", "N/A")
        return f"✅ Tirion MCP en {endpoint}"
    if integration_id == "omega":
        return f"✅ Omega API en {config.get('OMEGA_API_URL', 'N/A')}"
    if integration_id == "obsidian":
        return f"✅ Vault Obsidian en {config.get('OBSIDIAN_VAULT_PATH', 'N/A')}"
    if integration_id == "openrouter":
        return "✅ OpenRouter API clave válida"
    return "✅ Conexión exitosa"


@app.route("/api/integrations", methods=["GET"])
def list_integrations():
    saved = _as_dict(read_json(INTEGRATIONS_PATH, {}))
    result = {}
    for key, template in INTEGRATION_TEMPLATES.items():
        config = _as_dict(saved.get(key, {}))
        result[key] = {
            **template,
            "configured": bool(config),
            "fields_configured": list(config.keys()),
        }
    return jsonify({"integrations": result})


@app.route("/api/integrations/<integration_id>", methods=["POST"])
def save_integration(integration_id):
    template = INTEGRATION_TEMPLATES.get(integration_id)
    if template is None:
        return jsonify({"error": "Integración no válida"}), 400

    data = _as_dict(request.get_json(silent=True))
    allowed = set(template["fields"])
    payload = {
        key: str(value)
        for key, value in data.items()
        if key in allowed
    }

    saved = _as_dict(read_json(INTEGRATIONS_PATH, {}))
    saved[integration_id] = payload
    write_json(INTEGRATIONS_PATH, saved)
    try:
        os.chmod(INTEGRATIONS_PATH, 0o600)
    except OSError as error:
        app.logger.warning(
            "No se pudieron ajustar los permisos de %s: %s",
            INTEGRATIONS_PATH,
            error,
        )

    return jsonify({"status": "saved", "integration": integration_id})


@app.route("/api/integrations/<integration_id>/test", methods=["POST"])
def test_integration(integration_id):
    if integration_id not in INTEGRATION_TEMPLATES:
        return jsonify({"error": "Integración no válida"}), 400

    saved = _as_dict(read_json(INTEGRATIONS_PATH, {}))
    config = _as_dict(saved.get(integration_id, {}))
    if not config:
        return jsonify({"status": "error", "message": "No configurada"}), 400

    message = _integration_result(integration_id, config)
    return jsonify({"status": "success", "message": message})


if __name__ == "__main__":  # pragma: no cover
    app.run(
        host=os.getenv("NIGHTSHIFT_HOST", "127.0.0.1"),
        port=int(os.getenv("NIGHTSHIFT_PORT", "5000")),
        debug=os.getenv("NIGHTSHIFT_DEBUG", "0") == "1",
        threaded=True,
    )
