# ============================================================
# FUNCIONES_NEGOCIO.PY — El "cerebro" compartido de Tienda Aurora
# ============================================================
#
# Este archivo contiene TODA la lógica del negocio en un solo lugar.
#
# ¿Por qué? Porque es la idea más importante del taller:
#
#   * Los NOTEBOOKS son el laboratorio: ahí experimentas y entiendes
#     cada función paso a paso.
#   * Las APPS (el dashboard, el bot de Telegram, el generador de
#     publicaciones) son el producto: usan EXACTAMENTE las mismas
#     funciones, sin copiar y pegar código.
#
# Si mañana cambias cómo se calcula la utilidad, lo cambias AQUÍ
# una sola vez, y el dashboard, el bot y los notebooks se actualizan.
# ============================================================

import os
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

# ------------------------------------------------------------
# RUTAS: dónde viven los datos
# ------------------------------------------------------------
# Usamos pathlib para que las rutas funcionen sin importar desde
# qué carpeta se ejecute el programa (notebook, dashboard o bot).
RUTA_PROYECTO = Path(__file__).resolve().parent
RUTA_DATOS = RUTA_PROYECTO / "datos"
RUTA_DB = RUTA_DATOS / "negocio.db"

# Cargamos las "llaves" secretas (API keys) desde el archivo .env
load_dotenv(RUTA_PROYECTO / ".env")

