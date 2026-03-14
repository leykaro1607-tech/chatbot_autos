import asyncio
import csv
import datetime
import os
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict, List, Text

from openai import OpenAI
from rasa_sdk import Action, FormValidationAction, Tracker
from rasa_sdk.events import SlotSet
from rasa_sdk.executor import CollectingDispatcher

# ── Parche de compatibilidad Windows ─────────────────────────────────────────
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# ── Cargar .env si existe (desarrollo local) ──────────────────────────────────
_env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
if os.path.isfile(_env_path):
    with open(_env_path, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                os.environ.setdefault(_k.strip(), _v.strip())

# ── Configuración desde variables de entorno ──────────────────────────────────
_openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
EMAIL_REMITENTE = os.environ.get("EMAIL_REMITENTE", "")
EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "")
LEADS_FILE = os.environ.get("LEADS_FILE", "leads.csv")

# ── Fichas técnicas embebidas ─────────────────────────────────────────────────
FICHAS_TECNICAS = {
    "yuan up": """
BYD YUAN UP 2026 — SUV 100% Eléctrica
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DIMENSIONES
  Largo: 4.310 mm | Ancho: 1.830 mm | Alto: 1.675 mm
  Distancia entre ejes: 2.620 mm | Pasajeros: 5
  Volumen de carga: 265 L | Llantas: 215/65 R17

MOTOR Y DESEMPEÑO
  Motor: Síncrono de imanes permanentes
  Potencia: 130 kW (174 HP) | Torque: 290 N·m
  0-100 km/h: 7,9 s | Velocidad máx: no especificada
  Autonomía NEDC: hasta 380 km
  Batería Blade LFP: 45 kWh

CARGA
  DC: EU COMBO 2 65 kW (≈1 h) | AC: 5,6 kW (≈8 h)

VERSIONES: 380 GS / 380 LUX (ADAS)
SEGURIDAD: AEB, ACC, BSD, LKA, RCTA, 6 airbags, cámara 360°
MULTIMEDIA: Pantalla 12.8'' giratoria, Apple CarPlay / Android Auto
""",

    "seagull": """
BYD SEAGULL — Hatchback 100% Eléctrico
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DIMENSIONES
  Largo: 3.780 mm | Ancho: 1.715 mm | Alto: 1.580 mm
  Distancia entre ejes: 2.500 mm | Pasajeros: 5
  Maletero: 230 L | Llantas: 175/55 R16

MOTOR Y DESEMPEÑO
  Motor: Síncrono de imanes permanentes
  Potencia: 55 kW (73,8 HP) | Torque: 135 N·m
  0-100 km/h: 13,5 s (GL) / 14,9 s (GS)
  Autonomía: 300 km NEDC (GL) / 400 km NEDC (GS)
  Batería Blade LFP: 30,08 kWh (GL) / 38 kWh (GS)

CARGA
  GL — DC 30 kW (≈0,7 h) / AC 5,6 kW (≈5,4 h)
  GS — DC 40 kW (≈1 h) / AC 5,6 kW (≈6,9 h)

VERSIONES: 300 GL / 400 GS
SEGURIDAD: AEB, ABS+EBD, HHC, 4 airbags, cámara reversa
MULTIMEDIA: Pantalla 10.1'' giratoria, Apple CarPlay / Android Auto
""",

    "song plus": """
BYD SONG PLUS EV — SUV Premium 100% Eléctrica
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DIMENSIONES
  Largo: 4.785 mm | Ancho: 1.890 mm | Alto: 1.668 mm
  Distancia entre ejes: 2.765 mm | Pasajeros: 5
  Zona de carga: 552 L | Llantas: 235/50 R19

MOTOR Y DESEMPEÑO
  Tracción: Delantera
  Potencia: 160 kW (214 HP) | Torque: 310 N·m
  0-100 km/h: 9,3 s | Velocidad máx: 175 km/h
  Autonomía WLTC: hasta 405 km
  Batería Blade LFP: 71,8 kWh

CARGA
  DC: CCS Combo2 115 kW (≈1 h) | AC: 5,6 kW (≈13 h)

VERSIÓN: GS
SEGURIDAD: AEB, ACC, BSD, LKA, RCTA, RCTB, 7 airbags, cámara 360°
MULTIMEDIA: Pantalla 12.8'' giratoria, Apple CarPlay / Android Auto, 9 parlantes
EXTRAS: Techo panorámico, A/C dual, volante calefactado
""",

    "shark": """
BYD SHARK — Pick-up Súper Híbrida Enchufable (PHEV)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DIMENSIONES
  Largo: 5.457 mm | Ancho: 1.971 mm | Alto: 1.925 mm
  Distancia entre ejes: 3.260 mm | Asientos: 5
  Capacidad de arrastre: 2.500 kg

MOTOR Y DESEMPEÑO
  Sistema: EHS — Híbrido enchufable AWD inteligente
  Potencia total: 135 kW (181 HP)
  Motor delantero: 170 kW (228 HP) | Trasero: 150 kW (201 HP)
  Torque total: 500 N·m | 0-100 km/h: 5,7 s
  Velocidad máx: 160 km/h

AUTONOMÍA
  Eléctrica NEDC: 100 km | Combinada NEDC: 840 km
  Batería Blade LFP: 29,6 kWh

CARGA
  DC: CCS2 (30%-80% en 25 min) | AC: 2 h 45 min
  Función VtoL (descarga al exterior)

VERSIÓN: GS
SEGURIDAD: AEB, ACC, BSD, LDW, RCTA, airbags frontales + cortina
MULTIMEDIA: Pantalla 12,8'' giratoria, GPS, 8 parlantes, Dirac Audio
EXTRAS: Batea con toma de corriente, jaula antivuelco opcional
"""
}

