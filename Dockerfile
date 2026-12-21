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
RUN python -m pip install --disable-pip-version-check --only-binary=:all: --no-cache-dir -r requirements.txt

# Copiar código del proyecto
COPY agents/ ./agents/
COPY orchestrator.py .
COPY main.py .
COPY .env.example .
COPY omega.config.yaml.example .
COPY sonar-project.properties.example .

# Crear directorios necesarios y ejecutar como usuario sin privilegios
RUN mkdir -p state runs \
    && useradd --create-home --uid 10001 nightshift \
    && chown -R nightshift:nightshift /app
USER nightshift

# Variables de entorno por defecto
ENV PYTHONUNBUFFERED=1
ENV RUN_ID=ns-2026-12-18-01
ENV TIMEZONE=UTC

# Comando por defecto: corrida de prueba (dry-run)
CMD ["python", "orchestrator.py", "--dry-run"]
