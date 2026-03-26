# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## GitHub Configuration

### Usuario de Andreu
- **GitHub User:** andreuetsanz (Andreu Sanz)
- **URL:** https://github.com/andreuetsanz
- **Política:** Añadir como colaborador con permisos de administrador en TODOS los repositorios creados

### Procedimiento para crear repositorios:
1. Crear repositorio: `gh repo create <nombre> --private/public --description "descripción"`
2. Añadir a Andreu como colaborador: `gh api -X PUT repos/<usuario>/<repositorio>/collaborators/andreuetsanz -f permission=admin`
3. Verificar: `gh api repos/<usuario>/<repositorio>/collaborators`

### Comando rápido:
```bash
# Crear repo y añadir a Andreu
create_repo_with_andreu() {
  REPO_NAME=$1
  VISIBILITY=${2:-private}
  DESC=${3:-""}
  
  gh repo create $REPO_NAME --$VISIBILITY --description "$DESC"
  gh api -X PUT repos/$(gh api user --jq .login)/$REPO_NAME/collaborators/andreuetsanz -f permission=admin
  echo "✅ Repositorio $REPO_NAME creado y Andreu añadido como admin"
}
```

### Política de visibilidad de repositorios

- **Por defecto:** Todos los repositorios creados deben ser **privados** (`--private`)
- **Excepciones:**
  1. Cuando no sea posible técnicamente (ej: forks de repos públicos, errores de la API)
  2. Cuando Andreu lo indique explícitamente (ej: `--public` o instrucción verbal)
- **Justificación:** Seguridad y control sobre el código y configuración compartida

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

## Google Workspace Configuration

### Cuenta de Google configurada
- **Email:** `laiaclawsanz@gmail.com`
- **Servicios habilitados:** Gmail, Calendar, Drive, Contacts, Docs, Sheets
- **Configuración:** OAuth 2.0 con refresh token almacenado localmente

### Archivos de configuración
1. **`google-auth.json`** - Credenciales OAuth (client_id, client_secret, refresh_token)
2. **`google-token.env`** - Access token actual (auto-renovable)
3. **`google-token-renew.py`** - Script para renovar token (usa curl)
4. **`gog-wrapper.sh`** - Wrapper que carga token automáticamente
5. **`.google-aliases.sh`** - Aliases para shell

### Comandos de uso
```bash
# Renovar token manualmente
python3 google-token-renew.py

# Usar gog con token automático
./gog-wrapper.sh [comando]
# Ejemplo: ./gog-wrapper.sh gmail labels list --json

# Cargar aliases y usar gg
source .google-aliases.sh
gg gmail labels list --json
```

### Renovación automática
Para renovación automática cada hora, usar cron:
```bash
0 * * * * cd /root/.openclaw/workspace && python3 google-token-renew.py
```

### Seguridad
- El archivo `google-token.env` tiene permisos 600 (solo lectura para owner)
- El refresh token es válido hasta que se revoque manualmente
- Los access tokens expiran en 1 hora y se renuevan automáticamente

### Notas
- **No usar `gog auth add` directamente** - usa el wrapper
- El archivo `client_secret.json` original puede eliminarse del workspace
- Para revocar acceso: ir a https://myaccount.google.com/security → "Third-party apps with account access"

---

Add whatever helps you do your job. This is your cheat sheet.
