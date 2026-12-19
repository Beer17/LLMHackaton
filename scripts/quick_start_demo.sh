#!/bin/bash
# Quick Start Demo - NightShift-SecOps Guard
# Ejecuta todo el flujo del hackathon para demostración

set -e

echo "========================================"
echo "  NightShift-SecOps Guard - Demo Completo"
echo "========================================"
echo ""

REPO_DIR="/home/miguelbeer/Documentos/systeembeer/LLMHackaton/LLMHackaton"
RUN_ID="ns-2026-12-19-01"

cd "$REPO_DIR"

echo ""
echo "[1/6] Verificando entorno..."
echo "  Node.js: $(node --version)"
echo "  npm: $(npm --version)"
echo "  Python: $(python3 --version)"
echo "  FFmpeg: $(which ffmpeg)"
echo "  Tirion: $($HOME/.local/bin/tirion --version 2>/dev/null || echo 'No instalado')"
echo "  Omega: $(omega --version 2>/dev/null || echo 'No instalado')"
echo ""

echo "[2/6] Ejecutando pruebas unitarias..."
python3 test_agents.py -v
echo ""

echo "[3/6] Ejecutando orquestador (dry-run)..."
python3 orchestrator.py --dry-run --run-id "$RUN_ID"
echo ""

echo "[4/6] Ejecutando prueba de pull-the-plug..."
python3 scripts/pull_the_plug_test.py --run-id "$RUN_ID"
echo ""

echo "[5/6] Ejecutando corrida desatendida (simulada)..."
python3 scripts/run_night_shift.py --run-id "$RUN_ID" --hours 6 --dry-run
echo ""

echo "[6/6] Verificando archivos generados..."
echo "  state/checkpoint.json:"
  echo "$(cat state/checkpoint.json 2>/dev/null || echo "    No encontrado")"
echo ""
echo "  runs/night-shift.log (últimas 5 líneas):"
  echo "$(tail -5 runs/night-shift.log 2>/dev/null || echo "    No encontrado")"
echo ""

echo "========================================"
echo "  Demo completado exitosamente!"
echo "========================================"
echo ""
echo "Siguientes pasos:"
echo "  1. Conectar modelo a Omega: omega login <vendor> --api-key --key <key>"
echo "  2. Conectar SonarQube MCP: tirion mcp add sonarqube --shared --sonarqube-connection <nombre>"
echo "  3. Renderizar video: cd video-demo && npx hyperframes render"
echo "  4. Entregar antes del 23 dic 2026, 23:59 IST"
echo ""
