#!/usr/bin/env python3
import json
import sys

# Leer el archivo cron_patch.json
with open('/root/.openclaw/workspace/cron_patch.json', 'r') as f:
    patch = json.load(f)

message = patch['payload']['message']

# Encontrar el PASO 5 y PASO 6
step5_start = message.find('### PASO 5: Filtrar y combinar')
if step5_start == -1:
    print("No se encontró PASO 5")
    sys.exit(1)

# Buscar el inicio del PASO 6 después del PASO 5
step6_start = message.find('### PASO 6: Generar informe Markdown', step5_start)
if step6_start == -1:
    print("No se encontró PASO 6")
    sys.exit(1)

# Insertar el nuevo paso 5.5 después del PASO 5 (antes del PASO 6)
new_step = """
### PASO 5.5: Traducir contenido al castellano
**IMPORTANTE:** Todo el contenido del informe debe estar en CASTELLANO.

Para cada elemento obtenido:

1. **Titulares de noticias:**
   - Traduce cada titular del inglés al castellano manteniendo el significado preciso.
   - Conserva nombres propios (Google, Apple, Microsoft, OpenAI, etc.) en su forma original.
   - Mantén siglas y términos técnicos (AI, LLM, GPU, etc.) en inglés si son universales.
   - Usa un estilo de traducción natural, conciso y periodístico.

2. **Descripciones de repositorios GitHub:**
   - Traduce la descripción de cada repositorio al castellano.
   - Si la descripción está vacía o es muy técnica, crea una descripción breve en castellano basada en el nombre del repositorio.
   - Conserva nombres de tecnologías, frameworks y herramientas en inglés (React, Rust, Docker, etc.).

3. **Verificación de traducción:**
   - Asegúrate de que TODOS los titulares y descripciones estén en castellano.
   - No incluyas texto en inglés a menos que sea un nombre propio o término técnico universal.

Ejemplo de traducción:
- Inglés: "Intel and LG Display may have beaten Apple with the best laptop battery life ever"
- Castellano: "Intel y LG Display podrían haber superado a Apple con la mejor autonomía de batería en portátiles"

Ejemplo de repositorio:
- Inglés: "AI agent skill that researches any topic across Reddit, X, YouTube, HN..."
- Castellano: "Habilidad de agente IA que investiga cualquier tema en Reddit, X, YouTube, HN..."

"""

# Construir el nuevo mensaje
part_before = message[:step6_start]  # Todo hasta antes del PASO 6
part_after = message[step6_start:]   # PASO 6 en adelante

# Modificar el PASO 6 para enfatizar que debe estar en castellano
part_after = part_after.replace(
    '### PASO 6: Generar informe Markdown',
    '### PASO 6: Generar informe Markdown EN CASTELLANO'
)

# Añadir nota sobre castellano en las instrucciones del informe
part_after = part_after.replace(
    'Mantén los resúmenes concisos.',
    'Mantén los resúmenes concisos y EN CASTELLANO. Todos los titulares y descripciones deben estar traducidos al castellano.'
)

# Insertar el nuevo paso
new_message = part_before + new_step + part_after

# También modificar el objetivo para mencionar castellano
if '## OBJETIVO' in new_message:
    # Añadir nota sobre castellano después del objetivo
    objetivo_pos = new_message.find('## OBJETIVO')
    end_of_objective = new_message.find('\n\n', objetivo_pos)
    if end_of_objective != -1:
        castellano_note = "\n**IMPORTANTE:** El informe completo debe estar en CASTELLANO (titulares traducidos, descripciones en castellano)."
        new_message = new_message[:end_of_objective] + castellano_note + new_message[end_of_objective:]

print("Mensaje modificado. Longitud original:", len(message))
print("Longitud nueva:", len(new_message))

# Verificar que se han añadido las modificaciones
if 'PASO 5.5:' in new_message and 'CASTELLANO' in new_message:
    print("✓ Modificaciones aplicadas correctamente")
else:
    print("✗ Error: modificaciones no aplicadas")
    sys.exit(1)

# Actualizar el patch
patch['payload']['message'] = new_message

# Guardar el nuevo patch
with open('/root/.openclaw/workspace/cron_patch_spanish.json', 'w') as f:
    json.dump(patch, f, indent=2)

print("Nuevo patch guardado en /root/.openclaw/workspace/cron_patch_spanish.json")

# Mostrar un preview
print("\n--- Preview de los cambios ---")
lines = new_message.split('\n')
for i, line in enumerate(lines):
    if 'PASO 5.5:' in line or 'CASTELLANO' in line or 'Traducir' in line:
        # Mostrar esta línea y las siguientes 3
        for j in range(max(0, i-1), min(len(lines), i+4)):
            print(lines[j])
        print("...")
        break