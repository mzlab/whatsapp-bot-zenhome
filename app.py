"""
WhatsApp Chatbot - Atención al Cliente con IA
Stack: Python + Flask + Twilio + Claude API
"""

import os
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from dotenv import load_dotenv

load_dotenv()

from bot import ChatBot

app = Flask(__name__)
bot = ChatBot()

# Twilio credentials
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN  = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM")  # ej: whatsapp:+14155238886

twilio_client = None
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
else:
    print("[WARN] Twilio SID/Auth Token no configurados. No se enviarán notificaciones a ventas.")


@app.route("/webhook", methods=["POST"])
def webhook():
    """Recibe mensajes de WhatsApp vía Twilio."""
    incoming_msg = request.form.get("Body", "").strip()
    sender       = request.form.get("From", "")  # ej: whatsapp:+56912345678

    print(f"[MENSAJE] {sender}: {incoming_msg}")

    # Procesar con el bot
    result = bot.process_message(sender, incoming_msg)

    resp = MessagingResponse()
    resp.message(result["reply"])

    # Si detectó un lead, notificar al equipo de ventas
    if result.get("lead_detected"):
        try:
            notify_sales_team(sender, result["lead_info"])
        except Exception as e:
            # No bloquear la respuesta al cliente por fallas de notificación interna
            print(f"[LEAD] Error notificando a ventas: {e}")

    return str(resp)


@app.route("/", methods=["POST"])
def webhook_root():
    """Fallback: permite recibir webhooks si Twilio apunta a la raíz."""
    return webhook()


def notify_sales_team(customer_number: str, lead_info: dict):
    """Envía notificación al vendedor cuando se detecta un lead calificado."""
    if not twilio_client:
        print("[LEAD] Cliente Twilio no disponible; se omite notificación.")
        return

    sales_number = os.getenv("SALES_WHATSAPP_NUMBER")  # ej: whatsapp:+56987654321
    if not sales_number:
        print("[LEAD] No hay número de ventas configurado.")
        return

    if not TWILIO_WHATSAPP_FROM:
        print("[LEAD] TWILIO_WHATSAPP_FROM no está configurado.")
        return

    customer_clean = customer_number.replace("whatsapp:", "")
    mensaje = (
        f"🔥 *NUEVO LEAD CALIFICADO*\n\n"
        f"📱 Cliente: {customer_clean}\n"
        f"📋 Resumen: {lead_info.get('summary', 'Sin resumen')}\n"
        f"🎯 Interés: {lead_info.get('interest', 'No especificado')}\n\n"
        f"👉 Respóndele directo a su WhatsApp: {customer_clean}"
    )

    try:
        twilio_client.messages.create(
            body=mensaje,
            from_=TWILIO_WHATSAPP_FROM,
            to=sales_number
        )
        print("[LEAD] Notificación enviada al equipo de ventas.")
    except TwilioRestException as e:
        print(f"[LEAD] No se pudo enviar notificación a ventas: {e}")


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok", "knowledge_base": bot.kb.get_stats()}


if __name__ == "__main__":
    print("Bot iniciado. Cargando base de conocimiento...")
    bot.kb.load_documents("./docs")
    app.run(debug=True, port=5000)