# Modelos de Gemini que intentaremos usar, en orden de preferencia.
# "gemini-flash-latest" es un alias que Google mantiene apuntando al
# flash más reciente; si no existe, probamos versiones concretas.
MODELOS_GEMINI = ["gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]

# Aquí recordamos el modelo que ya nos respondió bien, para no volver
# a probar los que fallan en cada consulta (parte como "ninguno").
_modelo_que_funciona = None


# ============================================================
# 1. CARGAR LOS DATOS (leer las planillas Excel)
# ============================================================

def cargar_inventario(ruta=None):
    """Lee la planilla de inventario y la devuelve como tabla (DataFrame).

    Un DataFrame es como una hoja de Excel dentro de Python:
    tiene filas, columnas y se puede filtrar y calcular sobre ella.
    """
    ruta = Path(ruta) if ruta else RUTA_DATOS / "inventario.xlsx"
    return pd.read_excel(ruta)


def cargar_ventas(ruta=None):
    """Lee la planilla de ventas y devuelve la tabla con fechas listas para usar."""
    ruta = Path(ruta) if ruta else RUTA_DATOS / "ventas.xlsx"
    ventas = pd.read_excel(ruta)
    # Convertimos la columna fecha a formato de fecha real
    # (así Python puede comparar "esta semana", "este mes", etc.)
    ventas["fecha"] = pd.to_datetime(ventas["fecha"])
    return ventas


# ============================================================
# 2. CÁLCULOS DEL NEGOCIO (utilidad, stock, ventas)
# ============================================================

def calcular_utilidad(inventario):
    """Agrega a la tabla de inventario las columnas de margen.

    - margen_unitario: cuánto ganas por cada unidad vendida ($).
    - margen_pct: qué porcentaje del precio de venta es ganancia (%).
    - valor_stock: cuánta plata tienes "parada" en ese producto.
    """
    df = inventario.copy()
    df["margen_unitario"] = df["precio_venta"] - df["costo_unitario"]
    df["margen_pct"] = (df["margen_unitario"] / df["precio_venta"] * 100).round(1)
    df["valor_stock"] = df["stock_actual"] * df["costo_unitario"]
    return df


def productos_stock_bajo(inventario):
    """Devuelve solo los productos cuyo stock está bajo el mínimo (¡hay que reponer!)."""
    return inventario[inventario["stock_actual"] < inventario["stock_minimo"]].copy()


def ventas_periodo(ventas, periodo="mes"):
    """Resume las ventas de un período: 'hoy', 'semana' (7 días) o 'mes' (30 días).

    Devuelve un diccionario con:
    - total: plata total vendida en el período ($).
    - unidades: cuántas unidades se vendieron.
    - transacciones: cuántas ventas (boletas) hubo.
    """
    hoy = pd.Timestamp.now().normalize()  # hoy a las 00:00
    dias_por_periodo = {"hoy": 0, "semana": 6, "mes": 29}
    if periodo not in dias_por_periodo:
        raise ValueError("El período debe ser 'hoy', 'semana' o 'mes'")

    desde = hoy - timedelta(days=dias_por_periodo[periodo])
    del_periodo = ventas[ventas["fecha"] >= desde]
    return {
        "total": float(del_periodo["total"].sum()),
        "unidades": int(del_periodo["cantidad"].sum()),
        "transacciones": int(len(del_periodo)),
    }


def top_productos(ventas, n=5, dias=30):
    """Devuelve los n productos más vendidos de los últimos `dias` días.

    La tabla resultante tiene: producto, unidades vendidas y total en $.
    """
    desde = pd.Timestamp.now().normalize() - timedelta(days=dias - 1)
    del_periodo = ventas[ventas["fecha"] >= desde]
    resumen = (
        del_periodo.groupby("producto", as_index=False)
        .agg(unidades=("cantidad", "sum"), total=("total", "sum"))
        .sort_values("unidades", ascending=False)
        .head(n)
    )
    return resumen.reset_index(drop=True)


def utilidad_por_producto(ventas, inventario):
    """Cruza ventas con inventario para saber cuánto GANASTE con cada producto.

    Ganancia = (precio de venta - costo) x unidades vendidas.
    """
    costos = inventario[["id", "costo_unitario"]].rename(columns={"id": "id_producto"})
    df = ventas.merge(costos, on="id_producto", how="left")
    df["utilidad"] = (df["precio_unitario"] - df["costo_unitario"]) * df["cantidad"]
    resumen = (
        df.groupby(["id_producto", "producto"], as_index=False)
        .agg(
            unidades=("cantidad", "sum"),
            ingresos=("total", "sum"),
            utilidad=("utilidad", "sum"),
        )
        .sort_values("utilidad", ascending=False)
    )
    return resumen.reset_index(drop=True)


def formatear_clp(valor):
    """Convierte un número en texto con formato de pesos chilenos: $12.990"""
    return "$" + f"{round(valor):,}".replace(",", ".")


def usuario_autorizado(id_usuario):
    """Revisa si una persona puede usar los bots de Telegram.

    Cualquiera puede encontrar tu bot en Telegram y escribirle... y este
    bot responde con datos de TU negocio. Esta función es el "portero":

    - Si TELEGRAM_USUARIOS_AUTORIZADOS está VACÍA en el .env, la puerta
      queda abierta a todo el mundo (modo taller: así el público puede
      probar el bot escaneando el QR).
    - Si tiene uno o más IDs separados por comas, solo esas personas
      pueden usarlo (modo negocio real: pon ahí tu propio ID).
    """
    lista = os.getenv("TELEGRAM_USUARIOS_AUTORIZADOS", "").strip()
    if not lista:
        return True  # lista vacía = bot abierto (modo taller)
    autorizados = [parte.strip() for parte in lista.split(",")]
    return str(id_usuario) in autorizados


# ============================================================
# 3. EL "GENIE": de pregunta en español a consulta SQL
# ============================================================
# Esta es la parte con IA. El flujo completo es:
#
#   pregunta → generar_sql() → validar_sql() → ejecutar_sql_seguro()
#            → redactar_respuesta() → respuesta amigable
#
# Punto clave de PRIVACIDAD: a la IA solo le enviamos el ESQUEMA
# (los nombres de las columnas), NUNCA los datos de tu negocio.
# ============================================================

def obtener_esquema(db=None):
    """Devuelve, como texto, la estructura de las tablas de la base de datos.

    Es decir: qué tablas existen y qué columnas tiene cada una.
    Esto es lo ÚNICO que le mostramos a la IA (no los datos).
    """
    db = Path(db) if db else RUTA_DB
    conexion = sqlite3.connect(db)
    lineas = []
    try:
        tablas = conexion.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        for (tabla,) in tablas:
            lineas.append(f"Tabla: {tabla}")
            for col in conexion.execute(f"PRAGMA table_info({tabla})").fetchall():
                # col = (posición, nombre, tipo, ...)
                lineas.append(f"  - {col[1]} ({col[2]})")
            lineas.append("")
    finally:
        conexion.close()
    return "\n".join(lineas).strip()


def consultar_llm(prompt):
    """Envía un texto (prompt) a la IA y devuelve su respuesta.

    Esta es la ÚNICA función que habla con Gemini. Si mañana quieres
    cambiar de proveedor de IA (OpenAI, Claude, un modelo local...),
    solo tienes que modificar ESTA función y todo lo demás sigue igual.

    Es también la función más "defensiva" del proyecto, porque de ella
    depende la demo en vivo: recuerda el modelo que ya funcionó,
    reintenta los errores pasajeros (la capa gratuita tiene límites por
    minuto) y, si todo falla, le pregunta a Google qué modelos existen.
    """
    import time
    # Importamos aquí adentro para que el resto del módulo funcione
    # aunque la librería de IA no esté instalada o configurada.
    import google.generativeai as genai

    global _modelo_que_funciona

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Falta la API key de Gemini. Copia .env.example como .env y "
            "pega tu clave en GEMINI_API_KEY (ver README.md)."
        )
    genai.configure(api_key=api_key)

    # Probamos primero el modelo que ya sabemos que funciona (si hay uno)
    candidatos = [_modelo_que_funciona] if _modelo_que_funciona else []
    candidatos += [m for m in MODELOS_GEMINI if m not in candidatos]

    errores = []
    for nombre in candidatos:
        for intento in (1, 2):
            try:
                respuesta = genai.GenerativeModel(nombre).generate_content(prompt)
                _modelo_que_funciona = nombre  # ¡lo recordamos para la próxima!
                return respuesta.text
            except Exception as error:
                mensaje = str(error)
                errores.append(f"- {nombre}: {mensaje[:200]}")
                # Errores PASAJEROS (mucha demanda o límite por minuto de la
                # capa gratuita): esperamos unos segundos y reintentamos.
                es_pasajero = any(s in mensaje for s in ("429", "503", "500", "quota", "overloaded"))
                if es_pasajero and intento == 1:
                    time.sleep(4)
                else:
                    break  # 404 u otro error: este modelo no va, al siguiente

    # Último recurso: le preguntamos a la API qué modelos tiene esta
    # cuenta y probamos los "flash" más nuevos que aparezcan.
    try:
        disponibles = [
            m.name.split("/")[-1] for m in genai.list_models()
            if "generateContent" in m.supported_generation_methods
        ]
        otros_flash = sorted(
            [m for m in disponibles
             if "flash" in m and not any(x in m for x in ("preview", "image", "tts", "live"))
             and m not in candidatos],
            reverse=True,  # los nombres más nuevos quedan primero
        )
        for nombre in otros_flash[:3]:
            try:
                respuesta = genai.GenerativeModel(nombre).generate_content(prompt)
                _modelo_que_funciona = nombre
                return respuesta.text
            except Exception as error:
                errores.append(f"- {nombre}: {str(error)[:200]}")
    except Exception as error:
        errores.append(f"- (listando modelos): {str(error)[:200]}")

    raise RuntimeError(
        "No se pudo consultar a Gemini. Qué dijo cada modelo:\n" + "\n".join(errores)
    )


