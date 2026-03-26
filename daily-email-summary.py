#!/usr/bin/env python3
"""
Tarea diaria de resumen de correos para Laia.
Se ejecuta a las 06:00 AM, lee correos nuevos desde la última ejecución,
los clasifica en automáticos/humanos y envía un resumen por Telegram.
"""

import json
import subprocess
import os
import sys
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional

# Configuración
WORKSPACE_DIR = Path("/root/.openclaw/workspace")
STATE_FILE = WORKSPACE_DIR / "email-summary-state.json"
if os.environ.get("EMAIL_SUMMARY_TEST"):
    STATE_FILE = WORKSPACE_DIR / "test_state.json"
GOG_WRAPPER = WORKSPACE_DIR / "gog-wrapper.sh"
TELEGRAM_CHAT_ID = "telegram:6940153396"  # Chat de Andreu

# Patrones para clasificación de correos automáticos
AUTO_PATTERNS = [
    r"no-?reply@",
    r"notifications?@",
    r"alert@",
    r"newsletter@",
    r"auto@",
    r"system@",
    r"billing@",
    r"support@",
    r"info@",
    r"mailer@",
    r"donotreply@",
    r"noreply@",
    r"@.*\.(com|org)\.(no-?reply|notifications)",
    r"^.*@amazon\.com$",
    r"^.*@github\.com$",
    r"^.*@twitter\.com$",
]

# Palabras clave en asunto que indican automático
AUTO_SUBJECT_KEYWORDS = [
    "notification",
    "alert",
    "newsletter",
    "weekly",
    "monthly",
    "digest",
    "receipt",
    "invoice",
    "bill",
    "statement",
    "security",
    "verification",
    "confirm",
    "welcome",
    "your order",
    "shipping",
    "tracking",
]

def load_state() -> Dict[str, Any]:
    """Carga el estado de la última ejecución."""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    # Estado por defecto: última ejecución hace 24 horas
    default_time = (datetime.utcnow() - timedelta(days=1)).isoformat() + 'Z'
    return {
        "last_run": default_time,
        "processed_ids": [],
        "last_run_timestamp": datetime.utcnow().timestamp() - 86400
    }

def save_state(state: Dict[str, Any]) -> None:
    """Guarda el estado de la ejecución actual."""
    state["last_run"] = datetime.utcnow().isoformat() + 'Z'
    state["last_run_timestamp"] = datetime.utcnow().timestamp()
    # Limitar lista de IDs procesados para no crecer indefinidamente
    state["processed_ids"] = state.get("processed_ids", [])[-1000:]  # Mantener últimos 1000
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)

def run_gog_command(args: List[str]) -> Dict[str, Any]:
    """Ejecuta un comando gog a través del wrapper y devuelve JSON parseado."""
    cmd = [str(GOG_WRAPPER)] + args
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=WORKSPACE_DIR)
        if result.returncode != 0:
            print(f"Error ejecutando gog: {result.stderr}", file=sys.stderr)
            return {}
        # El output puede tener líneas adicionales antes del JSON (como el note)
        lines = result.stdout.strip().split('\n')
        json_lines = []
        in_json = False
        for line in lines:
            if line.startswith('{') or line.startswith('['):
                in_json = True
            if in_json:
                json_lines.append(line)
        if not json_lines:
            return {}
        return json.loads('\n'.join(json_lines))
    except Exception as e:
        print(f"Excepción al ejecutar gog: {e}", file=sys.stderr)
        return {}

def get_new_messages(last_timestamp: float) -> List[Dict[str, Any]]:
    """Obtiene mensajes nuevos desde el último timestamp, incluyendo cuerpo."""
    seconds_ago = int(datetime.utcnow().timestamp() - last_timestamp)
    if seconds_ago < 60:
        seconds_ago = 60  # Mínimo 1 minuto para evitar duplicados recientes
    
    # Construir query Gmail con unidad apropiada
    if seconds_ago < 3600:  # menos de 1 hora
        query = f"newer_than:{seconds_ago//60}m"
    elif seconds_ago < 86400:  # menos de 1 día
        query = f"newer_than:{seconds_ago//3600}h"
    else:  # días
        query = f"newer_than:{seconds_ago//86400}d"
    
    # También limitar a INBOX para evitar correos archivados/eliminados
    search_query = f"in:inbox {query}"
    print(f"Buscando correos con query: {search_query}", file=sys.stderr)
    
    messages = []
    page_token = None
    max_results = 30  # Límite razonable para incluir cuerpo
    
    while True:
        cmd = ["gmail", "messages", "search", search_query, "--max", str(max_results), "--include-body", "--json"]
        if page_token:
            cmd.extend(["--page-token", page_token])
        
        data = run_gog_command(cmd)
        if not data or "messages" not in data:
            break
        
        messages.extend(data["messages"])
        
        page_token = data.get("nextPageToken")
        if not page_token:
            break
    
    print(f"Encontrados {len(messages)} mensajes nuevos", file=sys.stderr)
    return messages



