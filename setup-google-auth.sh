#!/bin/bash
# Script de configuración inicial para acceso a Google Workspace.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== Configuración de acceso a Google Workspace ===${NC}"

# Verificar que tenemos los archivos necesarios
if [[ ! -f "$SCRIPT_DIR/google-auth.json" ]]; then
    echo -e "${RED}ERROR: Archivo google-auth.json no encontrado${NC}"
    echo "Crea primero el archivo con las credenciales OAuth"
    exit 1
fi

# Verificar dependencias
echo "Verificando dependencias..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}ERROR: python3 no encontrado${NC}"
    exit 1
fi

if ! command -v curl &> /dev/null; then
    echo -e "${RED}ERROR: curl no encontrado${NC}"
    exit 1
fi

if ! command -v gog &> /dev/null; then
    echo -e "${YELLOW}ADVERTENCIA: gog no encontrado en PATH${NC}"
    echo "Instala gog desde: https://gogcli.sh/"
fi

# Renovar token por primera vez
echo -e "\n${GREEN}Renovando token por primera vez...${NC}"
if ! python3 "$SCRIPT_DIR/google-token-renew.py" > "$SCRIPT_DIR/token-renew.log" 2>&1; then
    echo -e "${RED}ERROR al renovar token. Ver log: $SCRIPT_DIR/token-renew.log${NC}"
    cat "$SCRIPT_DIR/token-renew.log"
    exit 1
fi

# Verificar que se creó el archivo .env
if [[ ! -f "$SCRIPT_DIR/google-token.env" ]]; then
    echo -e "${RED}ERROR: No se creó google-token.env${NC}"
    exit 1
fi

# Hacer scripts ejecutables
chmod +x "$SCRIPT_DIR/google-token-renew.py" "$SCRIPT_DIR/gog-wrapper.sh" 2>/dev/null || true

# Crear alias para conveniencia
echo -e "\n${GREEN}Creando alias...${NC}"
ALIAS_FILE="$SCRIPT_DIR/.google-aliases.sh"

cat > "$ALIAS_FILE" << 'EOF'
#!/bin/bash
# Aliases para Google Workspace
alias gog-token-renew="python3 $(dirname "${BASH_SOURCE[0]}")/google-token-renew.py"
alias gog-wrapper="$(dirname "${BASH_SOURCE[0]}")/gog-wrapper.sh"
alias gg="$(dirname "${BASH_SOURCE[0]}")/gog-wrapper.sh"

# Cargar token actual
if [[ -f "$(dirname "${BASH_SOURCE[0]}")/google-token.env" ]]; then
    source "$(dirname "${BASH_SOURCE[0]}")/google-token.env" 2>/dev/null || true
fi
EOF

chmod +x "$ALIAS_FILE"

echo -e "\n${GREEN}✅ Configuración completada exitosamente!${NC}"
echo -e "\n${YELLOW}📋 Instrucciones de uso:${NC}"
echo "1. Para usar gog con token automático:"
echo "   $SCRIPT_DIR/gog-wrapper.sh [comando]"
echo "   Ejemplo: $SCRIPT_DIR/gog-wrapper.sh gmail labels list --json"
echo ""
echo "2. Para renovar manualmente el token:"
echo "   python3 $SCRIPT_DIR/google-token-renew.py"
echo ""
echo "3. Para cargar los alias en tu shell:"
echo "   source $ALIAS_FILE"
echo "   Luego usa: gg gmail labels list --json"
echo ""
echo "4. Configurar renovación automática cada hora:"
echo "   Usa cron: 0 * * * * python3 $SCRIPT_DIR/google-token-renew.py"
echo ""
echo -e "${GREEN}📧 Cuenta configurada: laiaclawsanz@gmail.com${NC}"
echo -e "${GREEN}🔑 Servicios habilitados: Gmail, Calendar, Drive, Contacts, Docs, Sheets${NC}"

# Probar acceso básico
echo -e "\n${GREEN}Probando acceso a Gmail...${NC}"
if source "$SCRIPT_DIR/google-token.env" 2>/dev/null && [[ -n "${GOG_ACCESS_TOKEN:-}" ]]; then
    if timeout 10 gog --account laiaclawsanz@gmail.com --access-token "$GOG_ACCESS_TOKEN" gmail labels list --json 2>&1 | grep -q "INBOX"; then
        echo -e "✅ Acceso a Gmail confirmado"
    else
        echo -e "${YELLOW}⚠️  No se pudo verificar acceso (puede ser normal si hay problemas de red)${NC}"
    fi
fi

echo -e "\n${GREEN}🎉 Configuración finalizada!${NC}"