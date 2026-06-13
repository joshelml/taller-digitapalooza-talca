# 📊 Dashboard de Tienda Aurora

Un panel de control web para mirar tu negocio de un vistazo, hecho con
[Plotly Dash](https://dash.plotly.com/). Tiene 4 pestañas:

| Pestaña | ¿Qué muestra? |
|---|---|
| 📊 Resumen | Ventas y utilidad del mes, margen promedio, alertas de stock y dos gráficos |
| 📦 Inventario | Tabla **editable**: cambia costos, precios o stock y los márgenes se recalculan solos |
| 🔮 Simulador | "¿Qué pasa si subo los precios un X%?" — compara tu utilidad actual con la proyectada |
| 📥 Exportar | Descarga un reporte Excel con formato (incluye las ediciones que hiciste) |

Toda la lógica del negocio (cálculos de utilidad, ventas, márgenes) vive en
`funciones_negocio.py`, en la carpeta de arriba. Este dashboard solo la usa:
así, si cambias una fórmula, se actualiza en todas las apps del taller a la vez.

---

## ▶️ Cómo correrlo en tu computador (gratis)

1. Abre una terminal en la carpeta raíz del taller (`taller-python-ia`).
2. Activa el entorno virtual del taller:

   ```powershell
   .venv\Scripts\activate
   ```

3. Entra a esta carpeta y ejecuta la app:

   ```powershell
   cd 01_dashboard
   python app.py
   ```

4. Abre tu navegador en **http://localhost:8050** 🎉
5. Para detenerla, vuelve a la terminal y presiona `Ctrl + C`.

> 💡 Si el puerto 8050 está ocupado, puedes cambiarlo con la variable de
> entorno `PORT` (por ejemplo `$env:PORT = "8060"` antes de ejecutar).
>
> Este dashboard **no necesita API keys**: funciona 100% con tus datos locales.

---

## ☁️ Desplegar en Dash Enterprise

[Dash Enterprise](https://plotly.com/dash/) es la plataforma de Plotly para
publicar apps Dash en internet de forma privada y segura (es de pago; lo de
arriba en tu computador es gratis). Pasos generales:

1. **Crear la app**: entra al **App Manager** de tu Dash Enterprise y crea una
   app nueva (por ejemplo `tienda-aurora-dashboard`).

2. **Subir el código**. La app debe ser autocontenida, así que junto a `app.py`
   tienes que subir también el "cerebro" y los datos:

   ```
   tienda-aurora-dashboard/
   ├── app.py                 ← esta app
   ├── requirements.txt       ← las librerías exactas que necesita
   ├── Procfile               ← le dice al servidor cómo arrancar
   ├── funciones_negocio.py   ← cópialo desde la carpeta raíz del taller
   └── datos/                 ← cópiala completa desde la raíz del taller
       ├── inventario.xlsx
       ├── ventas.xlsx
       └── negocio.db
   ```

   No hay que tocar el código: `app.py` busca `funciones_negocio.py` y la
   carpeta `datos` primero en la carpeta de arriba (estructura del taller) y,
   si no la encuentra, al lado de `app.py` (estructura de despliegue).

3. **Variables de entorno**: si tu app necesitara claves (como `GEMINI_API_KEY`
   en otras apps del taller), NO las subas en archivos. Se configuran en la
   **UI del App Manager** (sección *Environment Variables* de la app). Este
   dashboard en particular no necesita ninguna; el puerto (`PORT`) lo define
   la plataforma automáticamente.

4. **Cómo arranca la app en el servidor**: Dash Enterprise no ejecuta
   `python app.py`. Usa un servidor profesional llamado **gunicorn**, que lee
   el `Procfile`:

   ```
   web: gunicorn app:server --workers 2
   ```

   Eso significa: "del archivo `app.py`, toma la variable `server` y atiéndela
   con 2 procesos". Por eso la línea `server = app.server` de `app.py` es
   **obligatoria**: sin ella, el despliegue falla.

---

## 📁 Archivos de esta carpeta

| Archivo | Para qué sirve |
|---|---|
| `app.py` | La aplicación completa (layout + callbacks) |
| `requirements.txt` | Librerías con versiones exactas para el despliegue |
| `Procfile` | Instrucción de arranque para Dash Enterprise (gunicorn) |
| `README.md` | Este archivo 🙂 |
