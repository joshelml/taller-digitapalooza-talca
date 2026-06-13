# ============================================================
# GENERADOR.PY — Generador de publicaciones de Tienda Aurora ✨
# ============================================================
#
# Esta app crea, con ayuda de la IA, 3 versiones de una publicación
# para redes sociales a partir de un producto de tu tienda.
#
# Importante: aquí NO está la "receta" del prompt para la IA.
# La receta vive en funciones_negocio.py; esta app solo pone la vitrina.
#
# Para correrla:   python generador.py
# Y luego abrir:   http://localhost:8060
# ============================================================

import os
import sys
from pathlib import Path

# En Windows la consola a veces no entiende los emojis.
# Con esta línea le pedimos que use UTF-8 y evitamos errores al imprimir.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")

# Este truco le dice a Python: "busca también en la carpeta de arriba".
# Así podemos importar funciones_negocio.py, que vive en la raíz del taller.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import funciones_negocio as fn

# Dash es la librería con la que armamos páginas web usando solo Python
# (la misma que usamos en el dashboard).
from dash import Dash, html, dcc, Input, Output, State, no_update
import dash_bootstrap_components as dbc

# ------------------------------------------------------------
# CARGAMOS EL INVENTARIO (para llenar la lista de productos)
# ------------------------------------------------------------
# Lo leemos una sola vez al partir la app. Si la planilla no está,
# la app igual funciona: simplemente escribes el producto a mano.
try:
    inventario = fn.cargar_inventario()
except Exception:
    inventario = None

# Armamos las opciones del menú desplegable: "nombre — $precio".
opciones_productos = []
if inventario is not None:
    for _, fila in inventario.iterrows():
        opciones_productos.append(
            {
                "label": f"{fila['producto']} — {fn.formatear_clp(fila['precio_venta'])}",
                "value": int(fila["id"]),
            }
        )

# Las plataformas y tonos que puede elegir la persona.
PLATAFORMAS = ["Instagram", "Facebook Marketplace", "Mercado Libre"]
TONOS = ["cercano", "profesional", "divertido", "urgencia de oferta"]

# ------------------------------------------------------------
# CREAMOS LA APP
# ------------------------------------------------------------
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],  # un "tema" de estilos ya listo
    title="Generador de publicaciones — Tienda Aurora",
)

# Esta línea sirve para poder publicar la app en internet (igual que el
# dashboard): los servicios de hosting buscan esta variable "server".
server = app.server

# ------------------------------------------------------------
# LA PANTALLA (el "layout"): qué se ve y dónde
# ------------------------------------------------------------
app.layout = dbc.Container(
    [
        # --- Título de la página ---
        html.H2("✨ Generador de publicaciones — Tienda Aurora", className="mt-4"),
        html.P(
            "Elige un producto (o escríbelo a mano), elige plataforma y tono, "
            "y la IA te escribe 3 publicaciones listas para copiar y pegar.",
            className="text-muted",
        ),

        dbc.Row(
            [
                # --- Columna izquierda: el formulario ---
                dbc.Col(
                    dbc.Card(
                        dbc.CardBody(
                            [
                                html.H5("1️⃣ El producto"),
                                dbc.Label("Elige uno de tu inventario:"),
                                dcc.Dropdown(
                                    id="selector-producto",
                                    options=opciones_productos,
                                    placeholder="Busca un producto...",
                                ),
                                html.Div(
                                    "...o completa los datos a mano 👇",
                                    className="text-muted my-2 small",
                                ),
                                dbc.Label("Nombre del producto"),
                                dbc.Input(
                                    id="campo-nombre",
                                    placeholder="Ej: Vestido de verano floreado",
                                ),
                                dbc.Label("Precio (en pesos)", className="mt-2"),
                                dbc.Input(
                                    id="campo-precio",
                                    type="number",
                                    placeholder="Ej: 15990",
                                ),
                                dbc.Label("Características", className="mt-2"),
                                dbc.Textarea(
                                    id="campo-caracteristicas",
                                    placeholder="Ej: tallas S a XL, color azul, tela fresca",
                                    rows=3,
                                ),

                                html.Hr(),
                                html.H5("2️⃣ El estilo"),
                                dbc.Label("¿Dónde la vas a publicar?"),
                                dcc.RadioItems(
                                    id="selector-plataforma",
                                    options=PLATAFORMAS,
                                    value="Instagram",
                                    labelStyle={"display": "block"},
                                    inputStyle={"marginRight": "8px"},
                                ),
                                dbc.Label("¿Con qué tono?", className="mt-2"),
                                dcc.RadioItems(
                                    id="selector-tono",
                                    options=TONOS,
                                    value="cercano",
                                    labelStyle={"display": "block"},
                                    inputStyle={"marginRight": "8px"},
                                ),

                                # El botón que echa a andar la magia
                                dbc.Button(
                                    "✨ Generar publicaciones",
                                    id="boton-generar",
                                    color="primary",
                                    className="w-100 mt-3",
                                ),
                            ]
                        )
                    ),
                    md=4,
                    className="mb-4",
                ),

                # --- Columna derecha: los resultados ---
                # dcc.Loading muestra una ruedita girando mientras la IA trabaja.
                dbc.Col(
                    dcc.Loading(
                        html.Div(
                            id="zona-resultados",
                            children=dbc.Alert(
                                "Aquí van a aparecer tus 3 publicaciones 📝",
                                color="light",
                            ),
                        ),
                        type="circle",
                    ),
                    md=8,
                ),
            ]
        ),
    ],
    className="pb-5",
)


