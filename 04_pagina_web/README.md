# 🌅 Página web de Tienda Aurora

La lámina final del taller: un **catálogo online** generado por Python a partir
de tu planilla de inventario. Sin saber HTML, sin pagar diseñador, sin copiar
precios a mano.

## 💡 El punto clave (la idea de todo el taller)

**La web se regenera desde el Excel.** El flujo es:

1. Cambias un precio (o el stock, o agregas un producto) en `datos/inventario.xlsx`.
2. Vuelves a correr `generar_web.py`.
3. Refrescas el navegador… y la página ya está actualizada. ✨

Una sola fuente de datos (tu planilla) y muchas interfaces: el dashboard,
el bot de Telegram, las publicaciones para redes y ahora una página web.
Nunca más "se me olvidó actualizar el precio en la página".

## 🚀 Cómo generar el sitio

Desde esta carpeta (`04_pagina_web`), con el entorno del taller activado:

```
python generar_web.py
```

Si no activaste el entorno, también funciona así desde esta carpeta:

```
..\.venv\Scripts\python generar_web.py
```

El script:

1. Lee `datos/inventario.xlsx` con las funciones de `funciones_negocio.py`.
2. Rellena la plantilla `plantillas/index.html.j2` con Jinja2
   (una **plantilla** es un molde HTML con huecos que Python rellena).
3. Copia el CSS y las ~27 fotos de los productos.
4. Deja todo listo en la carpeta `sitio/`.

## 👀 Cómo abrir la página

Doble clic en `sitio/index.html` y se abre en tu navegador. Listo.
La carpeta `sitio/` es **autocontenida**: tiene el HTML, los estilos y todas
las fotos, con rutas relativas. Funciona sin internet (solo las tipografías
de Google Fonts necesitan conexión; sin ella se usa una letra parecida).

Qué vas a ver:

- Portada con el degradado de aurora y el eslogan de la tienda.
- Grilla de productos con foto, categoría y precio en pesos chilenos.
- Badge **"¡Últimas unidades!"** en los productos bajo stock mínimo
  (la misma regla que usa el dashboard: viene de `funciones_negocio.py`).
- Botones para filtrar por categoría.
- Botón flotante de WhatsApp y pie de página con la ubicación, el horario,
  el Instagram y el correo de la tienda. ⚠ Todos esos datos son de EJEMPLO:
  se cambian en el bloque `CONTACTO` al inicio de `generar_web.py`
  (edítalos, vuelve a correr el script y listo).

## 🌍 Cómo publicarla GRATIS en internet

### Opción 1: Netlify (la más fácil, 2 minutos)

1. Entra a <https://app.netlify.com/drop> (crea una cuenta gratis si no tienes).
2. **Arrastra la carpeta `sitio/` completa** a la página.
3. Netlify te da una dirección tipo `https://tienda-aurora.netlify.app`.
   Compártela por WhatsApp, ponla en tu Instagram… ¡ya tienes web!

¿Actualizaste el Excel? Corre el script de nuevo y vuelve a arrastrar la carpeta.

### Opción 2: GitHub Pages

1. Crea un repositorio en <https://github.com> (por ejemplo `tienda-aurora`).
2. Sube **el contenido** de la carpeta `sitio/` (el `index.html` debe quedar
   en la raíz del repositorio).
3. En el repositorio: **Settings → Pages → Branch: main → Save**.
4. En un par de minutos tu página queda en
   `https://tu-usuario.github.io/tienda-aurora/`.

## 📁 Archivos de esta carpeta

| Archivo | Qué es |
|---|---|
| `generar_web.py` | El script que genera todo |
| `plantillas/index.html.j2` | El molde HTML con huecos (plantilla Jinja2) |
| `plantillas/estilos.css` | Los colores y formas (se copia tal cual) |
| `sitio/` | El resultado: la página lista para abrir o publicar |

> 🗒️ La carpeta `sitio/` se puede borrar sin miedo: se vuelve a crear
> completa cada vez que corres el script.
