# ============================================================
# BOT_GENIE.PY — El "Genie" de Tienda Aurora (bot CON IA) 🧞
# ============================================================
#
# A diferencia del bot básico (que solo entiende comandos fijos),
# al Genie le puedes preguntar EN TUS PALABRAS y él se las arregla.
#
# El flujo completo, paso a paso:
#
#   Tú escribes:  "¿cuánto queda de la polera azul?"
#        │
#        ▼
#   1) obtener_esquema()      → le contamos a la IA QUÉ tablas y columnas
#                               existen (solo los nombres, NUNCA tus datos)
#   2) generar_sql()          → la IA traduce tu pregunta a SQL
#                               (el idioma de las bases de datos)
#   3) validar_sql()          → revisamos que la consulta solo LEA datos
#                               (nunca ejecutes a ciegas lo que dice una IA)
#   4) ejecutar_sql_seguro()  → la corremos en la base, en modo solo lectura
#   5) redactar_respuesta()   → la IA convierte la tabla de resultados
#                               en una respuesta amable en español
#        │
#        ▼
#   El bot te responde en Telegram 🤖
#
# OJO: las 5 funciones del flujo viven en funciones_negocio.py.
# Aquí NO las reescribimos: solo las conectamos. Esa es la gracia.
# ============================================================

import logging
import os
import sys
from pathlib import Path

# En Windows, la consola a veces no entiende los emojis ni los acentos
# y el programa se cae (o muestra símbolos raros) al imprimirlos.
# Con estas líneas le pedimos que use UTF-8, el alfabeto universal.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding and sys.stderr.encoding.lower() not in ("utf-8", "utf8"):
    sys.stderr.reconfigure(encoding="utf-8")  # por aquí salen los logs

# Este archivo vive en la subcarpeta 02_bot_telegram, pero el "cerebro"
# del negocio (funciones_negocio.py) vive en la carpeta de arriba.
# Con esta línea le decimos a Python: "busca también allá arriba".
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import funciones_negocio as fn

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (Application, ApplicationHandlerStop, CommandHandler,
                          MessageHandler, TypeHandler, filters)

# Cargamos las llaves secretas desde el archivo .env de la raíz del proyecto
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# ============================================================
# LOGGING: el "diario de vida" del bot.
#
# 👀 ESTO ES LO QUE EL INSTRUCTOR PROYECTA EN PANTALLA DURANTE EL
# TALLER: por cada mensaje, la consola muestra la PREGUNTA de la
# persona y el SQL que la IA generó para responderla. Así todos ven
# la "magia" por dentro, en vivo.
# ============================================================
logging.basicConfig(format="%(asctime)s | %(message)s", level=logging.INFO)
# Silenciamos el ruido interno de las librerías para que en pantalla
# se luzcan solo las preguntas y el SQL.
logging.getLogger("httpx").setLevel(logging.WARNING)
registro = logging.getLogger("genie")


# ============================================================
# 1. EL CORAZÓN DEL GENIE
# ============================================================

def responder_genie(pregunta):
    """Recibe una pregunta en español y devuelve la respuesta del Genie.

    Esta función NO necesita Telegram: conecta las piezas de
    funciones_negocio.py y maneja los errores con cariño, para que
    la persona nunca vea un mensaje técnico feo.
    """
    # 👀 Lo que se proyecta en pantalla: la pregunta tal cual llegó
    registro.info("PREGUNTA: %s", pregunta)

    # Paso 0: ¿tenemos la llave de la IA? Sin ella no hay magia.
    if not os.getenv("GEMINI_API_KEY"):
        return (
            "🔑 Configura tu API key de Gemini (mira el README).\n\n"
            "Es gratis: créala en https://aistudio.google.com/apikey y "
            "pégala en el archivo .env, en la línea GEMINI_API_KEY="
        )

    # Paso 1: el esquema (solo nombres de tablas y columnas, nunca datos)
    esquema = fn.obtener_esquema()

    # Paso 2: la IA traduce la pregunta a SQL
    try:
        sql = fn.generar_sql(pregunta, esquema)
    except Exception as error:
        registro.info("Falló la IA al generar el SQL: %s", error)
        return (
            "😓 No pude contactar a la IA en este momento. "
            "Espera unos segundos y vuelve a intentarlo."
        )

    # 👀 Lo que se proyecta en pantalla: el SQL que inventó la IA
    registro.info("SQL GENERADO: %s", sql)

    # Paso 3: ¿la consulta es segura? (solo se aceptan consultas que LEEN)
    if not fn.validar_sql(sql):
        return (
            "🛡 Esa pregunta no la puedo responder de forma segura, "
            "intenta reformularla."
        )

    # Paso 4: ejecutar la consulta (la base se abre en modo solo lectura)
    try:
        resultado = fn.ejecutar_sql_seguro(sql)
    except Exception as error:
        registro.info("Falló la ejecución del SQL: %s", error)
        return (
            "😕 No encontré cómo responder eso con los datos de la tienda. "
            "Intenta con otras palabras, por ejemplo: "
            "\"¿cuánto queda de la polera azul?\""
        )

    # Paso 5: la IA convierte la tabla de resultados en una respuesta amable
    try:
        return fn.redactar_respuesta(pregunta, resultado)
    except Exception as error:
        registro.info("Falló la redacción de la respuesta: %s", error)
        # Plan B: si la IA falla justo aquí, igual mostramos los datos
        if resultado.empty:
            return (
                "😕 No encontré resultados para esa pregunta. "
                "¿Probamos con otras palabras?"
            )
        return "📋 Esto fue lo que encontré:\n\n" + resultado.to_string(index=False)