def _limpiar_sql(texto):
    """Quita los adornos que a veces agrega la IA (```sql ... ```) y deja solo el SQL."""
    texto = texto.strip()
    texto = re.sub(r"^```[a-zA-Z]*\s*", "", texto)   # quita ```sql del inicio
    texto = re.sub(r"\s*```$", "", texto)             # quita ``` del final
    return texto.strip()


def generar_sql(pregunta, esquema):
    """Le pide a la IA que traduzca una pregunta en español a una consulta SQL.

    SQL es el idioma de las bases de datos. La gracia es que TÚ no
    necesitas saber SQL: la IA hace de traductor.

    Detalle importante: las fechas de "esta semana", "este mes", etc.
    las calculamos NOSOTROS en Python y se las damos ya listas a la IA.
    Si dejáramos que la IA hiciera la aritmética de fechas, podría
    interpretar "esta semana" distinto en cada pregunta (7 u 8 días) y
    los números no calzarían entre una respuesta y otra.
    """
    hoy = datetime.now()

    def hace(dias):
        return (hoy - timedelta(days=dias)).strftime("%Y-%m-%d")

    fecha_hoy = hoy.strftime("%Y-%m-%d")
    prompt = f"""Eres un experto en SQL para SQLite. Tu única tarea es traducir
la pregunta de un comerciante a UNA consulta SQL de SOLO LECTURA (SELECT).

Esquema de la base de datos (tablas y columnas disponibles):
{esquema}

Reglas importantes:
- Responde SOLO con la consulta SQL, sin explicaciones ni comillas.
- Solo se permite SELECT (nunca modificar datos). Escribe UNA sola
  consulta SELECT; no uses WITH (CTE) ni varias consultas con ;.
- La fecha de hoy es {fecha_hoy}. La columna fecha tiene formato 'YYYY-MM-DD'.
- Para los períodos usa EXACTAMENTE estos rangos, copiados tal cual
  (no calcules fechas por tu cuenta):
    * "hoy"             → fecha = '{fecha_hoy}'
    * "esta semana"     → fecha BETWEEN '{hace(6)}' AND '{fecha_hoy}'
    * "la semana pasada"→ fecha BETWEEN '{hace(13)}' AND '{hace(7)}'
    * "este mes"        → fecha BETWEEN '{hace(29)}' AND '{fecha_hoy}'
    * "el mes pasado"   → fecha BETWEEN '{hace(59)}' AND '{hace(30)}'
- La tabla ventas cubre solo desde el '{hace(89)}' hasta hoy (90 días).
  Si preguntan por algo más antiguo, calcula lo que sí está en ese rango.
- Para buscar productos por nombre usa LIKE con comodines, por ejemplo:
  WHERE producto LIKE '%polera%' (los nombres están en español).
- Si la pregunta COMPARA períodos (ej: "¿vendí más que la semana pasada?",
  "¿este mes fue mejor que el anterior?"), calcula TODOS los períodos en
  la MISMA consulta, con una columna por período usando SUM(CASE WHEN
  fecha BETWEEN ... THEN total ELSE 0 END), para que la respuesta tenga
  ambos números.
- Limita los resultados a máximo 20 filas con LIMIT.

Pregunta del comerciante: {pregunta}
"""
    return _limpiar_sql(consultar_llm(prompt))


