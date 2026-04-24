# 🤖 WhatsApp Chatbot - Guía de Configuración

## Estructura del Proyecto

```
whatsapp-bot/
├── app.py              # Servidor Flask + webhook de Twilio
├── bot.py              # Lógica del bot + detección de leads
├── knowledge_base.py   # Carga y búsqueda en PDFs/documentos
├── requirements.txt    # Dependencias Python
├── .env.example        # Variables de entorno (copiar a .env)
└── docs/               # 📁 Aquí van tus PDFs y archivos FAQ
    └── faq.txt         # Ejemplo incluido
```

---

## 1. Instalación

```bash
# Clonar o descargar el proyecto
cd whatsapp-bot

# Crear entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# Instalar dependencias
pip install -r requirements.txt
```

---

## 2. Configurar Variables de Entorno

```bash
cp .env.example .env
# Editar .env con tus credenciales reales
```

### Obtener credenciales:

**Anthropic (Claude):**
1. Ir a https://console.anthropic.com
2. API Keys → Create Key
3. Copiar en `ANTHROPIC_API_KEY`

**Twilio:**
1. Crear cuenta en https://www.twilio.com
2. Console → Account Info → copiar SID y Auth Token
3. Messaging → Try it out → Send a WhatsApp message
4. Guardar el número del sandbox (ej: +14155238886)

---

## 3. Agregar tu Contenido

Coloca tus archivos en la carpeta `docs/`:
- ✅ Archivos `.txt` o `.md` con preguntas frecuentes
- ✅ Archivos `.pdf` con catálogos, manuales, políticas
- El bot los indexará automáticamente al iniciar

---

## 4. Ejecutar Localmente

```bash
python app.py
# El servidor inicia en http://localhost:5000
```

### Exponer al internet con ngrok (para pruebas):

```bash
# Instalar ngrok: https://ngrok.com/download
ngrok http 5000
# Copia la URL HTTPS que te da (ej: https://abc123.ngrok.io)
```

---

## 5. Configurar Webhook en Twilio

1. Ir a https://console.twilio.com
2. Messaging → Sandbox Settings
3. En "When a message comes in" pegar:
   ```
   https://TU-URL-NGROK.ngrok.io/webhook
   ```
4. Método: HTTP POST
5. Guardar

---

## 6. Probar el Bot

1. Envía un WhatsApp al número del sandbox de Twilio
2. Primero debes unirte al sandbox con el código que te indica Twilio
3. ¡Listo! Empieza a chatear

---

## 7. Deploy en Producción

### Opción A: Railway (más fácil, gratis para empezar)
```bash
# Instalar Railway CLI
npm install -g @railway/cli
railway login
railway init
railway up
```

### Opción B: Render
1. Subir código a GitHub
2. Crear servicio en https://render.com
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Agregar variables de entorno en el dashboard

### Opción C: VPS (Ubuntu)
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
# Usar nginx como reverse proxy
```

---

## 8. Funcionamiento del Sistema de Leads

El bot evalúa cada conversación con un score del 1 al 10:

| Score | Significado | Acción |
|-------|-------------|--------|
| 1-3   | Solo curiosidad | Bot continúa normalmente |
| 4-5   | Interés moderado | Bot continúa + registra |
| 6-10  | Lead calificado 🔥 | Bot avisa + notifica vendedor |

Cuando se detecta un lead (score ≥ 6):
- El cliente recibe: *"Un asesor te contactará pronto"*
- El vendedor recibe en WhatsApp: número del cliente + resumen del interés

---

## 9. Personalización

### Cambiar el umbral de leads
En `bot.py`:
```python
LEAD_SCORE_THRESHOLD = 6  # Cambiar a 7 u 8 para ser más selectivo
```

### Personalizar el prompt del bot
En `bot.py`, modifica `SYSTEM_PROMPT` con:
- Nombre de tu empresa
- Tono de voz (formal, casual, etc.)
- Instrucciones específicas del negocio

### Múltiples vendedores
Para enrutar a diferentes vendedores según el tema,
modifica `notify_sales_team()` en `app.py`.

---

## Soporte

Para dudas sobre la API de Claude: https://docs.anthropic.com
Para dudas sobre Twilio: https://www.twilio.com/docs/whatsapp
