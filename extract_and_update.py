#!/usr/bin/env python3
import json
import subprocess
import sys

# Leer el archivo jobs_modified.json
with open('/root/.openclaw/workspace/jobs_modified.json', 'r') as f:
    data = json.load(f)

# Encontrar el job con id 56b0f97a-0e73-4a56-8655-ed0e6a938434
target_id = "56b0f97a-0e73-4a56-8655-ed0e6a938434"
target_job = None
for job in data['jobs']:
    if job['id'] == target_id:
        target_job = job
        break

if not target_job:
    print("Job no encontrado")
    sys.exit(1)

# Extraer el nuevo mensaje
new_message = target_job['payload']['message']

# Verificar que el mensaje tiene los cambios esperados
if 'report-${TIMESTAMP}.md' not in new_message:
    print("ERROR: El mensaje no contiene el patrón esperado")
    sys.exit(1)

print("Nuevo mensaje extraído. Longitud:", len(new_message))
print("Primeras 1000 caracteres:")
print(new_message[:1000])
print("\n...\n")

# Crear el patch para cron update
patch = {
    "payload": {
        "kind": "agentTurn",
        "message": new_message,
        "timeoutSeconds": 600
    }
}

# Guardar patch en un archivo temporal
with open('/root/.openclaw/workspace/cron_patch.json', 'w') as f:
    json.dump(patch, f, indent=2)

print("Patch guardado en /root/.openclaw/workspace/cron_patch.json")
print("Ahora ejecutar: cron update con jobId y este patch")

# Ahora usar el tool cron update (no podemos llamarlo directamente desde Python,
# pero podemos imprimir el comando para ejecutarlo manualmente)
print("\nPara aplicar los cambios, ejecuta:")
print(f"cron update jobId={target_id} patch='{json.dumps(patch)}'")