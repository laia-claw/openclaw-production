# Documentación: Creación y Acceso a GitHub Codespace por SSH

## Resumen del Proceso
Despliegue exitoso de un Codespace con servidor web en puerto 8080, expuesto públicamente.

## Comandos Ejecutados y Resultados

### Paso 1: Creación del Repositorio
```bash
# Crear repositorio privado (ignorar error si ya existe)
GH_PROMPT_DISABLED=1 gh repo create sandbox-web --private
```
**Resultado:** Repositorio creado en `https://github.com/laia-claw/sandbox-web`

### Paso 2: Inicializar Repositorio (necesario para Codespace)
```bash
# Crear archivo inicial para que el repo no esté vacío
GH_PROMPT_DISABLED=1 gh api -X PUT repos/laia-claw/sandbox-web/contents/README.md \
  -f message="Initial commit" \
  -f content="IyBTYW5kYm94IFdlYg=="
```

### Paso 3: Crear Codespace
```bash
# Crear codespace usando API directa (el comando CLI tenía problemas con --json)
CS_NAME=$(GH_PROMPT_DISABLED=1 gh api -X POST repos/laia-claw/sandbox-web/codespaces \
  -f machine=basicLinux32gb \
  -f ref=main \
  --jq .name) && echo "Codespace creado: $CS_NAME"
```
**Resultado:** `Codespace creado: fuzzy-space-garbanzo-97pwv47wjxj4fr5x`

### Paso 4: Desplegar Servidor Web en el Codespace
```bash
# Crear archivo HTML y levantar servidor Python en segundo plano
GH_PROMPT_DISABLED=1 gh codespace ssh -c fuzzy-space-garbanzo-97pwv47wjxj4fr5x -- \
  "echo '<h1>Dashboard de Prueba OpenClaw</h1><p>El Codespace está vivo.</p>' > index.html && \
   nohup python3 -m http.server 8080 > server.log 2>&1 &"
```

### Paso 5: Verificar Servidor Interno
```bash
# Comprobar que el servidor está corriendo dentro del codespace
GH_PROMPT_DISABLED=1 gh codespace ssh -c fuzzy-space-garbanzo-97pwv47wjxj4fr5x -- \
  "curl -s http://localhost:8080"
```
**Resultado esperado:** `<h1>Dashboard de Prueba OpenClaw</h1><p>El Codespace está vivo.</p>`

### Paso 6: Configurar Puerto Público
```bash
# Listar puertos actuales (inicialmente vacío)
GH_PROMPT_DISABLED=1 gh codespace ports -c fuzzy-space-garbanzo-97pwv47wjxj4fr5x --json browseUrl,label,sourcePort,visibility

# Configurar visibilidad pública del puerto 8080
GH_PROMPT_DISABLED=1 gh codespace ports visibility 8080:public -c fuzzy-space-garbanzo-97pwv47wjxj4fr5x
```

### Paso 7: Verificar Configuración de Puerto
```bash
# Verificar que el puerto está configurado como público
GH_PROMPT_DISABLED=1 gh codespace ports -c fuzzy-space-garbanzo-97pwv47wjxj4fr5x --json browseUrl,label,sourcePort,visibility
```
**Resultado esperado:**
```json
[
  {
    "browseUrl": "https://fuzzy-space-garbanzo-97pwv47wjxj4fr5x-8080.app.github.dev",
    "label": "",
    "sourcePort": 8080,
    "visibility": "public"
  }
]
```

### Paso 8: Probar Acceso Público
```bash
# Verificar que la URL pública responde correctamente
curl -s "https://fuzzy-space-garbanzo-97pwv47wjxj4fr5x-8080.app.github.dev"
```
**Resultado esperado:** Contenido HTML del dashboard

## URL Final del Servicio
```
https://fuzzy-space-garbanzo-97pwv47wjxj4fr5x-8080.app.github.dev
```

## Comandos Útiles para Gestión

### Obtener ID del Codespace
```bash
# Obtener ID numérico del codespace
GH_PROMPT_DISABLED=1 gh api -X GET "user/codespaces" --jq '.codespaces[] | select(.name == "NOMBRE_DEL_CODESPACE") | .id'
```

### Ver Estado del Codespace
```bash
# Verificar estado (Available, Shutdown, etc.)
GH_PROMPT_DISABLED=1 gh api -X GET "user/codespaces" --jq '.codespaces[] | select(.name == "NOMBRE_DEL_CODESPACE") | .state'
```

### Ejecutar Comandos por SSH
```bash
# Formato básico
GH_PROMPT_DISABLED=1 gh codespace ssh -c NOMBRE_DEL_CODESPACE -- "comando_a_ejecutar"

# Ejemplo: ver procesos
GH_PROMPT_DISABLED=1 gh codespace ssh -c NOMBRE_DEL_CODESPACE -- "ps aux | grep python"
```

### Gestionar Puertos
```bash
# Listar puertos configurados
GH_PROMPT_DISABLED=1 gh codespace ports -c NOMBRE_DEL_CODESPACE --json browseUrl,label,sourcePort,visibility

# Cambiar visibilidad (private, org, public)
GH_PROMPT_DISABLED=1 gh codespace ports visibility PUERTO:VISIBILIDAD -c NOMBRE_DEL_CODESPACE

# Forward local (para desarrollo)
GH_PROMPT_DISABLED=1 gh codespace ports forward PUERTO_REMOTO:PUERTO_LOCAL -c NOMBRE_DEL_CODESPACE
```

## Problemas Encontrados y Soluciones

### 1. Repositorio Vacío
**Problema:** El Codespace no se podía crear porque el repositorio estaba vacío.
**Solución:** Crear un archivo inicial usando la API de GitHub.

### 2. Comando `gh codespace create` con `--json`
**Problema:** La flag `--json` no estaba disponible en esa versión del CLI.
**Solución:** Usar la API directa con `gh api -X POST`.

### 3. Puerto no Configurado Inicialmente
**Problema:** El puerto 8080 no aparecía en la lista de puertos.
**Solución:** Ejecutar `gh codespace ports visibility` para crearlo y configurarlo.

### 4. Visibilidad Pública con API
**Problema:** La API REST para puertos devolvía 404.
**Solución:** Usar el comando CLI `gh codespace ports visibility` en lugar de la API.

## Patrón de URL Pública
La URL pública sigue siempre este formato:
```
https://{NOMBRE_DEL_CODESPACE}-{PUERTO}.app.github.dev
```

## Notas Importantes
1. **GH_PROMPT_DISABLED=1** es esencial para evitar prompts interactivos
2. Los codespaces tienen un costo asociado (gratis para uso limitado)
3. El servidor Python se ejecuta en segundo plano con `nohup`
4. La visibilidad de puertos puede ser: `private`, `org`, o `public`

## Limpieza (Opcional)
```bash
# Eliminar codespace
GH_PROMPT_DISABLED=1 gh codespace delete -c NOMBRE_DEL_CODESPACE

# Eliminar repositorio
GH_PROMPT_DISABLED=1 gh repo delete sandbox-web --confirm
```

---
*Documentación creada el 2026-03-26 basada en la sesión de despliegue exitoso.*