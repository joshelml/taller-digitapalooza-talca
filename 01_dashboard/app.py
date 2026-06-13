# ============================================================
# APP.PY — Dashboard de Tienda Aurora 📊
# ============================================================
#
# Este archivo crea una página web interactiva (un "dashboard")
# para mirar el negocio de un vistazo: ventas, inventario,
# simulaciones de precios y un botón para exportar a Excel.
#
# Lo más importante: aquí NO calculamos nada del negocio.
# Todos los cálculos viven en funciones_negocio.py y este
# archivo solo los "llama". Así, si mañana cambia una fórmula,
# se cambia en UN solo lugar.
# ============================================================

import io
import os
import sys
from datetime import timedelta
from pathlib import Path

# --- Arreglo para los emojis en Windows ---
# La consola de Windows a veces usa una codificación antigua que
# no entiende emojis. Con esto le pedimos que use UTF-8 y evitamos
# que el programa se caiga al imprimir un 📊.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd
import plotly.express as px
import dash_bootstrap_components as dbc
from dash import Dash, dcc, html, dash_table, Input, Output, State
from dash.dash_table.Format import Format, Group, Scheme, Symbol
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

# --- Importar el "cerebro" del negocio ---
# app.py vive en una subcarpeta, así que le decimos a Python:
# "busca funciones_negocio.py también en la carpeta de arriba".
# Agregamos AMBAS carpetas a la lista de búsqueda:
#   1) la carpeta padre  → así funciona en la estructura del taller
#   2) esta misma carpeta → así funciona al desplegar en Dash
#      Enterprise, donde subes funciones_negocio.py junto a app.py
CARPETA_APP = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA_APP.parent))
sys.path.insert(0, str(CARPETA_APP))
import funciones_negocio as fn

# --- ¿Dónde están los datos? (doble intento) ---
# En el taller, la carpeta "datos" está un nivel más arriba (../datos).
# En Dash Enterprise, la subes junto a app.py (./datos).
# Probamos primero arriba y, si no existe, usamos la de al lado.
RUTA_DATOS = CARPETA_APP.parent / "datos"
if not RUTA_DATOS.exists():
    RUTA_DATOS = CARPETA_APP / "datos"

# ============================================================
# CARGA DE DATOS (una sola vez, al arrancar la app)
# ============================================================

# Inventario con las columnas de margen ya calculadas
inventario = fn.calcular_utilidad(fn.cargar_inventario(RUTA_DATOS / "inventario.xlsx"))
ventas = fn.cargar_ventas(RUTA_DATOS / "ventas.xlsx")

# Resumen del mes (últimos 30 días): total vendido, unidades, boletas
resumen_mes = fn.ventas_periodo(ventas, "mes")

# Ventas de los últimos 30 días (las usamos en varios lugares)
desde_30_dias = pd.Timestamp.now().normalize() - timedelta(days=29)
ventas_mes = ventas[ventas["fecha"] >= desde_30_dias]

# Utilidad del mes: cruzamos las ventas del mes con los costos
utilidad_mes = fn.utilidad_por_producto(ventas_mes, inventario)["utilidad"].sum()

# Margen promedio del inventario (% de ganancia sobre el precio)
margen_promedio = inventario["margen_pct"].mean()

# ¿Cuántos productos necesitan reposición urgente?
cantidad_stock_bajo = len(fn.productos_stock_bajo(inventario))

# ============================================================
# CREAR LA APLICACIÓN
# ============================================================

# FLATLY es un "tema" de Bootstrap: colores y tipografías sobrias
# ya listas, para que la página se vea profesional sin diseñar nada.
app = Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])
app.title = "Tienda Aurora — Dashboard"

# ⚠️ Línea OBLIGATORIA para Dash Enterprise:
# al desplegar, el servidor gunicorn no ejecuta "python app.py",
# sino que busca esta variable "server" para levantar la app.
server = app.server

# --- Colores del tema FLATLY que reutilizamos en gráficos y Excel ---
AZUL_OSCURO = "#2C3E50"
VERDE_AGUA = "#18BC9C"
GRIS = "#95A5A6"
ROJO_CLARO = "#FADBD8"  # para marcar el stock bajo

# --- Formato de pesos chilenos para la tabla: $12.990 ---
FORMATO_PESOS = Format(
    symbol=Symbol.yes, symbol_prefix="$",
    group=Group.yes, groups=3, group_delimiter=".",
    precision=0, scheme=Scheme.fixed,
)

# ============================================================
# GRÁFICOS DE LA PESTAÑA RESUMEN (se calculan al arrancar)
# ============================================================