# Alias para búsqueda flexible
ALIAS_MODELOS = {
    "yuan up": "yuan up",
    "yuanup": "yuan up",
    "song plus": "song plus",
    "song plus ev": "song plus",
    "songplus": "song plus",
    "seagull": "seagull",
    "gaviota": "seagull",
    "shark": "shark",
    "tiburón": "shark",
}

CONOCIMIENTO_IA = """
Eres un asesor experto en vehículos BYD para Colombia. Solo vendes estos modelos:
- BYD Yuan Up: SUV eléctrica, 380 km NEDC, 130 kW, batería Blade 45 kWh
- BYD Seagull: Hatchback eléctrico urbano, hasta 400 km NEDC, 55 kW, batería Blade 38 kWh
- BYD Song Plus EV: SUV premium eléctrica, 405 km WLTC, 160 kW, batería Blade 71,8 kWh
- BYD Shark: Pick-up híbrida enchufable, 840 km combinados, AWD inteligente, batería Blade 29,6 kWh

Reglas:
- No inventes precios exactos, di que un asesor los confirmará.
- No hables de otras marcas ni de motos.
- Responde en español, de forma breve y amigable.
- Si preguntan por tecnología Blade Battery: es una batería de fosfato de litio (LFP) con alta seguridad ante perforación, aplastamiento y fuego.
"""


def _buscar_ficha(modelo: str) -> str:
    """Retorna la ficha técnica del modelo o un mensaje genérico."""
    if not modelo:
        return ""
    clave = ALIAS_MODELOS.get(modelo.lower().strip())
    return FICHAS_TECNICAS.get(clave, "") if clave else ""


# ── 1. Validación del formulario ──────────────────────────────────────────────
class ValidateRegistrationForm(FormValidationAction):
    def name(self) -> Text:
        return "validate_registration_form"

    def validate_nombre(self, slot_value: Any, dispatcher: CollectingDispatcher,
                        tracker: Tracker, domain: Dict[Text, Any]) -> Dict[Text, Any]:
        texto = slot_value.strip()
        bloqueadas = ["mazda", "toyota", "motos", "precio", "costo", "valor"]
        if not texto or len(texto.split()) > 4 or any(p in texto.lower() for p in bloqueadas):
            dispatcher.utter_message(text="Por favor indícame solo tu nombre de pila (ej: Carlos). 😊")
            return {"nombre": None}
        return {"nombre": texto.title()}

    def validate_telefono(self, slot_value: Any, dispatcher: CollectingDispatcher,
                          tracker: Tracker, domain: Dict[Text, Any]) -> Dict[Text, Any]:
        numeros = "".join(filter(str.isdigit, slot_value))
        if len(numeros) < 7:
            dispatcher.utter_message(text="Necesito un número de WhatsApp válido para contactarte.")
            return {"telefono": None}
        return {"telefono": numeros}

    def validate_email(self, slot_value: Any, dispatcher: CollectingDispatcher,
                       tracker: Tracker, domain: Dict[Text, Any]) -> Dict[Text, Any]:
        if "@" not in slot_value or "." not in slot_value:
            dispatcher.utter_message(text="Ese correo no parece válido. Ejemplo: cliente@correo.com")
            return {"email": None}
        return {"email": slot_value.lower().strip()}


