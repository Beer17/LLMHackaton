# 🔐 Conexión a Supabase — Instrucciones de Login

Este archivo te guía para conectar el proyecto NightShift-SecOps Guard con tu base de datos Supabase.

---

## Paso 1 — Login en Supabase

1. Ve a [https://supabase.com](https://supabase.com)
2. Haz clic en **"Sign in"** e inicia sesión con tu cuenta (GitHub, email, etc.)
3. Si no tienes cuenta, regístrate gratis

---

## Paso 2 — Crear un proyecto

1. En el dashboard de Supabase, haz clic en **"New Project"**
2. Rellena:
   - **Name:** `nightshift-secops-guard` (o el que prefieras)
   - **Database Password:** elige una contraseña segura → anótala (`SUPABASE_DB_PASSWORD`)
   - **Region:** elige la más cercana a ti
3. Haz clic en **"Create new project"**
4. Espera a que se despliegue (unos segundos)

---

## Paso 3 — Obtener las credenciales de API

1. En el panel izquierdo, ve a **Project Settings → API**
2. Copia estos valores:
   - **Project URL** → ejemplo: `https://abcdefghijklmnop.supabase.co`
   - **anon public** → `SUPABASE_ANON_KEY`
   - **service_role secret** → `SUPABASE_SERVICE_ROLE_KEY` (⚠️ no lo compartas)
3. El `SUPABASE_PROJECT_REF` está en la URL del proyecto (lo que va entre `.co/` y `.supabase.co`)

---

## Paso 4 — Configurar tu .env local

Copia `.env.example` a `.env` y rellena:

```bash
cp .env.example .env
```

Edita `.env` con tus valores reales:

```
SUPABASE_URL=https://TU_PROYECTO.supabase.co
SUPABASE_ANON_KEY=tu_anon_key_aqui
SUPABASE_SERVICE_ROLE_KEY=tu_service_role_key_aqui
SUPABASE_DB_PASSWORD=tu_db_password_aqui
SUPABASE_PROJECT_REF=tu_project_ref_aqui
```

> ⚠️ El archivo `.env` está en `.gitignore` y **nunca se sube a GitHub**.

---

## Paso 5 — Ejecutar el SQL en el SQL Editor

1. En Supabase, ve a **SQL Editor** en el panel izquierdo
2. Abre el archivo `docs/supabase-sqleditor-info.md` (está en tu computadora, no subido a GitHub)
3. Copia el bloque SQL completo y pégalo en el SQL Editor
4. Haz clic en **"Run"** para crear las tablas y políticas RLS

---

## Paso 6 — Probar la conexión

Ejecuta este comando desde la raíz del proyecto:

```bash
python scripts/supabase_connect.py
```

Si todo está bien, verás algo como:

```
🔗 Conectando a Supabase...
   URL: https://tu-proyecto.supabase.co
✅ Conexión exitosa a Supabase
   Registros en agent_runs: 0
```

---

## 📁 Archivos creados/modificados

| Archivo | Propósito |
|---------|-----------|
| `scripts/supabase_connect.py` | Script de conexión y prueba a Supabase |
| `integrations/supabase/config.example.json` | Configuración de ejemplo de Supabase |
| `docs/supabase-sqleditor-info.md` | SQL para el SQL Editor (NO subir a GitHub) |
| `docs/SUPABASE_CONEXION.md` | Estas instrucciones |
| `.env.example` | Variables de entorno de Supabase agregadas |
| `requirements.txt` | Paquete `supabase` agregado |
| `.gitignore` | `docs/supabase-sqleditor-info.md` ignorado |

---

## ❗ Importante

- **No subas tu `.env` a GitHub** — contiene credenciales sensibles
- **No subas `docs/supabase-sqleditor-info.md`** — ya está en `.gitignore`
- El `service_role key` tiene acceso total; úsalo solo en el backend, nunca en el frontend
- Si olvidas las credenciales, puedes regenerarlas en **Project Settings → API**