# Ventas por día: sumamos el total de cada día del último mes
ventas_por_dia = ventas_mes.groupby("fecha", as_index=False)["total"].sum()
grafico_lineas = px.line(
    ventas_por_dia, x="fecha", y="total", markers=True,
    labels={"fecha": "Día", "total": "Ventas ($)"},
    title="Ventas por día (últimos 30 días)",
    color_discrete_sequence=[VERDE_AGUA],
)
grafico_lineas.update_layout(margin=dict(t=50, b=20))

# Top 10 productos más vendidos del último mes
top_10 = fn.top_productos(ventas, n=10, dias=30)
grafico_top = px.bar(
    top_10, x="unidades", y="producto", orientation="h", text="unidades",
    labels={"unidades": "Unidades vendidas", "producto": ""},
    title="Top 10 productos más vendidos (últimos 30 días)",
    color_discrete_sequence=[AZUL_OSCURO],
)
# Invertimos el eje para que el más vendido quede arriba
grafico_top.update_layout(yaxis=dict(autorange="reversed"), margin=dict(t=50, b=20))


def tarjeta_resumen(titulo, valor, color):
    """Crea una tarjetita con un número grande (como un indicador de Excel)."""
    return dbc.Card(
        dbc.CardBody([
            html.Div(titulo, className="text-muted small"),
            html.H4(valor, className=f"text-{color} fw-bold mb-0"),
        ]),
        className="shadow-sm h-100",
    )


# ============================================================
# DATOS INICIALES DE LA TABLA DE INVENTARIO
# ============================================================

# La tabla muestra estas columnas (las demás viajan "escondidas"
# en los datos, como el id, que necesitamos para el Excel).
columnas_tabla = [
    {"name": "Producto", "id": "producto", "editable": False},
    {"name": "Categoría", "id": "categoria", "editable": False},
    {"name": "Costo unitario", "id": "costo_unitario", "type": "numeric",
     "editable": True, "format": FORMATO_PESOS},
    {"name": "Precio venta", "id": "precio_venta", "type": "numeric",
     "editable": True, "format": FORMATO_PESOS},
    {"name": "Stock actual", "id": "stock_actual", "type": "numeric", "editable": True},
    {"name": "Stock mínimo", "id": "stock_minimo", "type": "numeric", "editable": False},
    {"name": "Margen unitario", "id": "margen_unitario", "type": "numeric",
     "editable": False, "format": FORMATO_PESOS},
    {"name": "Margen %", "id": "margen_pct", "type": "numeric",
     "editable": False, "format": Format(precision=1, scheme=Scheme.fixed)},
]

# Quitamos la columna "imagen" (acá no la usamos) y convertimos la
# tabla a una lista de diccionarios, que es el formato que entiende Dash.
datos_iniciales = inventario.drop(columns=["imagen"]).to_dict("records")

# ============================================================
# LAYOUT: cómo se ve la página (primero el diseño, luego la lógica)
# ============================================================