# Palabras que JAMÁS deben aparecer en una consulta: son las que
# modifican o destruyen datos. Solo aceptamos consultas que LEEN.
PALABRAS_PROHIBIDAS = [
    "drop", "delete", "update", "insert", "alter", "create",
    "replace", "attach", "detach", "pragma", "vacuum", "grant", "truncate",
]


def validar_sql(sql):
    """Revisa que la consulta sea segura ANTES de ejecutarla.

    Devuelve True solo si:
    - Empieza con SELECT (es decir, solo LEE datos).
    - Es UNA sola consulta (no varias encadenadas con ;).
    - No contiene ninguna palabra peligrosa (DROP, DELETE, UPDATE...).

    Regla de oro del taller: NUNCA ejecutes a ciegas lo que devuelve
    una IA. Siempre valida primero.
    """
    if not isinstance(sql, str):
        return False
    sql_limpio = sql.strip().rstrip(";").lower()
    if not sql_limpio.startswith("select"):
        return False
    if ";" in sql_limpio:  # más de una consulta encadenada: sospechoso
        return False
    for palabra in PALABRAS_PROHIBIDAS:
        # \b = "palabra completa" (así 'created_at' no gatilla 'create')
        if re.search(rf"\b{palabra}\b", sql_limpio):
            return False
    return True


def ejecutar_sql_seguro(sql, db=None):
    """Valida la consulta y, solo si es segura, la ejecuta. Devuelve una tabla.

    Doble protección:
    1. validar_sql() rechaza cualquier cosa que no sea un SELECT limpio.
    2. Abrimos la base de datos en modo SOLO LECTURA ('mode=ro'):
       aunque algo se nos escapara, físicamente no se puede escribir.
    """
    if not validar_sql(sql):
        raise ValueError(
            "Consulta rechazada por seguridad: solo se permiten consultas "
            "SELECT de lectura, sin palabras peligrosas."
        )
    db = Path(db) if db else RUTA_DB
    conexion = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(sql, conexion)
    finally:
        conexion.close()