# ── 2. Consultoría técnica con GPT ────────────────────────────────────────────
class ActionManejarInterrupcionIA(Action):
    def name(self) -> Text:
        return "action_manejar_interrupcion_ia"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        user_msg = tracker.latest_message.get("text", "")
        modelo_slot = tracker.get_slot("modelo") or ""
        ficha = _buscar_ficha(modelo_slot)
        contexto_extra = f"\nFicha técnica del modelo consultado:\n{ficha}" if ficha else ""

        prompt = (f"{CONOCIMIENTO_IA}{contexto_extra}\n\n"
                  f"El usuario pregunta: '{user_msg}'\n"
                  f"Responde de forma breve y profesional.")
        try:
            response = _openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": prompt}],
                temperature=0.5,
                max_tokens=300,
            )
            dispatcher.utter_message(text=response.choices[0].message.content)
        except Exception as e:
            print(f"[OPENAI ERROR] {e}")
            dispatcher.utter_message(
                text="Nuestra tecnología Blade Battery es líder en seguridad. Un asesor te dará todos los detalles. 🔋"
            )
        return []


# ── 3. Guardar lead y enviar email ────────────────────────────────────────────
class ActionGuardarLead(Action):
    def name(self) -> Text:
        return "action_guardar_lead"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        nombre = tracker.get_slot("nombre") or "Cliente"
        telefono = tracker.get_slot("telefono") or "N/A"
        email_usuario = tracker.get_slot("email") or ""
        modelo = tracker.get_slot("modelo") or "eléctrico BYD"
        ficha = _buscar_ficha(modelo)

        # A. Guardar en CSV
        existe = os.path.isfile(LEADS_FILE)
        try:
            with open(LEADS_FILE, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not existe:
                    writer.writerow(["Fecha", "Nombre", "Telefono", "Email", "Modelo"])
                writer.writerow([
                    datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    nombre, telefono, email_usuario, modelo
                ])
        except Exception as e:
            print(f"[CSV ERROR] {e}")

        # B. Enviar email con ficha técnica
        if email_usuario and EMAIL_REMITENTE and EMAIL_PASSWORD:
            try:
                msg = MIMEMultipart()
                msg["From"] = EMAIL_REMITENTE
                msg["To"] = email_usuario
                msg["Subject"] = f"Tu información BYD {modelo.title()} — {nombre}"

                ficha_texto = f"\n\nFICHA TÉCNICA:\n{ficha}" if ficha else ""
                cuerpo = f"""Hola {nombre},

Gracias por tu interés en el BYD {modelo.title()}.{ficha_texto}

Un asesor te contactará pronto al número {telefono}.

Atentamente,
Equipo BYD Colombia
"""
                msg.attach(MIMEText(cuerpo, "plain", "utf-8"))
                with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                    server.login(EMAIL_REMITENTE, EMAIL_PASSWORD)
                    server.send_message(msg)
                print(f"[EMAIL OK] → {email_usuario}")
            except Exception as e:
                print(f"[EMAIL ERROR] {e}")

        dispatcher.utter_message(
            text=f"¡Listo {nombre}! Registramos tu interés en el BYD {modelo.title()}. "
                 f"Revisa tu correo y pronto te contactamos. 🚀"
        )
        return [SlotSet("modelo", None), SlotSet("email", None)]