def extract_email_address(from_field: str) -> Tuple[str, str]:
    """Extrae nombre y dirección de email del campo 'From'."""
    # Ejemplo: "Google <no-reply@accounts.google.com>"
    match = re.match(r'^(.*?)<([^>]+)>$', from_field.strip())
    if match:
        name = match.group(1).strip()
        email = match.group(2).strip()
        if not name:
            name = email
    else:
        # Si no hay formato <>, usar todo como nombre y extraer email si existe
        email_match = re.search(r'[\w\.-]+@[\w\.-]+', from_field)
        if email_match:
            email = email_match.group(0)
            name = from_field.replace(email, '').strip()
        else:
            email = from_field
            name = from_field
    return name, email

def is_automatic_email(from_field: str, subject: str, body: str) -> bool:
    """Determina si un correo es automático basado en remitente, asunto y contenido."""
    _, email = extract_email_address(from_field)
    email_lower = email.lower()
    subject_lower = subject.lower()
    body_lower = body.lower()
    
    # Patrones en remitente
    for pattern in AUTO_PATTERNS:
        if re.search(pattern, email_lower, re.IGNORECASE):
            return True
    
    # Palabras clave en asunto
    for keyword in AUTO_SUBJECT_KEYWORDS:
        if keyword in subject_lower:
            return True
    
    # Indicadores en cuerpo
    auto_body_indicators = [
        "unsubscribe",
        "click here",
        "view in browser",
        "do not reply",
        "this is an automated",
        "auto-generated",
        "confidentiality notice",
        "please do not respond",
    ]
    
    for indicator in auto_body_indicators:
        if indicator in body_lower:
            return True
    
    # Si el cuerpo es muy corto o parece ser una plantilla
    if len(body.strip()) < 100 and any(word in body_lower for word in ["thank", "confirm", "verify"]):
        return True
    
    return False

def summarize_automatic_emails(emails: List[Dict[str, Any]]) -> str:
    """Genera un resumen vago de correos automáticos."""
    if not emails:
        return "Nada relevante"
    
    # Contar tipos genéricos
    types = []
    for email in emails:
        subject = email.get("subject", "").lower()
        if any(word in subject for word in ["security", "alert", "alerta"]):
            types.append("alertas de seguridad")
        elif any(word in subject for word in ["newsletter", "digest", "weekly"]):
            types.append("newsletters")
        elif any(word in subject for word in ["receipt", "invoice", "bill", "payment"]):
            types.append("facturas o pagos")
        elif any(word in subject for word in ["notification", "notificación"]):
            types.append("notificaciones")
        else:
            types.append("mensajes automáticos")
    
    # Resumen vago
    unique_types = set(types)
    if len(unique_types) == 1:
        type_desc = list(unique_types)[0]
        return f"Algunos {type_desc} sin importancia"
    else:
        return "Varios mensajes automáticos de diversa índole"

def summarize_human_email(email: Dict[str, Any]) -> str:
    """Genera un resumen breve de un correo humano."""
    subject = email.get("subject", "")
    body_preview = email.get("body_preview", "")
    
    # Limitar longitud
    if len(body_preview) > 200:
        body_preview = body_preview[:200] + "..."
    
    # Extraer intención básica
    body_lower = body_preview.lower()
    if any(word in body_lower for word in ["hola", "hello", "hi", "buenos días", "buenas tardes"]):
        intent = "Saludo"
    elif any(word in body_lower for word in ["pregunta", "question", "duda", "consult"]):
        intent = "Pregunta"
    elif any(word in body_lower for word in ["reunión", "meeting", "llamada", "call"]):
        intent = "Solicitud de reunión"
    elif any(word in body_lower for word in ["trabajo", "job", "proyecto", "project"]):
        intent = "Asunto laboral"
    elif any(word in body_lower for word in ["gracias", "thank", "agrade"]):
        intent = "Agradecimiento"
    elif any(word in body_lower for word in ["urgente", "urgent", "importante", "important"]):
        intent = "Asunto urgente"
    else:
        intent = "Mensaje"
    
    # Si el asunto ya indica algo, usarlo
    if subject:
        subject_short = subject[:50] + ("..." if len(subject) > 50 else "")
        return f"{intent}: {subject_short}"
    else:
        return intent

