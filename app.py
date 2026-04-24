"""
WhatsApp Chatbot - Atención al Cliente con IA
Stack: Python + Flask + Twilio + Claude API
"""

import os
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client
from dotenv import load_dotenv
from bot import ChatBot

load_dotenv()

app = Flask(__name__)
bot = ChatBot()

# Twilio credentials
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN  = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM")  # ej: whatsapp:+14155238886

twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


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
        notify_sales_team(sender, result["lead_info"])

    return str(resp)


def notify_sales_team(customer_number: str, lead_info: dict):
    """Envía notificación al vendedor cuando se detecta un lead calificado."""
    sales_number = os.getenv("SALES_WHATSAPP_NUMBER")  # ej: whatsapp:+56987654321
    if not sales_number:
        print("[LEAD] No hay número de ventas configurado.")
        return

    customer_clean = customer_number.replace("whatsapp:", "")
    mensaje = (
        f"🔥 *NUEVO LEAD CALIFICADO*\n\n"
        f"📱 Cliente: {customer_clean}\n"
        f"📋 Resumen: {lead_info.get('summary', 'Sin resumen')}\n"
        f"🎯 Interés: {lead_info.get('interest', 'No especificado')}\n\n"
        f"👉 Respóndele directo a su WhatsApp: {customer_clean}"
    )

    twilio_client.messages.create(
        body=mensaje,
        from_=TWILIO_WHATSAPP_FROM,
        to=sales_number
    )
    print(f"[LEAD] Notificación enviada al equipo de ventas.")


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok", "knowledge_base": bot.kb.get_stats()}


if __name__ == "__main__":
    print("Bot iniciado. Cargando base de conocimiento...")
    bot.kb.load_documents("./docs")
    app.run(debug=True, port=5000)