app.layout = dbc.Container([

    # dcc.Store es una "cajita de memoria" en el navegador.
    # Guardamos ahí el inventario con tus ediciones, para que no se
    # pierdan al cambiar de pestaña y para usarlas al exportar.
    # storage_type="session" = dura mientras la pestaña esté abierta.
    dcc.Store(id="memoria-inventario", storage_type="session"),

    html.H2("✨ Tienda Aurora — Panel de control", className="mt-3"),
    html.P("Tu negocio de un vistazo: ventas, inventario y simulaciones.",
           className="text-muted"),

    dcc.Tabs([

        # ----------------------------------------------------
        # PESTAÑA 1: RESUMEN
        # ----------------------------------------------------
        dcc.Tab(label="📊 Resumen", children=html.Div([
            dbc.Row([
                dbc.Col(tarjeta_resumen(
                    "Ventas del mes",
                    fn.formatear_clp(resumen_mes["total"]), "primary"), md=3),
                dbc.Col(tarjeta_resumen(
                    "Utilidad del mes",
                    fn.formatear_clp(utilidad_mes), "success"), md=3),
                dbc.Col(tarjeta_resumen(
                    "Margen promedio",
                    f"{margen_promedio:.1f}%", "info"), md=3),
                dbc.Col(tarjeta_resumen(
                    "Productos con stock bajo",
                    str(cantidad_stock_bajo), "danger"), md=3),
            ], className="g-3 mb-3"),
            dbc.Row([
                dbc.Col(dcc.Graph(figure=grafico_lineas), md=6),
                dbc.Col(dcc.Graph(figure=grafico_top), md=6),
            ], className="g-3"),
        ], className="pt-3")),

        # ----------------------------------------------------
        # PESTAÑA 2: INVENTARIO (tabla editable)
        # ----------------------------------------------------
        dcc.Tab(label="📦 Inventario", children=html.Div([
            dbc.Card(
                dbc.CardBody([
                    html.Div("Valor total del inventario (costo × stock)",
                             className="text-muted small"),
                    # Este número se recalcula solo cuando editas la tabla
                    html.H3(id="texto-valor-inventario", className="text-primary fw-bold mb-0"),
                ]),
                className="shadow-sm mb-3",
            ),
            html.P("💡 Puedes editar el costo, el precio y el stock haciendo doble clic "
                   "en la celda. Los márgenes se recalculan solos, como en Excel. "
                   "Las filas rojas tienen stock bajo el mínimo.",
                   className="text-muted"),
            dash_table.DataTable(
                id="tabla-inventario",
                columns=columnas_tabla,
                data=datos_iniciales,
                editable=True,  # permite editar (cada columna decide si se deja)
                page_size=15,
                style_cell={"fontFamily": "sans-serif", "padding": "6px",
                            "textAlign": "left"},
                style_header={"backgroundColor": AZUL_OSCURO, "color": "white",
                              "fontWeight": "bold"},
                # Si el stock actual está bajo el mínimo, la fila se pinta roja
                style_data_conditional=[{
                    "if": {"filter_query": "{stock_actual} < {stock_minimo}"},
                    "backgroundColor": ROJO_CLARO,
                    "color": "#922B21",
                }],
            ),
        ], className="pt-3")),

        # ----------------------------------------------------
        # PESTAÑA 3: SIMULADOR "¿QUÉ PASARÍA SI...?"
        # ----------------------------------------------------
        dcc.Tab(label="🔮 Simulador", children=html.Div([
            html.P("Mueve las barras y mira cómo cambiaría tu utilidad "
                   "(calculada sobre las ventas de los últimos 30 días).",
                   className="text-muted"),
            dbc.Row([
                dbc.Col([
                    html.Label("¿Qué pasa si subo los precios un X%?",
                               className="fw-bold"),
                    dcc.Slider(id="slider-precios", min=0, max=30, step=1, value=0,
                               marks={i: f"{i}%" for i in range(0, 31, 5)},
                               tooltip={"placement": "bottom", "always_visible": True}),
                ], md=6),
                dbc.Col([
                    html.Label("¿Y si mis costos suben un Y%?",
                               className="fw-bold"),
                    dcc.Slider(id="slider-costos", min=0, max=30, step=1, value=0,
                               marks={i: f"{i}%" for i in range(0, 31, 5)},
                               tooltip={"placement": "bottom", "always_visible": True}),
                ], md=6),
            ], className="g-4 mb-3"),
            # Texto grande con la diferencia en plata y en porcentaje
            html.H3(id="texto-simulador", className="text-center my-3"),
            dcc.Graph(id="grafico-simulador"),
        ], className="pt-3")),

        # ----------------------------------------------------
        # PESTAÑA 4: EXPORTAR A EXCEL
        # ----------------------------------------------------
        dcc.Tab(label="📥 Exportar", children=html.Div([
            html.P("Descarga un reporte en Excel con dos hojas: tu inventario "
                   "(incluyendo las ediciones que hiciste en la pestaña 📦) "
                   "y la utilidad por producto.", className="text-muted"),
            dbc.Button("📥 Descargar reporte Excel", id="boton-exportar",
                       color="primary", size="lg"),
            # dcc.Download es el componente que "empuja" el archivo al navegador
            dcc.Download(id="descarga-reporte"),
        ], className="pt-3")),

    ], className="mt-2"),

], fluid=True)

# ============================================================
# CALLBACKS: la lógica interactiva (después del layout)
# ============================================================
#
# ¿Qué es un "callback"? Es la idea más importante de Dash, y es
# igual que una FÓRMULA DE EXCEL: cuando cambia la celda de entrada,
# se recalcula sola la celda de salida. Aquí, en vez de celdas,
# las entradas son sliders, tablas o botones (Input) y las salidas
# son gráficos, textos o descargas (Output). Dash vigila los Input
# y, cuando cambian, ejecuta la función y actualiza los Output.
# ============================================================