def send_telegram_message(message: str) -> bool:
    """Envía un mensaje por Telegram usando sessions_send."""
    # Importar aquí para evitar dependencias circulares
    import requests
    import json as json_module
    
    # En lugar de usar sessions_send directamente (que requiere tool call),
    # vamos a ejecutar un comando de OpenClaw para enviar el mensaje
    # Usaremos curl a la API local de OpenClaw si está disponible
    # Alternativamente, podríamos usar el tool sessions_send desde el script principal
    # Pero es más fácil hacer que el script principal llame a sessions_send después de generar el mensaje
    # Por ahora, solo imprimimos y dejamos que el cron job maneje el envío
    print("=== MENSAJE PARA TELEGRAM ===")
    print(message)
    print("=============================")
    return True

def main():
    print(f"Iniciando resumen diario de correos a las {datetime.now()}", file=sys.stderr)
    
    # Cargar estado
    state = load_state()
    last_timestamp = state.get("last_run_timestamp", 0)
    processed_ids = set(state.get("processed_ids", []))
    
    # Obtener mensajes nuevos
    messages = get_new_messages(last_timestamp)
    if not messages:
        print("No hay mensajes nuevos.", file=sys.stderr)
        # Actualizar estado de todas formas
        save_state(state)
        return
    
    # Clasificar mensajes (ya incluyen cuerpo)
    automatic_emails = []
    human_emails_by_sender = {}
    
    for msg in messages:
        msg_id = msg.get("id")
        if not msg_id or msg_id in processed_ids:
            continue
        
        # Extraer información básica del mensaje (ya incluye cuerpo)
        from_field = msg.get("from", "")
        subject = msg.get("subject", "")
        body = msg.get("body", "")
        body_preview = body[:500] if body else ""
        
        # Clasificar
        if is_automatic_email(from_field, subject, body):
            automatic_emails.append({
                "id": msg_id,
                "from": from_field,
                "subject": subject,
                "body_preview": body_preview
            })
        else:
            name, email = extract_email_address(from_field)
            sender_key = email  # Agrupar por dirección de email
            
            if sender_key not in human_emails_by_sender:
                human_emails_by_sender[sender_key] = {
                    "name": name,
                    "email": email,
                    "emails": []
                }
            
            human_emails_by_sender[sender_key]["emails"].append({
                "id": msg_id,
                "subject": subject,
                "body_preview": body_preview
            })
        
        # Marcar como procesado
        processed_ids.add(msg_id)
    
    # Actualizar estado con IDs procesados
    state["processed_ids"] = list(processed_ids)
    
    # Construir mensaje
    lines = []
    lines.append("📬 Hola Andreu este es el resumen de tus correos de hoy.")
    lines.append("")
    
    # Resumen automáticos
    if automatic_emails:
        auto_summary = summarize_automatic_emails(automatic_emails)
        lines.append("🤖 Automáticos:")
        lines.append(f"- {auto_summary}")
    else:
        lines.append("🤖 Automáticos:")
        lines.append("- Nada")
    
    lines.append("")
    
    # Resumen humanos
    if human_emails_by_sender:
        lines.append("👤 Humanos:")
        for sender_key, sender_data in human_emails_by_sender.items():
            name = sender_data["name"]
            emails = sender_data["emails"]
            
            # Usar nombre o email
            display_name = name if name and "@" not in name else sender_key
            
            # Resumir el primer correo (o agregar conteo si hay varios)
            if emails:
                first_summary = summarize_human_email(emails[0])
                if len(emails) > 1:
                    lines.append(f"{display_name}:")
                    lines.append(f"- {first_summary}")
                    lines.append(f"- ... y {len(emails)-1} mensaje(s) más")
                else:
                    lines.append(f"{display_name}:")
                    lines.append(f"- {first_summary}")
    else:
        lines.append("👤 Humanos:")
        lines.append("- Nada")
    
    message = "\n".join(lines)
    
    # Guardar estado
    save_state(state)
    
    # Guardar mensaje en archivo (backup)
    with open(WORKSPACE_DIR / "last-email-summary.txt", "w") as f:
        f.write(message)
    
    # Imprimir mensaje a stdout para que el agente lo capture y envíe
    sys.stdout.write(message + "\n")
    print("Resumen generado y guardado.", file=sys.stderr)

if __name__ == "__main__":
    main()