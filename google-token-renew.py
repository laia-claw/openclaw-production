#!/usr/bin/env python3
"""
Renueva el access token de Google usando el refresh token almacenado.
Guarda el nuevo access token en google-token.env para uso con gog.
Usa curl para evitar dependencias de Python.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta

# Rutas
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
AUTH_FILE = os.path.join(SCRIPT_DIR, "google-auth.json")
ENV_FILE = os.path.join(SCRIPT_DIR, "google-token.env")
LOG_FILE = os.path.join(SCRIPT_DIR, "google-token.log")

def load_auth():
    """Carga las credenciales de autenticación."""
    try:
        with open(AUTH_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"ERROR: Archivo {AUTH_FILE} no encontrado")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: Archivo JSON inválido: {e}")
        sys.exit(1)

def renew_token(auth_data):
    """Renueva el access token usando el refresh token con curl."""
    url = "https://oauth2.googleapis.com/token"
    
    # Construir datos para curl
    data = [
        f"client_id={auth_data['client_id']}",
        f"client_secret={auth_data['client_secret']}",
        f"refresh_token={auth_data['refresh_token']}",
        "grant_type=refresh_token"
    ]
    
    cmd = [
        "curl", "-s", "-X", "POST", url,
        "-d", "&".join(data),
        "-H", "Content-Type: application/x-www-form-urlencoded"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode != 0:
            print(f"ERROR curl: {result.stderr}")
            sys.exit(1)
            
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        print("ERROR: Timeout al renovar token")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: Respuesta JSON inválida: {e}")
        print(f"Respuesta: {result.stdout[:200] if 'result' in locals() else 'N/A'}")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR inesperado: {e}")
        sys.exit(1)

def save_env_file(token_data, auth_data):
    """Guarda el access token en un archivo .env."""
    expires_at = datetime.now() + timedelta(seconds=token_data.get("expires_in", 3599))
    
    env_content = f"""# Google OAuth access token
# Auto-generado: {datetime.now().isoformat()}
# Expira: {expires_at.isoformat()}
GOG_ACCESS_TOKEN={token_data['access_token']}
GOOGLE_ACCESS_TOKEN={token_data['access_token']}
GOOGLE_REFRESH_TOKEN={auth_data['refresh_token']}
GOOGLE_CLIENT_ID={auth_data['client_id']}
GOOGLE_EMAIL={auth_data['email']}
"""
    
    with open(ENV_FILE, 'w') as f:
        f.write(env_content)
    
    # Hacer el archivo legible solo por el usuario
    os.chmod(ENV_FILE, 0o600)
    
    return expires_at

def log_renewal(expires_at):
    """Registra la renovación en el log."""
    log_entry = f"{datetime.now().isoformat()} - Token renovado, expira: {expires_at.isoformat()}\n"
    
    try:
        with open(LOG_FILE, 'a') as f:
            f.write(log_entry)
    except:
        pass  # No es crítico si falla el logging

def main():
    print(f"Renovando token de Google para {datetime.now().isoformat()}")
    
    # Cargar credenciales
    auth_data = load_auth()
    
    # Renovar token
    token_data = renew_token(auth_data)
    
    # Verificar que tenemos access_token
    if "access_token" not in token_data:
        print(f"ERROR: No se recibió access_token. Respuesta: {json.dumps(token_data, indent=2)}")
        sys.exit(1)
    
    # Guardar en archivo .env
    expires_at = save_env_file(token_data, auth_data)
    
    # Log
    log_renewal(expires_at)
    
    print(f"✅ Token renovado exitosamente")
    print(f"   Access token: {token_data['access_token'][:20]}...")
    print(f"   Expira: {expires_at.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   Archivo: {ENV_FILE}")
    
    # Retornar token para uso en scripts
    print(token_data['access_token'])

if __name__ == "__main__":
    main()