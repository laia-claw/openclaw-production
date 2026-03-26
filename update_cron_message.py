#!/usr/bin/env python3
import json
import re

# Leer el archivo jobs.json
with open('/root/.openclaw/cron/jobs.json', 'r') as f:
    data = json.load(f)

# Encontrar el job con id 56b0f97a-0e73-4a56-8655-ed0e6a938434
target_id = "56b0f97a-0e73-4a56-8655-ed0e6a938434"
for job in data['jobs']:
    if job['id'] == target_id:
        old_message = job['payload']['message']
        print("Encontrado job. Modificando mensaje...")
        
        # Reemplazos clave
        new_message = old_message
        
        # 1. Añadir variable TIMESTAMP al inicio de las instrucciones (después de OBJETIVO?)
        # Buscar "## INSTRUCCIONES PASO A PASO" y añadir después
        timestamp_instruction = "\n### ANTES DE COMENZAR: Obtener timestamp\nEjecuta `TIMESTAMP=$(date '+%Y-%m-%d-%H-%M')` para obtener el timestamp que se usará en el nombre del archivo.\n"
        
        # Insertar después de "## INSTRUCCIONES PASO A PASO"
        instr_start = new_message.find("## INSTRUCCIONES PASO A PASO")
        if instr_start != -1:
            # Buscar el siguiente encabezado después de eso
            next_section = new_message.find("\n###", instr_start)
            if next_section != -1:
                # Insertar antes del primer ###
                new_message = new_message[:next_section] + timestamp_instruction + new_message[next_section:]
        
        # 2. Reemplazar report-YYYY-MM-DD.md por report-${TIMESTAMP}.md en todo el texto
        new_message = re.sub(r'report-YYYY-MM-DD\.md', 'report-${TIMESTAMP}.md', new_message)
        
        # 3. Reemplazar enlace en Telegram: https://github.com/andreuetsanz/news/blob/main/reports/report-YYYY-MM-DD.md
        new_message = re.sub(r'https://github\.com/andreuetsanz/news/blob/main/reports/report-YYYY-MM-DD\.md', 
                            'https://github.com/andreuetsanz/news/blob/main/reports/report-${TIMESTAMP}.md', 
                            new_message)
        
        # 4. Actualizar referencia a plantilla: ahora es report-2026-03-25-23-26.md
        new_message = re.sub(r'/root/\.openclaw/workspace/news/reports/report-2026-03-25\.md',
                            '/root/.openclaw/workspace/news/reports/report-2026-03-25-23-26.md',
                            new_message)
        
        # 5. En el paso 8, el enlace ya fue actualizado, pero también el texto "YYYY-MM-DD" en el mensaje de Telegram
        #    debería ser reemplazado por ${TIMESTAMP}? No, el mensaje de Telegram usa YYYY-MM-DD para la fecha, 
        #    pero también incluye hora de ejecución separada. Dejemos el YYYY-MM-DD en el texto, pero el enlace usa timestamp.
        #    El timestamp ya incluye fecha y hora, así que el enlace será correcto.
        
        # 6. Asegurar que en el paso 7, el commit message sigue usando YYYY-MM-DD (sin hora)
        #    Eso está bien.
        
        print("Mensaje modificado. Primeras 500 caracteres:")
        print(new_message[:500])
        
        # Actualizar el job en memoria
        job['payload']['message'] = new_message
        
        break

# Guardar de vuelta (solo para verificación, luego usaremos cron update)
with open('/root/.openclaw/workspace/jobs_modified.json', 'w') as f:
    json.dump(data, f, indent=2)

print("Archivo de jobs modificado guardado en /root/.openclaw/workspace/jobs_modified.json")
print("Ahora usar cron update para aplicar los cambios.")