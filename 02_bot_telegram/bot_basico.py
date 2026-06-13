# ============================================================
# BOT_BASICO.PY — El bot de Telegram de Tienda Aurora (SIN IA)
# ============================================================
#
# Este bot responde COMANDOS: palabras que empiezan con "/" y que
# tú escribes en Telegram, como /stock o /ventas. No usa inteligencia
# artificial, así que es 100% predecible: siempre responde lo mismo
# ante el mismo comando. Es tu negocio en el bolsillo. 📱
#
# Comandos que entiende:
#   /start    → saludo y lista de comandos
#   /stock    → busca un producto y dice cuánto queda
#   /ventas   → resumen de ventas (hoy, semana o mes)
#   /alertas  → productos que hay que reponer
#   /top      → los 5 productos más vendidos del último mes
# ============================================================

import os
import sys
from pathlib import Path

# En Windows, la consola a veces no entiende los emojis ni los acentos
# y el programa se cae (o muestra símbolos raros) al imprimirlos.
# Con estas líneas le pedimos que use UTF-8, el alfabeto universal.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr.encoding and sys.stderr.encoding.lower() not in ("utf-8", "utf8"):
    sys.stderr.reconfigure(encoding="utf-8")  # por aquí salen los avisos de error

# Este archivo vive en la subcarpeta 02_bot_telegram, pero el "cerebro"
# del negocio (funciones_negocio.py) vive en la carpeta de arriba.
# Con esta línea le decimos a Python: "busca también allá arriba".
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import funciones_negocio as fn

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (Application, ApplicationHandlerStop, CommandHandler,
                          TypeHandler)

# Cargamos las llaves secretas desde el archivo .env de la raíz del proyecto
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


# ============================================================
# 1. LOS TEXTOS DE RESPUESTA
# ============================================================
# Cada función de esta sección ARMA el texto que el bot va a enviar.
# Las separamos de Telegram a propósito: así podemos probarlas en el
# computador sin necesitar celular ni internet.
# ============================================================

def texto_inicio():
    """El saludo de bienvenida cuando alguien escribe /start."""
    return (
        "👋 ¡Hola! Soy el asistente de *Tienda Aurora*.\n"
        "Te ayudo a revisar tu negocio desde el celular, donde estés.\n\n"
        "Esto es lo que sé hacer:\n\n"
        "🔎 `/stock polera` — busco un producto y te digo cuánto queda\n"
        "💰 `/ventas hoy` — resumen de ventas (también `semana` o `mes`)\n"
        "⚠ `/alertas` — productos que hay que reponer\n"
        "🏆 `/top` — los 5 más vendidos del último mes\n\n"
        "Escribe cualquiera de esos comandos y te respondo al tiro 😉"
    )


def texto_stock(busqueda):
    """Arma la respuesta de /stock: busca un producto en el inventario."""
    if not busqueda:
        # Si la persona escribió /stock sin decir qué busca, la ayudamos
        return (
            "🔎 Dime qué producto buscas. Por ejemplo:\n\n"
            "`/stock polera`\n"
            "`/stock vestido`\n"
            "`/stock zapatillas`"
        )

    inventario = fn.cargar_inventario()
    # Búsqueda PARCIAL y sin distinguir mayúsculas: "polera" encuentra
    # "Polera Gamer Negra" y también "POLERA básica". case=False es la
    # clave: significa "no te fijes en mayúsculas ni minúsculas".
    coincidencias = inventario[
        inventario["producto"].str.contains(busqueda, case=False, na=False)
    ]

    if coincidencias.empty:
        return (
            f"😕 No encontré nada parecido a *{busqueda}*.\n\n"
            "Prueba con una palabra más simple, por ejemplo:\n"
            "`/stock polera` o `/stock vestido`"
        )

    lineas = [f"🔎 Esto encontré para *{busqueda}*:\n"]
    # .head(5) = mostramos máximo 5 resultados para no llenar la pantalla
    for _, fila in coincidencias.head(5).iterrows():
        lineas.append(
            f"👕 *{fila['producto']}* (talla {fila['talla']}, {fila['color']})\n"
            f"     Quedan *{fila['stock_actual']}* unidades — "
            f"Precio: {fn.formatear_clp(fila['precio_venta'])}"
        )
        # Si el stock está bajo el mínimo, lo advertimos al tiro
        if fila["stock_actual"] < fila["stock_minimo"]:
            lineas.append("     ⚠ ¡Bajo el mínimo! Hay que reponer.")
        lineas.append("")  # línea en blanco entre productos

    if len(coincidencias) > 5:
        lineas.append(
            f"(hay {len(coincidencias) - 5} coincidencias más; "
            "afina la búsqueda para verlas)"
        )
    return "\n".join(lineas).strip()


def texto_ventas(periodo):
    """Arma la respuesta de /ventas para 'hoy', 'semana' o 'mes'."""
    nota = ""
    if not periodo:
        # Si no nos dicen el período, asumimos "hoy" y lo avisamos
        periodo = "hoy"
        nota = "_(No me dijiste el período, así que te muestro las de hoy)_\n\n"

    periodo = periodo.lower()
    if periodo not in ("hoy", "semana", "mes"):
        return (
            "🤔 Solo entiendo estos períodos:\n\n"
            "`/ventas hoy`\n`/ventas semana`\n`/ventas mes`"
        )

    # Toda la matemática vive en funciones_negocio.py, no aquí
    resumen = fn.ventas_periodo(fn.cargar_ventas(), periodo)
    nombres = {"hoy": "hoy", "semana": "los últimos 7 días", "mes": "los últimos 30 días"}
    return (
        f"{nota}💰 *Ventas de {nombres[periodo]}*\n\n"
        f"Total vendido: *{fn.formatear_clp(resumen['total'])}*\n"
        f"Unidades: {resumen['unidades']}\n"
        f"Transacciones: {resumen['transacciones']}"
    )


