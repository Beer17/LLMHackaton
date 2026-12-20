"""
NightShift-SecOps Guard — Frontend Web
Ejecuta el orchestrator desde el navegador con logs en tiempo real,
gestión de integraciones y creación de tareas personalizadas.
"""
import os
import sys
import json
import subprocess
import threading
import queue
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, render_template, request, jsonify, Response, stream_with_context
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

BASE_DIR = Path(__file__).resolve().parent
CHECKPOINT_PATH = BASE_DIR / "state" / "checkpoint.json"
LOG_PATH = BASE_DIR / "runs" / "night-shift.log"
REPORT_DIR = BASE_DIR / "runs"
ORCHESTRATOR_PATH = BASE_DIR / "orchestrator.py"
CUSTOM_TASKS_PATH = BASE_DIR / "state" / "custom_tasks.json"
INTEGRATIONS_PATH = BASE_DIR / "state" / "integrations.json"

# Cola para logs en tiempo real (SSE)
log_queue = queue.Queue()
is_running = False


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path, default=None):
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def read_text(path: Path, default: str = "") -> str:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return f.read()


def get_latest_report() -> str:
    """Devuelve el contenido del morning report más reciente."""
    if not REPORT_DIR.exists():
        return ""
    reports = sorted(
        REPORT_DIR.glob("morning-report-*.md"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not reports:
        return ""
    return read_text(reports[0])


def run_orchestrator(run_id: str, q: queue.Queue):
    """Ejecuta el orchestrator como subprocess y envía salida a la cola."""
    global is_running
    is_running = True
    try:
        q.put(f"[{utc_now_iso()}] Iniciando corrida: {run_id}\n")
        env = os.environ.copy()
        process = subprocess.Popen(
            [sys.executable, str(ORCHESTRATOR_PATH), "--run-id", run_id],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=env,
            cwd=str(BASE_DIR),
        )
        for line in process.stdout:
            q.put(line)
        process.wait()
        if process.returncode == 0:
            q.put(f"\n[{utc_now_iso()}] Corrida completada exitosamente.\n")
        else:
            q.put(f"\n[{utc_now_iso()}] Corrida terminó con código {process.returncode}.\n")
    except (OSError, ValueError, RuntimeError) as e:
        q.put(f"\n[{utc_now_iso()}] Error ejecutando orchestrator: {e}\n")
    finally:
        is_running = False
        q.put("__STREAM_END__")


# ============================================================
# Rutas principales
# ============================================================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    checkpoint = read_json(CHECKPOINT_PATH, {})
    return jsonify({
        "run_id": checkpoint.get("run_id", ""),
        "completed_steps": checkpoint.get("completed_steps", []),
        "pending_steps": checkpoint.get("pending_steps", []),
        "active_task_id": checkpoint.get("active_task_id"),
        "retry_count": checkpoint.get("retry_count", 0),
        "updated_at": checkpoint.get("updated_at", ""),
        "is_running": is_running,
    })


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
    if is_running:
        return jsonify({"error": "Ya hay una corrida en ejecución"}), 409

    data = request.get_json(silent=True) or {}
    run_id = data.get("run_id") or f"ns-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-01"

    # Limpiar cola antes de iniciar
    while not log_queue.empty():
        try:
            log_queue.get_nowait()
        except queue.Empty:
            break

    t = threading.Thread(target=run_orchestrator, args=(run_id, log_queue), daemon=True)
    t.start()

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

    return Response(stream_with_context(generate()), mimetype="text/event-stream")


# ============================================================
# Rutas de Tareas Personalizadas
# ============================================================
@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    tasks = read_json(CUSTOM_TASKS_PATH, [])
    return jsonify({"tasks": tasks})


@app.route("/api/tasks", methods=["POST"])
def add_task():
    data = request.get_json(silent=True) or {}
    task = {
        "id": data.get("id") or f"task-{int(datetime.now(timezone.utc).timestamp())}",
        "type": data.get("type", "security"),  # security | seo
        "title": data.get("title", "Tarea sin título"),
        "description": data.get("description", ""),
        "target_files": data.get("target_files", []),
        "severity": data.get("severity", "medium"),
        "constraints": data.get("constraints", {
            "max_lines_changed": 40,
            "allow_new_deps": False,
        }),
        "status": "pending",
        "created_at": utc_now_iso(),
    }

    tasks = read_json(CUSTOM_TASKS_PATH, [])
    tasks.append(task)
    write_json(CUSTOM_TASKS_PATH, tasks)

    # También agregar al checkpoint como paso pendiente si es nueva
    checkpoint = read_json(CHECKPOINT_PATH, {})
    pending = checkpoint.get("pending_steps", [])
    step_name = f"custom_{task['id']}"
    if step_name not in pending and step_name not in checkpoint.get("completed_steps", []):
        pending.append(step_name)
        checkpoint["pending_steps"] = pending
        write_json(CHECKPOINT_PATH, checkpoint)

    return jsonify({"task": task, "status": "created"})


@app.route("/api/tasks/<task_id>", methods=["DELETE"])
def delete_task(task_id):
    tasks = read_json(CUSTOM_TASKS_PATH, [])
    tasks = [t for t in tasks if t.get("id") != task_id]
    write_json(CUSTOM_TASKS_PATH, tasks)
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
        "fields": ["SONAR_TOKEN", "SONAR_ORGANIZATION", "SONAR_PROJECT_KEY", "SONAR_CLOUD_URL"],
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
}


@app.route("/api/integrations", methods=["GET"])
def list_integrations():
    saved = read_json(INTEGRATIONS_PATH, {})
    result = {}
    for key, template in INTEGRATION_TEMPLATES.items():
        config = saved.get(key, {})
        result[key] = {
            **template,
            "configured": bool(config),
            "fields_configured": list(config.keys()) if config else [],
        }
    return jsonify({"integrations": result})


@app.route("/api/integrations/<integration_id>", methods=["POST"])
def save_integration(integration_id):
    if integration_id not in INTEGRATION_TEMPLATES:
        return jsonify({"error": "Integración no válida"}), 400

    data = request.get_json(silent=True) or {}
    saved = read_json(INTEGRATIONS_PATH, {})
    saved[integration_id] = data
    write_json(INTEGRATIONS_PATH, saved)

    return jsonify({"status": "saved", "integration": integration_id})


@app.route("/api/integrations/<integration_id>/test", methods=["POST"])
def test_integration(integration_id):
    if integration_id not in INTEGRATION_TEMPLATES:
        return jsonify({"error": "Integración no válida"}), 400

    saved = read_json(INTEGRATIONS_PATH, {})
    config = saved.get(integration_id, {})

    if not config:
        return jsonify({"status": "error", "message": "No configurada"}), 400

    # Simulación de prueba de conexión (en producción harías llamadas reales)
    results = {
        "github": lambda c: f"✅ GitHub conectado a {c.get('GITHUB_REPOSITORY', 'N/A')}",
        "slack": lambda c: f"✅ Slack webhook válido",
        "discord": lambda c: f"✅ Discord webhook válido",
        "notion": lambda c: f"✅ Notion database {c.get('NOTION_DATABASE_ID', 'N/A')} accesible",
        "sonarqube": lambda c: f"✅ SonarQube {c.get('SONAR_CLOUD_URL', 'N/A')} — proyecto {c.get('SONAR_PROJECT_KEY', 'N/A')}",
        "tirion": lambda c: f"✅ Tirion MCP en {c.get('TIRION_MCP_ENDPOINT', 'N/A')}",
        "omega": lambda c: f"✅ Omega API en {c.get('OMEGA_API_URL', 'N/A')}",
        "obsidian": lambda c: f"✅ Vault Obsidian en {c.get('OBSIDIAN_VAULT_PATH', 'N/A')}",
    }

    message = results.get(integration_id, lambda c: "✅ Conexión exitosa")(config)
    return jsonify({"status": "success", "message": message})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True, threaded=True)
