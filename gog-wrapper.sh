#!/bin/bash
# Wrapper para gog que automáticamente carga el access token de Google.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/google-token.env"

# Función para cargar variables de entorno
load_env() {
    if [[ -f "$ENV_FILE" ]]; then
        # Extraer fecha de expiración
        local expires_line=$(grep "^# Expira:" "$ENV_FILE" || echo "")
        if [[ -n "$expires_line" ]]; then
            local expires_str=$(echo "$expires_line" | cut -d' ' -f3-)
            local expires_ts=$(date -d "$expires_str" +%s 2>/dev/null || echo 0)
            local now_ts=$(date +%s)
            
            # Si el token expiró o está a punto de expirar (5 minutos)
            if [[ $expires_ts -lt $((now_ts + 300)) ]]; then
                echo "Token expirado o próximo a expirar, renovando..."
                python3 "$SCRIPT_DIR/google-token-renew.py" >/dev/null 2>&1 || {
                    echo "ERROR: No se pudo renovar el token"
                    exit 1
                }
            fi
        fi
        
        # Cargar variables
        source "$ENV_FILE" 2>/dev/null || {
            echo "ERROR: No se pudo cargar $ENV_FILE"
            exit 1
        }
        
        # Verificar que el token está configurado
        if [[ -z "${GOG_ACCESS_TOKEN:-}" ]]; then
            echo "ERROR: GOG_ACCESS_TOKEN no definido en $ENV_FILE"
            exit 1
        fi
    else
        echo "ERROR: Archivo $ENV_FILE no encontrado"
        echo "Ejecuta primero: python3 $SCRIPT_DIR/google-token-renew.py"
        exit 1
    fi
}

# Si no hay argumentos, mostrar ayuda
if [[ $# -eq 0 ]]; then
    echo "Uso: $0 [comando gog]"
    echo "Ejemplo: $0 gmail labels list --json"
    echo "         $0 calendar events list --days 7"
    exit 0
fi

# Cargar token
load_env

# Ejecutar gog con el token
export GOG_ACCESS_TOKEN
exec gog "$@"