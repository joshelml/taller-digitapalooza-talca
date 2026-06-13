# ============================================================
# GENERAR_WEB.PY — La vitrina online de Tienda Aurora 🛍️
# ============================================================
#
# Este script crea una PÁGINA WEB completa (un catálogo) a partir
# de la planilla de inventario. No necesitas saber HTML para usarlo:
# lo corres y aparece la carpeta "sitio/" lista para abrir o publicar.
#
# LA IDEA MÁS IMPORTANTE (el cierre del taller):
# La web se REGENERA desde el Excel. Si cambias un precio en
# datos/inventario.xlsx, vuelves a correr este script, refrescas el
# navegador... y la página ya está actualizada. Una sola fuente de
# datos (tu planilla) y muchas interfaces: dashboard, bot, redes
# sociales y ahora una página web. Nunca más copiar precios a mano.
# ============================================================

import shutil
import sys
from datetime import datetime
from pathlib import Path

# En Windows la consola a veces no entiende los emojis.
# Con estas líneas le pedimos que use UTF-8 y evitamos errores al imprimir.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")

# Este archivo vive en una subcarpeta, así que le indicamos a Python
# que también busque archivos en la carpeta principal del proyecto.
# Así podemos importar funciones_negocio.py, el "cerebro" compartido.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import funciones_negocio as fn

# Jinja2 es la librería de PLANTILLAS: un molde HTML con "huecos"
# que Python rellena con los datos reales del negocio.
from jinja2 import Environment, FileSystemLoader

# ------------------------------------------------------------
# RUTAS: dónde están las plantillas y dónde dejaremos el sitio
# ------------------------------------------------------------
CARPETA_ACTUAL = Path(__file__).resolve().parent
CARPETA_PLANTILLAS = CARPETA_ACTUAL / "plantillas"
CARPETA_SITIO = CARPETA_ACTUAL / "sitio"
CARPETA_IMAGENES_ORIGEN = CARPETA_ACTUAL.parent / "datos" / "imagenes"

# Nombres de los meses para mostrar la fecha en español
MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

# ------------------------------------------------------------
# DATOS DE CONTACTO de la tienda → aparecen en el pie de página
# y en el botón de WhatsApp. ⚠ Son de EJEMPLO: cámbialos por los
# de tu negocio real y vuelve a correr el script. Así de simple.
# ------------------------------------------------------------
CONTACTO = {
    "direccion": "1 Oriente 1234, Talca, Región del Maule",
    "horario": "Lunes a sábado · 10:00 a 19:00 hrs",
    "instagram": "@tienda.aurora",
    "instagram_url": "https://instagram.com/tienda.aurora",
    "whatsapp": "+56 9 1234 5678",
    "whatsapp_url": "https://wa.me/56912345678",
    "correo": "hola@tiendaaurora.cl",
}


def generar_sitio():
    """Lee el inventario, rellena la plantilla y arma la carpeta sitio/."""

    # ------------------------------------------------------------
    # 1. CARGAR LOS DATOS desde el Excel (con las funciones del taller)
    # ------------------------------------------------------------
    inventario = fn.cargar_inventario()

    # Productos con stock bajo el mínimo: usamos LA MISMA regla que el
    # dashboard y el bot (la función vive en funciones_negocio.py).
    # Nos quedamos solo con los ids, para marcar esas tarjetas con un badge.
    ids_stock_bajo = set(fn.productos_stock_bajo(inventario)["id"])

    # ------------------------------------------------------------
    # 2. PREPARAR LOS PRODUCTOS para la plantilla
    # ------------------------------------------------------------
    # Convertimos cada fila del Excel en un "diccionario" simple
    # con justo lo que la página necesita mostrar.
    productos = []
    for _, fila in inventario.iterrows():
        productos.append({
            "nombre": fila["producto"],
            "categoria": fila["categoria"],
            # El precio formateado como pesos chilenos: $24.990
            "precio": fn.formatear_clp(fila["precio_venta"]),
            # La ruta de la foto ya viene relativa: "imagenes/01_....jpg"
            "imagen": fila["imagen"],
            # True si este producto está en la lista de stock bajo
            "stock_bajo": fila["id"] in ids_stock_bajo,
        })

    # Lista de categorías sin repetir (en el orden en que aparecen),
    # para armar los botones del filtro.
    categorias = list(dict.fromkeys(p["categoria"] for p in productos))

    # Fecha de hoy en bonito, para mostrar cuándo se actualizó el catálogo
    hoy = datetime.now()
    fecha_actualizacion = f"{hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}"

    # ------------------------------------------------------------
    # 3. RELLENAR LA PLANTILLA (aquí ocurre la magia de Jinja2)
    # ------------------------------------------------------------
    # Una plantilla es un molde HTML con huecos como {{ p.nombre }}.
    # Python recorre los productos y rellena cada hueco con el dato real.
    # trim_blocks y lstrip_blocks: limpian las líneas en blanco
    # que dejan las instrucciones {% for %} y {% if %} al rellenarse.
    entorno = Environment(
        loader=FileSystemLoader(CARPETA_PLANTILLAS),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    plantilla = entorno.get_template("index.html.j2")
    html = plantilla.render(
        productos=productos,
        categorias=categorias,
        fecha_actualizacion=fecha_actualizacion,
        contacto=CONTACTO,
    )

    # ------------------------------------------------------------
    # 4. ARMAR LA CARPETA sitio/ (autocontenida y lista para publicar)
    # ------------------------------------------------------------
    CARPETA_SITIO.mkdir(exist_ok=True)

    # El HTML ya relleno se guarda como index.html
    (CARPETA_SITIO / "index.html").write_text(html, encoding="utf-8")

    # El CSS no tiene huecos que rellenar, así que se copia tal cual
    shutil.copy(CARPETA_PLANTILLAS / "estilos.css", CARPETA_SITIO / "estilos.css")

    # Copiamos TODAS las fotos de los productos dentro del sitio,
    # para que la carpeta funcione sola (sin depender de datos/).
    shutil.copytree(CARPETA_IMAGENES_ORIGEN, CARPETA_SITIO / "imagenes", dirs_exist_ok=True)

    # ------------------------------------------------------------
    # 5. CONTAR LO QUE HICIMOS y avisar al usuario
    # ------------------------------------------------------------
    total_fotos = len(list((CARPETA_SITIO / "imagenes").glob("*.jpg")))
    en_alerta = sum(1 for p in productos if p["stock_bajo"])

    print("✨ ¡Sitio generado con éxito!")
    print(f"   📦 {len(productos)} productos en el catálogo")
    print(f"   🏷️ {len(categorias)} categorías con filtro")
    print(f"   ⚠️ {en_alerta} productos con '¡Últimas unidades!'")
    print(f"   🖼️ {total_fotos} fotos copiadas")
    print()
    print(f"👉 Abre con doble clic: {CARPETA_SITIO / 'index.html'}")
    print()
    print("💡 ¿Cambiaste un precio en datos/inventario.xlsx?")
    print("   Vuelve a correr este script y refresca el navegador. Eso es todo.")


# Esta línea significa: "si ejecutan ESTE archivo directamente, genera el sitio"
if __name__ == "__main__":
    generar_sitio()
