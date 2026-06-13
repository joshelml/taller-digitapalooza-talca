# 🏪 Tienda Aurora — Taller "Introducción a la programación para IA con Python"

Bienvenido y bienvenida. Este es **todo el material** de un taller de 3 horas pensado
para emprendedores y emprendedoras que **nunca han programado**. Aquí no necesitas
saber nada de computación: cada paso está explicado como si fuera la primera vez,
porque probablemente lo es. 💪

---

## 📑 Índice

1. [¿Qué es esto?](#-qué-es-esto)
2. [Mapa de carpetas](#-mapa-de-carpetas)
3. [Dos formas de seguir el taller](#-dos-formas-de-seguir-el-taller)
4. [Instalación local paso a paso](#-instalación-local-paso-a-paso)
5. [Generar los datos de la tienda](#-generar-los-datos-de-la-tienda)
6. [🤖 Crear tu bot de Telegram (token con @BotFather)](#-crear-tu-bot-de-telegram-token-con-botfather)
7. [🔑 Crear tu API key de Gemini](#-crear-tu-api-key-de-gemini)
8. [Configurar el archivo .env](#-configurar-el-archivo-env)
9. [Cómo ejecutar cada parte](#-cómo-ejecutar-cada-parte)
10. [Problemas frecuentes](#-problemas-frecuentes)

---

## 🎯 ¿Qué es esto?

Durante el taller trabajamos con **Tienda Aurora**, una tienda chilena (ficticia)
de ropa y accesorios: camisas, vestidos, zapatillas, carteras, relojes... igual
que muchos emprendimientos reales.

La idea central del taller cabe en una frase:

> **Una sola fuente de datos, muchas herramientas.**

Es decir: la tienda tiene **un solo** inventario y **un solo** registro de ventas
(planillas Excel y una pequeña base de datos), y a partir de esos mismos datos
construimos cosas muy distintas:

- 📊 Un **dashboard** (panel de control) que muestra cómo va el negocio.
- 🤖 Un **bot de Telegram** al que le preguntas en español "¿cuánto vendí esta semana?".
- ✍️ Un **generador de publicaciones** para redes sociales con inteligencia artificial.
- 🌐 Un **catálogo web** que se actualiza solo cuando cambias el Excel.

Si mañana cambias un precio en el Excel, **todo lo demás se actualiza**. Esa es la magia.

## 🗂️ Mapa de carpetas

| Carpeta / archivo | Qué contiene |
|---|---|
| `funciones_negocio.py` | El "cerebro": todos los cálculos del negocio en un solo archivo. Todo lo demás lo usa. |
| `datos/` | El inventario, las ventas, la base de datos y las fotos de los productos. |
| `00_generar_datos/` | El script que crea los datos de la tienda desde cero. |
| `01_dashboard/` | El panel de control del negocio (se ve en el navegador). |
| `02_bot_telegram/` | Los dos bots de Telegram: el básico y el "Genie" con IA. |
| `03_generador_publicaciones/` | La app que escribe publicaciones para Instagram, Facebook y Mercado Libre. |
| `04_pagina_web/` | El generador del catálogo web de la tienda. |
| `notebooks/` | Los cuadernos interactivos del taller (lo que tú vas a usar en clase). |
| `presentacion/` | La presentación PowerPoint del taller. |
| `guia_taller/` | El guion del taller y la guía de solución de problemas (para quien facilita). |
| `requirements.txt` | La lista de "piezas" de Python que el proyecto necesita. |
| `.env.example` | La plantilla donde van tus claves secretas (Telegram y Gemini). |

---

## 🛤️ Dos formas de seguir el taller

No todo el mundo quiere (ni necesita) instalar cosas en su computador.
Por eso hay dos caminos. **Durante el taller usamos el camino A**, que no
requiere instalar nada.

### ☁️ Camino A: SIN INSTALAR NADA (Google Colab)

Google Colab es una página de Google donde los cuadernos de Python funcionan
**en el navegador**, gratis, sin instalar nada. Solo necesitas una cuenta de Google.

Para abrir un notebook (cuaderno) del taller tienes dos opciones:

- **Opción 1 — Subir el archivo:** entra a <https://colab.research.google.com>,
  elige la pestaña **Subir** y arrastra el archivo `.ipynb` que está en la
  carpeta `notebooks/` de este proyecto.
- **Opción 2 — Abrirlo directo desde GitHub:** en Colab elige la pestaña
  **GitHub**, pega la dirección del repositorio
  (`https://github.com/TU_USUARIO/taller-python-ia` — cambia `TU_USUARIO`
  por el usuario real del repositorio) y elige el notebook que quieras.

> 🔑 **¿Y la clave de la IA en Colab?** No se pega en el código. Colab tiene un
> panel llamado **Secretos** (el icono de la llave 🗝️ en la barra izquierda):
> ahí creas un secreto llamado `GEMINI_API_KEY`, pegas tu clave y activas el
> interruptor "Acceso desde el notebook". Así tu clave queda guardada y oculta.

Los notebooks del taller, en orden:

1. `notebooks/00_bienvenida.ipynb` — tu primer contacto con Python.
2. `notebooks/01_conociendo_tus_datos.ipynb` — explora el inventario y las ventas.
3. `notebooks/02_genie_paso_a_paso.ipynb` — cómo la IA responde preguntas de tu negocio.
4. `notebooks/03_publicaciones_con_ia.ipynb` — la IA escribe tus publicaciones.

### 💻 Camino B: EN TU COMPUTADOR (el proyecto completo)

Para usar **todo** (el dashboard, los bots de Telegram, el generador de
publicaciones y la web del catálogo) necesitas instalar Python en tu computador.
Sigue la guía de la siguiente sección, paso a paso y con calma. ☕

---

## 🧰 Instalación local paso a paso

### Paso 1: Instalar Python

1. Entra a <https://www.python.org/downloads/> y descarga **Python 3.10 o más nuevo**.
2. Abre el instalador.

> ⚠️ **MUY IMPORTANTE (Windows):** en la PRIMERA pantalla del instalador,
> **marca la casilla "Add Python to PATH"** (abajo, antes de apretar Install).
> Si no la marcas, Windows no sabrá dónde quedó Python y nada funcionará.
> Es el error número 1 de todos los talleres. 😅

### Paso 2: Descargar el proyecto

- **Si sabes usar git:** `git clone https://github.com/TU_USUARIO/taller-python-ia.git`
- **Si no:** en la página de GitHub del proyecto aprieta el botón verde
  **Code → Download ZIP**, y descomprime el ZIP donde quieras
  (por ejemplo en Documentos).

### Paso 3: Abrir la terminal EN la carpeta del proyecto

La "terminal" es una ventana donde le escribes órdenes al computador. La gracia
es abrirla **ya ubicada** dentro de la carpeta del proyecto:

- **En Windows:** abre la carpeta `taller-python-ia` en el Explorador de archivos,
  haz clic en la **barra de dirección** (donde aparece la ruta, arriba), escribe
  `cmd` y aprieta Enter. Se abre una ventana negra ubicada en esa carpeta. ✅
- **En Mac:** clic derecho sobre la carpeta → "Nueva pestaña de Terminal en la carpeta"
  (o abre Terminal y escribe `cd ` y arrastra la carpeta a la ventana).

### Paso 4: Crear y activar el entorno virtual

Un **entorno virtual** es como **una caja de herramientas aparte, solo para este
proyecto**: todo lo que instales queda dentro de esa caja y no desordena el resto
de tu computador. Crearlo y "abrir la caja" son dos comandos:

```
python -m venv venv
```

Y para activarlo (o sea, empezar a usar esa caja):

- **Windows:**

  ```
  venv\Scripts\activate
  ```

- **Mac / Linux:**

  ```
  source venv/bin/activate
  ```

Sabrás que funcionó porque la línea de la terminal ahora empieza con `(venv)`.

> 💡 Cada vez que abras una terminal nueva tienes que volver a activarlo.
> Si algún comando dice "no se encontró el módulo tal", casi siempre es porque
> se te olvidó este paso.

### Paso 5: Instalar las piezas del proyecto

```
pip install -r requirements.txt
```

Esto descarga e instala todas las librerías que usa el taller.

> ⏳ **Paciencia:** demora **varios minutos** la primera vez (descarga bastante).
> Es normal que la pantalla se llene de texto. Cuando vuelva a aparecer el
> cursor, terminó.

---

## 📦 Generar los datos de la tienda

Con el entorno activado (paso 4), ejecuta:

```
python 00_generar_datos\generar_datos.py
```

Este script crea **todo lo que usa el taller**:

- `datos/inventario.xlsx` → los ~27 productos de la tienda, con precios en pesos chilenos.
- `datos/ventas.xlsx` → unas 300 ventas de los últimos 90 días.
- `datos/negocio.db` → los mismos datos en una base de datos (la usa el bot con IA).
- `datos/imagenes/` → una foto por producto.

> 🌐 **¿Sin internet?** No hay problema: el script lo detecta solo y funciona en
> **modo offline**, usando una lista de productos de respaldo y generando las
> imágenes él mismo. El taller nunca depende de la conexión.

---

## 🤖 Crear tu bot de Telegram (token con @BotFather)

Para que el bot funcione necesitas un "token": una clave que identifica a TU bot.
Se consigue **GRATIS** y demora 2 minutos:

1. Abre **Telegram** en tu celular o computador.
2. En el buscador escribe **@BotFather** y entra al que tiene el **check azul de
   verificado** (hay imitadores).
3. Escríbele el comando: `/newbot`
4. Te pedirá un **nombre** para tu bot (el que verá la gente), por ejemplo:
   `Tienda Aurora`.
5. Luego te pedirá un **nombre de usuario** que debe **terminar en "bot"**,
   por ejemplo: `tienda_aurora_maria_bot` (tiene que ser único, prueba variantes).
6. BotFather te responderá con el **token**, un texto con este formato:
   `123456789:ABCdefGhIJKlmNoPQRstuVWXyz-1234567890`
7. **Cópialo completo** (sin espacios antes ni después) y guárdalo: lo pegarás
   en el archivo `.env` (mira [Configurar el archivo .env](#-configurar-el-archivo-env)).

---

## 🔑 Crear tu API key de Gemini

Gemini es la inteligencia artificial de Google que usamos en el taller. Su clave
también es **GRATIS** (tiene una capa gratuita más que suficiente para el taller):

1. Entra a <https://aistudio.google.com/apikey>
2. Inicia sesión con tu **cuenta de Google** (la misma de Gmail).
3. Aprieta el botón **"Create API key"** (crear clave).
4. **Copia** la clave que aparece (un texto largo que parte con `AIza...`).
5. Pégala en el archivo `.env` (siguiente sección). Si sigues el taller en
   Colab, pégala en el panel **Secretos** de Colab con el nombre `GEMINI_API_KEY`.

> 🔒 Tu clave es **personal y secreta**: no la compartas ni la subas a internet.
> Por eso vive en el archivo `.env`, que nunca se sube al repositorio.

---

## 🗝️ Configurar el archivo .env

El proyecto trae una plantilla llamada `.env.example`. Hay que **copiarla** con
el nombre `.env` y pegar ahí tus dos claves:

1. En la terminal (dentro de la carpeta del proyecto):

   - **Windows:**

     ```
     copy .env.example .env
     ```

   - **Mac / Linux:**

     ```
     cp .env.example .env
     ```

2. Abre el archivo `.env` con el Bloc de notas (o cualquier editor) y deja
   tus claves después de cada signo `=`, **sin comillas y sin espacios**:

   ```
   TELEGRAM_BOT_TOKEN=123456789:ABCdefGhIJK...
   GEMINI_API_KEY=AIzaSy...
   ```

3. Guarda el archivo. ¡Listo! Los programas del taller lo leen automáticamente.

> 🔒 **¿Bot privado?** Por defecto, cualquier persona que encuentre tu bot en
> Telegram puede hacerle preguntas sobre tus datos. Para que responda **solo
> a ti**, escribe tu ID de Telegram en la tercera línea del `.env`:
> `TELEGRAM_USUARIOS_AUTORIZADOS=123456789`. Durante el taller conviene
> dejarla vacía (así el público prueba el bot con el QR). Los detalles están
> en el [README de los bots](02_bot_telegram/README.md).

---

## ▶️ Cómo ejecutar cada parte

Todos los comandos se escriben en la terminal, **dentro de la carpeta del
proyecto y con el entorno virtual activado** (deberías ver `(venv)` al inicio
de la línea).

| Componente | Comando | Dónde lo ves / qué pasa |
|---|---|---|
| 📦 Generar los datos | `python 00_generar_datos\generar_datos.py` | Crea/renueva todo lo de la carpeta `datos/` |
| 📊 Dashboard | `python 01_dashboard\app.py` | Abre <http://localhost:8050> en tu navegador |
| 🤖 Bot básico de Telegram | `python 02_bot_telegram\bot_basico.py` | El bot queda "escuchando": escríbele por Telegram |
| 🧞 Bot Genie (con IA) | `python 02_bot_telegram\bot_genie.py` | Igual, pero le puedes preguntar en español lo que sea de tu negocio |
| ✍️ Generador de publicaciones | `python 03_generador_publicaciones\generador.py` | Abre <http://localhost:8060> en tu navegador |
| 🌐 Catálogo web | `python 04_pagina_web\generar_web.py` | Genera la página; ábrela con doble clic en `04_pagina_web\sitio\index.html` |
| 📓 Notebooks (cuadernos) | `jupyter notebook` | Se abre Jupyter en el navegador; entra a la carpeta `notebooks/`. (O ábrelos en Google Colab, sin instalar nada) |
| 🖥️ Presentación | — | Ya está generada: abre `presentacion\taller_python_ia.pptx` |

> 💡 Para **detener** el dashboard, los bots o el generador, vuelve a la terminal
> donde corren y aprieta `Ctrl + C`.

---

## 🆘 Problemas frecuentes

Los cuatro clásicos (la guía completa, con 10 errores y sus soluciones, está en
[`guia_taller/troubleshooting.md`](guia_taller/troubleshooting.md)):

- **"python no se reconoce como un comando..."** → Python no quedó en el PATH.
  Reinstala Python y esta vez **marca la casilla "Add Python to PATH"**.
- **`ModuleNotFoundError: No module named 'pandas'` (o similar)** → se te olvidó
  activar el entorno virtual (`venv\Scripts\activate`) o instalar las piezas
  (`pip install -r requirements.txt`).
- **🔑 "Configura tu API key de Gemini"** → falta crear el archivo `.env` o la
  clave quedó mal pegada. Revisa [Configurar el archivo .env](#-configurar-el-archivo-env).
- **El puerto 8050 está ocupado ("Address already in use")** → ya hay otro
  dashboard corriendo. Cierra la otra terminal o mira la solución rápida en
  [`guia_taller/troubleshooting.md`](guia_taller/troubleshooting.md).

---

Hecho con cariño para que cualquier emprendedor o emprendedora descubra que
**programar con IA ya no es solo para informáticos**. 🚀