# ============================================================
# 2. EL PORTERO 🚪 — ¿quién puede hablar con este bot?
# ============================================================
# Cualquier persona puede encontrar un bot en Telegram y escribirle,
# y este bot responde con datos de TU negocio. Por eso, antes de que
# cualquier "mesero" atienda, un PORTERO revisa la lista de invitados
# (la variable TELEGRAM_USUARIOS_AUTORIZADOS del archivo .env):
#
#   - Lista VACÍA → puerta abierta (modo taller: el público prueba
#     el bot con el QR en pantalla).
#   - Lista con IDs → solo esas personas (modo negocio real).
# ============================================================

async def portero(update, context):
    """Si la persona no está en la lista de invitados, la frena con amabilidad."""
    usuario = update.effective_user
    if usuario and not fn.usuario_autorizado(usuario.id):
        registro.info("ACCESO DENEGADO: %s (id %s)", usuario.first_name, usuario.id)
        if update.effective_message:
            await update.effective_message.reply_text(
                "🔒 Este bot es privado: solo responde a su dueño.\n\n"
                f"Tu ID de Telegram es {usuario.id}. Si el bot es tuyo, "
                "agrega ese número en el archivo .env, en la línea "
                "TELEGRAM_USUARIOS_AUTORIZADOS, y reinicia el bot."
            )
        # Esta señal detiene la atención: ningún mesero recibe el mensaje
        raise ApplicationHandlerStop


# ============================================================
# 3. LOS "HANDLERS" (los meseros del bot)
# ============================================================
# Un HANDLER es como un mesero: cada uno atiende UN tipo de mensaje.
# Este bot tiene solo dos meseros: uno para /start y otro que atiende
# CUALQUIER texto que la persona escriba (ahí entra el Genie).
#
# ¿Por qué "async"? Es la forma de decirle a Python: "mientras esperas
# una respuesta (de Telegram o de la IA), puedes atender a otra
# persona". Así el bot no se queda pegado con un solo cliente.
# ============================================================

async def comando_start(update, context):
    """El saludo del Genie, con ejemplos de preguntas."""
    texto = (
        "🧞 ¡Hola! Soy el *Genie de Tienda Aurora*.\n\n"
        "No necesitas comandos: pregúntame sobre tu negocio "
        "con tus propias palabras. Por ejemplo:\n\n"
        "• ¿cuánto queda de la polera azul?\n"
        "• ¿qué vendí más esta semana?\n"
        "• ¿qué productos debería reponer?\n"
        "• ¿cuánto vendí este mes en total?\n\n"
        "Escribe tu pregunta y yo reviso los datos por ti 😉"
    )
    await update.message.reply_text(texto, parse_mode="Markdown")


async def responder_mensaje(update, context):
    """Atiende cualquier texto libre: se lo pasa al Genie y responde."""
    pregunta = update.message.text
    respuesta = responder_genie(pregunta)
    # Enviamos sin formato Markdown: el texto de la IA a veces trae
    # símbolos que confunden a Telegram, y preferimos que siempre llegue.
    await update.message.reply_text(respuesta)


# ============================================================
# 4. ENCENDER EL BOT
# ============================================================

def main():
    """Arma el Genie y lo deja atendiendo preguntas."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        # Sin token no podemos partir, pero lo explicamos con calma
        print("🧞 Falta el token del bot de Telegram. Así se consigue (gratis):")
        print()
        print("  1. En Telegram, busca y abre @BotFather.")
        print("  2. Escríbele /newbot y sigue sus instrucciones.")
        print("  3. Copia el token que te entrega (se ve como 123456:ABC-DEF...).")
        print("  4. En la raíz del proyecto, copia .env.example como .env")
        print("     y pega tu token en la línea: TELEGRAM_BOT_TOKEN=")
        print()
        print("Después vuelve a ejecutar este archivo. ¡Nos vemos en Telegram! 👋")
        return

    app = Application.builder().token(token).build()

    # El portero va en el grupo -1: revisa CADA mensaje ANTES que
    # cualquier mesero, y puede frenarlo si la persona no está invitada.
    app.add_handler(TypeHandler(Update, portero), group=-1)

    # El mesero de /start...
    app.add_handler(CommandHandler("start", comando_start))
    # ...y el mesero estrella: atiende TODO texto que no sea un comando.
    # filters.TEXT = "solo mensajes de texto"; ~filters.COMMAND = "que
    # NO empiecen con /" (la virgulilla ~ significa "que no sea").
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, responder_mensaje))

    print("🧞 Genie de Tienda Aurora atendiendo. Presiona Ctrl+C para detenerlo.")
    print("👀 Aquí abajo verás cada PREGUNTA y el SQL que genera la IA:")
    app.run_polling()


# Este "if" hace que el bot SOLO arranque cuando ejecutas este archivo
# directamente. Si otro archivo lo importa (por ejemplo, para probar
# responder_genie), el bot no se enciende solo.
if __name__ == "__main__":
    main()
