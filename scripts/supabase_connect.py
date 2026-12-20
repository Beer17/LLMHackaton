"""
Script de conexión a Supabase para NightShift-SecOps Guard.
Uso:
  1. Copia .env.example a .env y rellena tus credenciales de Supabase
  2. Ejecuta: python scripts/supabase_connect.py
"""
import os
import sys
from pathlib import Path

# Cargar variables de entorno desde .env si existe
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def get_supabase_client():
    """
    Crea y retorna un cliente de Supabase usando las variables de entorno.
    Requiere: SUPABASE_URL y SUPABASE_ANON_KEY (o SUPABASE_SERVICE_ROLE_KEY)
    """
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY")

    if not supabase_url or not supabase_key:
        print("❌ Faltan credenciales de Supabase en .env")
        print("   Necesitas: SUPABASE_URL y SUPABASE_ANON_KEY (o SUPABASE_SERVICE_ROLE_KEY)")
        print("   Copia .env.example a .env y rellena tus valores reales.")
        sys.exit(1)

    try:
        from supabase import create_client, Client
    except ImportError:
        print("❌ Paquete supabase no instalado. Ejecuta:")
        print("   pip install supabase")
        sys.exit(1)

    supabase: Client = create_client(supabase_url, supabase_key)
    return supabase


def test_connection():
    """Prueba la conexión a Supabase ejecutando una consulta simple."""
    supabase = get_supabase_client()

    print("🔗 Conectando a Supabase...")
    print(f"   URL: {os.getenv('SUPABASE_URL')}")

    try:
        # Intenta listar las tablas (consulta a una tabla existente o información del schema)
        result = supabase.table("agent_runs").select("id, run_id, status").limit(1).execute()
        print("✅ Conexión exitosa a Supabase")
        print(f"   Registros en agent_runs: {len(result.data)}")
        return True
    except (OSError, ValueError, RuntimeError) as e:
        print(f"❌ Error conectando a Supabase: {e}")
        print("\n   Posibles causas:")
        print("   - SUPABASE_URL o SUPABASE_ANON_KEY incorrectos en .env")
        print("   - Las tablas no se han creado aún (ejecuta el SQL del SQL Editor primero)")
        print("   - El proyecto de Supabase está pausado o eliminado")
        return False


if __name__ == "__main__":
    test_connection()