def redactar_respuesta(pregunta, resultado):
    """Le pide a la IA que convierta una tabla de resultados en una respuesta amigable.

    `resultado` es el DataFrame que devolvió la consulta SQL.
    """
    if isinstance(resultado, pd.DataFrame):
        if resultado.empty:
            tabla_texto = "(la consulta no devolvió resultados)"
        else:
            tabla_texto = resultado.to_string(index=False)
    else:
        tabla_texto = str(resultado)

    prompt = f"""Eres el asistente amable de "Tienda Aurora", una tienda de ropa chilena.
El dueño preguntó: "{pregunta}"

El sistema consultó la base de datos y obtuvo este resultado:
{tabla_texto}

Redacta una respuesta breve y clara en español chileno cercano (máximo 4 líneas):
- Es una conversación de chat que ya está en curso: NO saludes (nada de
  "hola", "qué gusto") ni te despidas. Parte directo con la respuesta.
- Tutea siempre (trata de "tú", nunca de "usted").
- Responde directamente la pregunta con los números del resultado.
- Si el resultado contiene los números necesarios, responde con seguridad
  (sin frases como "no puedo asegurarlo"): los datos son la fuente oficial
  de la tienda y cubren los últimos 90 días.
- Los montos son pesos chilenos: formatéalos como $12.990.
- Si el resultado está vacío o de verdad no alcanza para responder, dilo
  con amabilidad y sugiere reformular la pregunta.
- No menciones SQL, tablas ni tecnicismos.
- Texto plano: sin asteriscos, negritas ni formato Markdown (el mensaje
  se envía tal cual a Telegram).
"""
    return consultar_llm(prompt).strip()


# ============================================================
# 4. GENERADOR DE PUBLICACIONES PARA REDES SOCIALES
# ============================================================

def generar_publicaciones(producto, plataforma, tono, precio=None, caracteristicas=None):
    """Crea 3 variantes de publicación para redes sociales usando IA.

    - producto: nombre del producto (ej: "Vestido de Verano").
    - plataforma: "Instagram", "Facebook Marketplace" o "Mercado Libre".
    - tono: "cercano", "profesional", "divertido" o "urgencia de oferta".
    - precio (opcional): precio en CLP para mencionarlo.
    - caracteristicas (opcional): detalles extra (tallas, colores...).

    Devuelve una lista con 3 textos listos para copiar y pegar.
    """
    detalles = []
    if precio:
        detalles.append(f"Precio: {formatear_clp(precio)}")
    if caracteristicas:
        detalles.append(f"Características: {caracteristicas}")
    detalles_texto = "\n".join(detalles) if detalles else "(sin detalles adicionales)"

    estilos = {
        "Instagram": "texto breve y visual, con emojis y 5-8 hashtags al final",
        "Facebook Marketplace": "texto descriptivo y confiable, con detalles prácticos (estado, retiro, envío), sin hashtags",
        "Mercado Libre": "título vendedor + descripción ordenada con viñetas, sin emojis excesivos ni hashtags",
    }
    estilo = estilos.get(plataforma, "texto claro y vendedor")

    prompt = f"""Eres community manager de "Tienda Aurora", una tienda chilena de ropa y accesorios.
Escribe exactamente 3 variantes DISTINTAS de una publicación para vender este producto:

Producto: {producto}
{detalles_texto}

Plataforma: {plataforma} → estilo: {estilo}.
Tono: {tono}.

Reglas:
- En español de Chile, natural y vendedor (sin sonar a robot).
- Cada variante debe poder copiarse y publicarse tal cual.
- Separa las 3 variantes EXACTAMENTE con una línea que contenga solo: ===
- No numeres las variantes ni agregues títulos como "Variante 1".
"""
    respuesta = consultar_llm(prompt)

    # Separamos las 3 variantes (la IA las divide con una línea "===")
    variantes = [v.strip() for v in re.split(r"\n\s*=+\s*\n", respuesta) if v.strip()]
    if not variantes:
        variantes = [respuesta.strip()]
    return variantes[:3]