# CALLBACK 1 — Cuando el usuario edita una celda de la tabla de
# inventario, se recalculan los márgenes, el valor total del
# inventario y se guarda todo en la memoria (dcc.Store).
@app.callback(
    Output("tabla-inventario", "data"),
    Output("memoria-inventario", "data"),
    Output("texto-valor-inventario", "children"),
    Input("tabla-inventario", "data_timestamp"),  # "alguien editó la tabla"
    State("tabla-inventario", "data"),            # el contenido actual de la tabla
)
def recalcular_inventario(_, filas):
    df = pd.DataFrame(filas)

    # Lo que se escribe en una celda puede llegar como texto o vacío:
    # lo convertimos a número y, si no se puede, lo dejamos en 0.
    for columna in ("costo_unitario", "precio_venta", "stock_actual"):
        df[columna] = pd.to_numeric(df[columna], errors="coerce").fillna(0)

    # Recalculamos margen_unitario, margen_pct y valor_stock
    # usando LA MISMA función del taller (nada de fórmulas repetidas).
    df = fn.calcular_utilidad(df)

    # Si alguien dejó un precio en 0, la división del margen % se
    # dispara al infinito: lo dejamos en 0 para no romper la tabla.
    df["margen_pct"] = df["margen_pct"].replace([float("inf"), float("-inf")], 0).fillna(0)

    valor_total = fn.formatear_clp(df["valor_stock"].sum())
    filas_nuevas = df.to_dict("records")

    # Devolvemos: la tabla actualizada, la copia para la memoria
    # y el texto de la tarjeta con el valor total.
    return filas_nuevas, filas_nuevas, valor_total


# CALLBACK 2 — Cuando el usuario mueve cualquiera de los dos sliders,
# se recalcula la utilidad proyectada, el gráfico y el texto grande.
@app.callback(
    Output("grafico-simulador", "figure"),
    Output("texto-simulador", "children"),
    Output("texto-simulador", "className"),
    Input("slider-precios", "value"),
    Input("slider-costos", "value"),
)
def simular_escenario(alza_precios, alza_costos):
    # Escenario simulado: copiamos los datos y aplicamos las alzas.
    # (Copiamos para NO tocar los datos reales.)
    ventas_simuladas = ventas_mes.copy()
    ventas_simuladas["precio_unitario"] = (
        ventas_simuladas["precio_unitario"] * (1 + alza_precios / 100)
    )
    inventario_simulado = inventario.copy()
    inventario_simulado["costo_unitario"] = (
        inventario_simulado["costo_unitario"] * (1 + alza_costos / 100)
    )

    # La utilidad se calcula con la MISMA función de siempre,
    # solo que le pasamos los datos del escenario simulado.
    utilidad_actual = utilidad_mes
    utilidad_proyectada = fn.utilidad_por_producto(
        ventas_simuladas, inventario_simulado
    )["utilidad"].sum()

    diferencia = utilidad_proyectada - utilidad_actual
    if utilidad_actual != 0:
        diferencia_pct = diferencia / utilidad_actual * 100
    else:
        diferencia_pct = 0

    # Gráfico de barras: utilidad de hoy vs la del escenario simulado
    comparacion = pd.DataFrame({
        "escenario": ["Utilidad actual", "Utilidad proyectada"],
        "utilidad": [utilidad_actual, utilidad_proyectada],
    })
    figura = px.bar(
        comparacion, x="escenario", y="utilidad", color="escenario",
        text=[fn.formatear_clp(utilidad_actual), fn.formatear_clp(utilidad_proyectada)],
        labels={"escenario": "", "utilidad": "Utilidad ($)"},
        color_discrete_sequence=[GRIS, VERDE_AGUA],
    )
    figura.update_layout(showlegend=False, margin=dict(t=30, b=20))

    # Texto grande: la diferencia en plata y en porcentaje
    signo = "+" if diferencia >= 0 else "-"
    emoji = "📈" if diferencia >= 0 else "📉"
    texto = (f"{emoji} Diferencia: {signo}{fn.formatear_clp(abs(diferencia))} "
             f"({signo}{abs(diferencia_pct):.1f}%)")
    color_texto = ("text-success" if diferencia >= 0 else "text-danger")
    return figura, texto, f"text-center my-3 fw-bold {color_texto}"