# ------------------------------------------------------------
# CALLBACK 1: autocompletar los campos al elegir un producto
# ------------------------------------------------------------
# Un "callback" es una regla del tipo: "cuando cambie ESTO, haz ESTO OTRO".
# Aquí: cuando eliges un producto del menú, llenamos los campos por ti.
@app.callback(
    Output("campo-nombre", "value"),
    Output("campo-precio", "value"),
    Output("campo-caracteristicas", "value"),
    Input("selector-producto", "value"),
    prevent_initial_call=True,  # no hacer nada al abrir la página
)
def autocompletar_campos(id_producto):
    # Si se borró la selección, dejamos los campos como están.
    if id_producto is None or inventario is None:
        return no_update, no_update, no_update

    # Buscamos la fila del producto elegido en la tabla del inventario.
    fila = inventario[inventario["id"] == id_producto].iloc[0]
    caracteristicas = (
        f"{fila['categoria']}, talla {fila['talla']}, color {fila['color']}"
    )
    return fila["producto"], int(fila["precio_venta"]), caracteristicas


# ------------------------------------------------------------
# CALLBACK 2: generar las publicaciones al apretar el botón
# ------------------------------------------------------------
@app.callback(
    Output("zona-resultados", "children"),
    Input("boton-generar", "n_clicks"),
    State("campo-nombre", "value"),
    State("campo-precio", "value"),
    State("campo-caracteristicas", "value"),
    State("selector-plataforma", "value"),
    State("selector-tono", "value"),
    prevent_initial_call=True,  # solo corre cuando aprietas el botón
)
def generar_publicaciones(n_clicks, nombre, precio, caracteristicas, plataforma, tono):
    # Sin nombre de producto no hay nada que publicar.
    if not nombre or not str(nombre).strip():
        return dbc.Alert(
            "Primero elige un producto de la lista o escribe su nombre 🙂",
            color="warning",
        )

    try:
        # Le pedimos las 3 variantes a la función del "cerebro" del negocio.
        # Recuerda: la receta vive en funciones_negocio.py,
        # esta app solo pone la vitrina.
        variantes = fn.generar_publicaciones(
            nombre, plataforma, tono, precio=precio, caracteristicas=caracteristicas
        )
    except Exception as error:
        # Si falta la API key, lo decimos con cariño en vez de rompernos.
        if "api key" in str(error).lower():
            return dbc.Alert(
                "🔑 Configura tu API key de Gemini (mira el README): "
                "copia .env.example como .env y pega ahí tu clave.",
                color="warning",
            )
        # Cualquier otro problema con la IA: mensaje amable y a intentar de nuevo.
        return dbc.Alert(
            f"😕 La IA no pudo generar las publicaciones. "
            f"Intenta de nuevo en un momento. (Detalle: {error})",
            color="danger",
        )

    # Armamos una tarjeta por cada variante, con su botón para copiar.
    tarjetas = []
    for numero, texto in enumerate(variantes, start=1):
        tarjetas.append(
            dbc.Card(
                [
                    dbc.CardHeader(
                        dbc.Row(
                            [
                                dbc.Col(html.Strong(f"Opción {numero}")),
                                # dcc.Clipboard copia el texto con un solo clic 📋
                                dbc.Col(
                                    dcc.Clipboard(
                                        content=texto,
                                        title="Copiar al portapapeles",
                                        style={"cursor": "pointer"},
                                    ),
                                    width="auto",
                                ),
                            ],
                            justify="between",
                            align="center",
                        )
                    ),
                    # whiteSpace pre-wrap = respetar los saltos de línea del texto
                    dbc.CardBody(html.Div(texto, style={"whiteSpace": "pre-wrap"})),
                ],
                className="mb-3",
            )
        )
    return tarjetas


# ------------------------------------------------------------
# ARRANCAR LA APP
# ------------------------------------------------------------
# Esto solo corre cuando ejecutas "python generador.py" directamente.
if __name__ == "__main__":
    # El puerto se puede cambiar con la variable PORT.
    # Por defecto usamos el 8060 para no chocar con el dashboard (8050).
    puerto = int(os.getenv("PORT", "8060"))
    print(f"✨ Generador de publicaciones corriendo en http://localhost:{puerto}")
    app.run(port=puerto, debug=False)
