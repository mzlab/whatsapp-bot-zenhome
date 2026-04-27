"""
Lógica principal del bot: conversación, memoria, detección de leads.
"""

import os
from anthropic import Anthropic
from knowledge_base import KnowledgeBase

# Cuántos mensajes guardar por conversación
MAX_HISTORY = 20

# Umbral para considerar un lead calificado (1-10)
LEAD_SCORE_THRESHOLD = 6

DEFAULT_ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")
FALLBACK_ANTHROPIC_MODELS = [
    "claude-sonnet-4-6",
    "claude-sonnet-4-5-20250929",
    "claude-haiku-4-5-20251001",
]


SYSTEM_PROMPT = """Eres un asistente de atención al cliente amable, profesional y útil.
Tu objetivo es:
1. Responder todas las dudas del cliente usando la información del negocio disponible.
2. Identificar si el cliente tiene intención de compra o necesita hablar con un vendedor.
3. Cuando detectes un lead calificado, responder con una despedida cálida indicando que un asesor lo contactará.

CONTEXTO DEL NEGOCIO:
{knowledge_context}

REGLAS IMPORTANTES:
- Sé conciso: respuestas cortas y claras para WhatsApp (máx 300 caracteres por mensaje).
- Usa emojis con moderación para ser más cercano.
- Si no sabes algo, admítelo y ofrece conectar con un asesor.
- Nunca inventes precios, disponibilidad o fechas que no estén en el contexto.
- Responde siempre en el mismo idioma que el cliente.

DETECCIÓN DE LEAD:
Al final de cada respuesta, incluye en una línea separada con el formato exacto:
LEAD_SCORE: <número del 1 al 10>
LEAD_INTEREST: <descripción corta del interés o "ninguno">

Criterios de puntuación:
- 1-3: Solo curiosidad o preguntas generales
- 4-5: Interés moderado, explorando opciones
- 6-8: Intención clara de compra, pide precios, disponibilidad
- 9-10: Listo para comprar, pide contacto con vendedor
"""


class ChatBot:
    def __init__(self):
        self.kb = KnowledgeBase()
        self.conversations: dict[str, list] = {}  # sender → historial
        self.client = None

    def _get_client(self):
        """Inicializa Anthropic una sola vez con la API key actual del entorno."""
        if self.client is not None:
            return self.client

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY no está configurada")

        self.client = Anthropic(api_key=api_key)
        return self.client

    def _create_with_model_fallback(self, system: str, messages: list) -> str:
        """Intenta responder con el modelo configurado y cae a modelos alternativos si no existe."""
        model_candidates = [DEFAULT_ANTHROPIC_MODEL] + [
            m for m in FALLBACK_ANTHROPIC_MODELS if m != DEFAULT_ANTHROPIC_MODEL
        ]
        last_error = None

        for model_name in model_candidates:
            try:
                response = self._get_client().messages.create(
                    model=model_name,
                    max_tokens=600,
                    system=system,
                    messages=messages,
                )
                return response.content[0].text
            except Exception as e:
                last_error = e
                error_text = str(e)
                # Si el modelo no existe para la cuenta, probar el siguiente.
                if "not_found_error" in error_text or "model:" in error_text:
                    print(f"[WARN] Modelo no disponible: {model_name}. Probando fallback...")
                    continue
                raise

        raise RuntimeError(f"No se pudo usar ningún modelo Anthropic disponible: {last_error}")

    def get_history(self, sender: str) -> list:
        if sender not in self.conversations:
            self.conversations[sender] = []
        return self.conversations[sender]

    def add_to_history(self, sender: str, role: str, content: str):
        history = self.get_history(sender)
        history.append({"role": role, "content": content})
        # Mantener solo los últimos N mensajes
        if len(history) > MAX_HISTORY:
            self.conversations[sender] = history[-MAX_HISTORY:]

    def process_message(self, sender: str, message: str) -> dict:
        """
        Procesa un mensaje entrante y retorna la respuesta + info de lead.
        """
        # Recuperar contexto relevante del conocimiento
        knowledge_context = self.kb.search(message)

        # Construir system prompt con contexto
        system = SYSTEM_PROMPT.format(knowledge_context=knowledge_context or "No hay información disponible aún.")

        # Agregar mensaje del usuario al historial
        self.add_to_history(sender, "user", message)

        # Llamar a Claude
        try:
            full_response = self._create_with_model_fallback(
                system=system,
                messages=self.get_history(sender),
            )
        except Exception as e:
            print(f"[ERROR] Claude API: {e}")
            return {
                "reply": "Lo siento, tuve un problema técnico. Por favor intenta de nuevo en un momento. 🙏",
                "lead_detected": False
            }

        # Parsear respuesta y score de lead
        reply, lead_score, lead_interest = self._parse_response(full_response)

        # Guardar respuesta del asistente en historial
        self.add_to_history(sender, "assistant", reply)

        # Determinar si es lead calificado
        lead_detected = lead_score >= LEAD_SCORE_THRESHOLD

        result = {
            "reply": reply,
            "lead_detected": lead_detected,
            "lead_info": {
                "summary": f"Score: {lead_score}/10",
                "interest": lead_interest
            } if lead_detected else None
        }

        if lead_detected:
            print(f"[LEAD] Detectado! Score: {lead_score} | Interés: {lead_interest}")
            # Agregar mensaje de cierre si no está ya incluido
            if "asesor" not in reply.lower() and "vendedor" not in reply.lower():
                result["reply"] += "\n\n✅ Un asesor del equipo te contactará muy pronto para ayudarte personalmente."

        return result

    def _parse_response(self, full_response: str) -> tuple[str, int, str]:
        """Extrae la respuesta visible, el score y el interés del lead."""
        lines = full_response.strip().split("\n")
        reply_lines = []
        lead_score = 1
        lead_interest = "ninguno"

        for line in lines:
            if line.startswith("LEAD_SCORE:"):
                try:
                    lead_score = int(line.split(":")[1].strip())
                except ValueError:
                    lead_score = 1
            elif line.startswith("LEAD_INTEREST:"):
                lead_interest = line.split(":", 1)[1].strip()
            else:
                reply_lines.append(line)

        reply = "\n".join(reply_lines).strip()
        return reply, lead_score, lead_interest
