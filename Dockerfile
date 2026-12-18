# NightShift-SecOps Guard - Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copiar e instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código del proyecto
COPY agents/ ./agents/
COPY orchestrator.py .
COPY .env.example .
COPY omega.config.yaml.example .
COPY sonar-project.properties.example .

# Crear directorios necesarios
RUN mkdir -p state runs

# Variables de entorno por defecto
ENV PYTHONUNBUFFERED=1
ENV RUN_ID=ns-2026-12-18-01
ENV TIMEZONE=UTC

# Comando por defecto: corrida de prueba (dry-run)
CMD ["python", "orchestrator.py", "--dry-run"]