def crear_excel_reporte(df_inventario):
    """Arma el archivo Excel del reporte con openpyxl y lo devuelve.

    Dos hojas: "Inventario" (con tus ediciones) y "Utilidad por producto".
    """
    # Estilos: encabezado azul con letra blanca, y rojo claro para stock bajo
    relleno_encabezado = PatternFill(start_color="2C3E50", end_color="2C3E50",
                                     fill_type="solid")
    letra_encabezado = Font(bold=True, color="FFFFFF")
    relleno_stock_bajo = PatternFill(start_color="FADBD8", end_color="FADBD8",
                                     fill_type="solid")
    formato_pesos_excel = '"$"#,##0'

    wb = Workbook()

    # ---------- HOJA 1: INVENTARIO ----------
    hoja = wb.active
    hoja.title = "Inventario"

    # Elegimos y ordenamos las columnas, con nombres bonitos
    columnas_inv = [
        ("id", "ID", 6),
        ("producto", "Producto", 34),
        ("categoria", "Categoría", 20),
        ("talla", "Talla", 8),
        ("color", "Color", 12),
        ("costo_unitario", "Costo unitario", 15),
        ("precio_venta", "Precio venta", 15),
        ("stock_actual", "Stock actual", 13),
        ("stock_minimo", "Stock mínimo", 13),
        ("margen_unitario", "Margen unitario", 16),
        ("margen_pct", "Margen %", 11),
        ("valor_stock", "Valor stock", 15),
    ]
    columnas_dinero_inv = {"costo_unitario", "precio_venta",
                           "margen_unitario", "valor_stock"}

    # Fila 1: encabezados con estilo
    for num_col, (_, titulo, ancho) in enumerate(columnas_inv, start=1):
        celda = hoja.cell(row=1, column=num_col, value=titulo)
        celda.fill = relleno_encabezado
        celda.font = letra_encabezado
        hoja.column_dimensions[celda.column_letter].width = ancho

    # Filas de datos
    for num_fila, fila in enumerate(df_inventario.to_dict("records"), start=2):
        stock_bajo = fila["stock_actual"] < fila["stock_minimo"]
        for num_col, (clave, _, _) in enumerate(columnas_inv, start=1):
            celda = hoja.cell(row=num_fila, column=num_col, value=fila.get(clave))
            if clave in columnas_dinero_inv:
                celda.number_format = formato_pesos_excel
            if stock_bajo:
                celda.fill = relleno_stock_bajo

    # ---------- HOJA 2: UTILIDAD POR PRODUCTO ----------
    hoja2 = wb.create_sheet("Utilidad por producto")

    # Calculamos la utilidad con los costos EDITADOS del inventario
    utilidades = fn.utilidad_por_producto(ventas, df_inventario)
    columnas_uti = [
        ("id_producto", "ID", 6),
        ("producto", "Producto", 34),
        ("unidades", "Unidades vendidas", 18),
        ("ingresos", "Ingresos", 15),
        ("utilidad", "Utilidad", 15),
    ]
    columnas_dinero_uti = {"ingresos", "utilidad"}

    for num_col, (_, titulo, ancho) in enumerate(columnas_uti, start=1):
        celda = hoja2.cell(row=1, column=num_col, value=titulo)
        celda.fill = relleno_encabezado
        celda.font = letra_encabezado
        hoja2.column_dimensions[celda.column_letter].width = ancho

    for num_fila, fila in enumerate(utilidades.to_dict("records"), start=2):
        for num_col, (clave, _, _) in enumerate(columnas_uti, start=1):
            celda = hoja2.cell(row=num_fila, column=num_col, value=fila.get(clave))
            if clave in columnas_dinero_uti:
                celda.number_format = formato_pesos_excel

    return wb


# CALLBACK 3 — Cuando el usuario hace clic en el botón de exportar,
# se genera el Excel (con las ediciones guardadas en la memoria)
# y se descarga en el navegador.
@app.callback(
    Output("descarga-reporte", "data"),
    Input("boton-exportar", "n_clicks"),
    State("memoria-inventario", "data"),  # el inventario con tus ediciones
    prevent_initial_call=True,  # no descargar nada al abrir la página
)
def exportar_reporte(n_clicks, filas_memoria):
    # Si por algún motivo la memoria está vacía, usamos el inventario original
    if filas_memoria:
        df = pd.DataFrame(filas_memoria)
    else:
        df = inventario.copy()

    libro = crear_excel_reporte(df)

    # Guardamos el Excel en la memoria RAM (sin crear archivos en el
    # disco del servidor) y se lo enviamos al navegador.
    buffer = io.BytesIO()
    libro.save(buffer)
    return dcc.send_bytes(buffer.getvalue(), "tienda_aurora_reporte.xlsx")


# ============================================================
# ARRANCAR LA APLICACIÓN (solo al ejecutar "python app.py")
# ============================================================
if __name__ == "__main__":
    # El puerto se puede cambiar con la variable de entorno PORT
    # (en Dash Enterprise la plataforma lo define automáticamente).
    port = int(os.getenv("PORT", "8050"))
    print(f"✨ Dashboard de Tienda Aurora corriendo en http://localhost:{port}")
    app.run(debug=False, port=port)
