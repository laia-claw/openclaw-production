#!/bin/bash

set -e

WORKSPACE="/root/.openclaw/workspace"
REPO_DIR="$WORKSPACE/memory-repo"
LOG_FILE="$WORKSPACE/memory-update.log"

echo "=== $(date) ===" >> "$LOG_FILE"

# Cambiar al directorio del repositorio
cd "$REPO_DIR"

# Configurar autenticación con token de GitHub CLI
GITHUB_TOKEN=$(gh auth token 2>/dev/null)
if [ -z "$GITHUB_TOKEN" ]; then
    echo "ERROR: No se pudo obtener el token de GitHub CLI" >> "$LOG_FILE"
    exit 1
fi

# Configurar URL remota con token
git remote set-url origin https://laia-claw:${GITHUB_TOKEN}@github.com/laia-claw/laia-memory.git

# Configurar identidad de git
git config user.email "laia@openclaw.ai"
git config user.name "Laia Claw"

# Actualizar el repositorio remoto primero
echo "Actualizando desde remoto..." >> "$LOG_FILE"
git fetch origin 2>&1 >> "$LOG_FILE"
git merge origin/main --no-edit 2>&1 >> "$LOG_FILE" || true

# Copiar archivos importantes del workspace al repositorio
echo "Copiando archivos del workspace..." >> "$LOG_FILE"
cp "$WORKSPACE"/IDENTITY.md "$WORKSPACE"/TOOLS.md "$WORKSPACE"/SOUL.md "$WORKSPACE"/USER.md "$WORKSPACE"/AGENTS.md "$REPO_DIR/" 2>&1 >> "$LOG_FILE"

# Copiar archivos de memoria diaria
mkdir -p "$REPO_DIR/memory"
cp "$WORKSPACE"/memory/*.md "$REPO_DIR/memory/" 2>&1 >> "$LOG_FILE" || true

# Verificar si hay cambios
if git status --porcelain | grep -q .; then
    echo "Hay cambios, preparando commit..." >> "$LOG_FILE"
    
    # Añadir todos los cambios
    git add . 2>&1 >> "$LOG_FILE"
    
    # Crear commit con fecha
    COMMIT_MESSAGE="Actualización automática: $(date '+%Y-%m-%d %H:%M:%S UTC')"
    git commit -m "$COMMIT_MESSAGE" 2>&1 >> "$LOG_FILE"
    
    # Hacer push
    echo "Subiendo cambios a GitHub..." >> "$LOG_FILE"
    git push origin main 2>&1 >> "$LOG_FILE"
    
    echo "✅ Cambios subidos exitosamente" >> "$LOG_FILE"
else
    echo "❌ No hay cambios, nada que subir" >> "$LOG_FILE"
fi

echo "" >> "$LOG_FILE"