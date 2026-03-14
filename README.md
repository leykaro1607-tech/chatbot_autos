# BYD Bot — Ventas Colombia

Chatbot de ventas para BYD Colombia construido con Rasa 3.6 + GPT.

## Variables de entorno requeridas

Copia `.env.example` a `.env` y completa los valores:

| Variable | Descripción |
|---|---|
| `OPENAI_API_KEY` | Llave de OpenAI |
| `EMAIL_REMITENTE` | Gmail desde el que se envían fichas |
| `EMAIL_PASSWORD` | App Password de Gmail (16 caracteres) |
| `TELEGRAM_TOKEN` | Token del bot de Telegram |
| `TELEGRAM_BOT_NAME` | Username del bot (sin @) |
| `TELEGRAM_WEBHOOK_URL` | URL pública del servidor Rasa |

## Correr localmente

```bash
# 1. Entrenar el modelo
docker compose run rasa train

# 2. Levantar servicios
docker compose up
```

## Deploy en Railway

1. Conecta el repo en Railway
2. Crea **dos servicios**: uno para `Dockerfile` (Rasa) y otro para `Dockerfile.actions` (Actions)
3. Agrega las variables de entorno en cada servicio
4. El actions server debe estar en la misma red privada que Rasa

## Modelos incluidos en el bot

- BYD Yuan Up (SUV eléctrica, 380 km)
- BYD Seagull (Hatchback eléctrico, 400 km)
- BYD Song Plus EV (SUV premium, 405 km)
- BYD Shark (Pick-up híbrida enchufable, 840 km combinados)