def texto_alertas():
    """Arma la respuesta de /alertas: productos bajo su stock mínimo."""
    bajos = fn.productos_stock_bajo(fn.cargar_inventario())
    if bajos.empty:
        return "✅ ¡Buenas noticias! Ningún producto está bajo su stock mínimo."

    lineas = [f"⚠ *Hay {len(bajos)} productos para reponer:*\n"]
    for _, fila in bajos.iterrows():
        lineas.append(
            f"• {fila['producto']} (talla {fila['talla']}): "
            f"quedan *{fila['stock_actual']}* y el mínimo es {fila['stock_minimo']}"
        )
    return "\n".join(lineas)


def texto_top():
    """Arma la respuesta de /top: los 5 más vendidos de los últimos 30 días."""
    top = fn.top_productos(fn.cargar_ventas(), n=5, dias=30)
    if top.empty:
        return "📭 No hay ventas registradas en los últimos 30 días."

    lineas = ["🏆 *Top 5 del último mes*\n"]
    for i, fila in top.iterrows():
        lineas.append(
            f"{i + 1}. *{fila['producto']}* — {fila['unidades']} unidades "
            f"({fn.formatear_clp(fila['total'])})"
        )
    return "\n".join(lineas)


# ============================================================
# 2. LOS "HANDLERS" (los meseros del bot)
# ============================================================
# Un HANDLER es como un mesero en un restaurante: cada uno atiende
# UN tipo de pedido. El mesero de /stock solo atiende /stock, el de
# /ventas solo atiende /ventas, y así.
#
# ¿Y por qué dicen "async"? Es la forma de decirle a Python:
# "mientras esperas que Telegram entregue una respuesta, puedes ir
# atendiendo a otra persona". Así el bot atiende a varios clientes
# a la vez sin quedarse pegado (como un buen mesero 😄).
# ============================================================

async def comando_start(update, context):
    # parse_mode="Markdown" le dice a Telegram que *esto* va en negrita
    await update.message.reply_text(texto_inicio(), parse_mode="Markdown")


async def comando_stock(update, context):
    # context.args = las palabras que vienen DESPUÉS del comando.
    # Si escriben "/stock polera azul", args es ["polera", "azul"].
    busqueda = " ".join(context.args)
    await update.message.reply_text(texto_stock(busqueda), parse_mode="Markdown")


async def comando_ventas(update, context):
    periodo = context.args[0] if context.args else ""
    await update.message.reply_text(texto_ventas(periodo), parse_mode="Markdown")


async def comando_alertas(update, context):
    await update.message.reply_text(texto_alertas(), parse_mode="Markdown")


async def comando_top(update, context):
    await update.message.reply_text(texto_top(), parse_mode="Markdown")


# ============================================================
# 3. EL PORTERO 🚪 — ¿quién puede hablar con este bot?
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
        print(f"🔒 Acceso denegado: {usuario.first_name} (id {usuario.id})")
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
# 4. ENCENDER EL BOT
# ============================================================

def main():
    """Arma el bot, le presenta a sus 'meseros' y lo deja atendiendo."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        # Sin token no podemos partir, pero lo explicamos con calma
        print("🤖 Falta el token del bot de Telegram. Así se consigue (gratis):")
        print()
        print("  1. En Telegram, busca y abre @BotFather.")
        print("  2. Escríbele /newbot y sigue sus instrucciones.")
        print("  3. Copia el token que te entrega (se ve como 123456:ABC-DEF...).")
        print("  4. En la raíz del proyecto, copia .env.example como .env")
        print("     y pega tu token en la línea: TELEGRAM_BOT_TOKEN=")
        print()
        print("Después vuelve a ejecutar este archivo. ¡Nos vemos en Telegram! 👋")
        return

    # Application = el bot completo, construido con nuestro token
    app = Application.builder().token(token).build()

    # El portero va en el grupo -1: revisa CADA mensaje ANTES que
    # cualquier mesero, y puede frenarlo si la persona no está invitada.
    app.add_handler(TypeHandler(Update, portero), group=-1)

    # Contratamos a los meseros: un handler por cada comando
    app.add_handler(CommandHandler("start", comando_start))
    app.add_handler(CommandHandler("stock", comando_stock))
    app.add_handler(CommandHandler("ventas", comando_ventas))
    app.add_handler(CommandHandler("alertas", comando_alertas))
    app.add_handler(CommandHandler("top", comando_top))

    print("🤖 Bot básico de Tienda Aurora atendiendo. Presiona Ctrl+C para detenerlo.")
    # run_polling = el bot le pregunta a Telegram cada pocos segundos
    # "¿llegó algún mensaje para mí?" y atiende los que aparezcan.
    app.run_polling()


# Este "if" hace que el bot SOLO arranque cuando ejecutas este archivo
# directamente. Si otro archivo lo importa (por ejemplo, para probar
# las funciones de texto), el bot no se enciende solo.
if __name__ == "__main__":
    main()
