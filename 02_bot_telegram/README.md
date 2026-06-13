# 🤖 Bot de Telegram — Tienda Aurora

Tu negocio en el bolsillo: dos bots de Telegram que responden sobre el
inventario y las ventas de la tienda. Ambos usan las mismas funciones de
`funciones_negocio.py` (el "cerebro" compartido del taller).

## ¿Cuál es la diferencia entre los dos bots?

| | `bot_basico.py` (sin IA) | `bot_genie.py` (con IA) 🧞 |
|---|---|---|
| Cómo le hablas | Comandos fijos: `/stock polera`, `/ventas mes` | En tus palabras: "¿cuánto queda de la polera azul?" |
| Qué necesita | Solo el token de Telegram | Token de Telegram **+** API key de Gemini |
| Cómo funciona | Lee las planillas y responde | La IA traduce tu pregunta a SQL, se valida que sea segura, se consulta la base y la IA redacta la respuesta |
| Cuándo usarlo | Siempre: es 100% confiable | Cuando quieras preguntar libremente |

## Paso 1: conseguir el token (gratis, 2 minutos)

1. En Telegram, busca y abre **@BotFather** (el bot oficial para crear bots).
2. Escríbele `/newbot` y sigue sus instrucciones (nombre y usuario del bot).
3. Copia el **token** que te entrega (se ve como `123456:ABC-DEF...`).
4. En la **raíz del proyecto**, copia `.env.example` como `.env` y pega el
   token en la línea `TELEGRAM_BOT_TOKEN=`.
5. Solo para el Genie: pega también tu API key de Gemini en
   `GEMINI_API_KEY=` (se crea gratis en https://aistudio.google.com/apikey).

## Paso 2: correr un bot

Desde la raíz del proyecto, en la terminal:

```
.venv\Scripts\python.exe 02_bot_telegram\bot_basico.py
```

o el Genie:

```
.venv\Scripts\python.exe 02_bot_telegram\bot_genie.py
```

Deja la ventana abierta (el bot vive mientras la terminal está abierta),
abre tu bot en Telegram y escríbele `/start`. Para apagarlo: `Ctrl+C`.

> 💡 Corre **un bot a la vez** con el mismo token: si los dos pelean por
> los mismos mensajes, Telegram se confunde.

## Comandos del bot básico

- `/start` — saludo y ayuda
- `/stock polera` — cuánto queda de un producto (busca por nombre parcial)
- `/ventas hoy` — resumen de ventas (también `semana` y `mes`)
- `/alertas` — productos bajo el stock mínimo
- `/top` — los 5 más vendidos del último mes

## 🔒 ¿Quién puede usar tu bot? (privacidad)

Importante: **cualquier persona puede encontrar tu bot en Telegram y
escribirle**, y el bot responde con datos de tu negocio. Por eso ambos bots
traen un "portero" que revisa la variable `TELEGRAM_USUARIOS_AUTORIZADOS`
del archivo `.env`:

- **Vacía (como viene por defecto)** → el bot responde a todo el mundo.
  Es el *modo taller*: así el público puede probarlo escaneando el QR.
- **Con tu ID** → el bot solo te responde a ti (y a quien tú agregues).
  Es el *modo negocio real*.

Cómo activarlo en 1 minuto:

1. Averigua tu ID de Telegram: pregúntale a **@userinfobot** en Telegram
   (o pon cualquier número en la variable, escríbele a tu bot, y él te
   dirá tu ID real en el mensaje de "bot privado").
2. En el `.env`, escribe: `TELEGRAM_USUARIOS_AUTORIZADOS=123456789`
   (varios IDs van separados por comas: `123456789,987654321`).
3. Reinicia el bot (`Ctrl+C` y volver a ejecutarlo).

> 💡 Para el taller déjala vacía; al terminar la demo, pon tu ID. Y un
> recordatorio: el **token** del bot es la llave maestra — si alguien lo
> tiene, puede hacerse pasar por tu bot. Nunca lo compartas ni lo subas
> a GitHub (el `.gitignore` del proyecto ya protege el `.env`).

## ¿Y el Genie qué hace por dentro?

```
pregunta → obtener_esquema() → generar_sql() → validar_sql()
        → ejecutar_sql_seguro() → redactar_respuesta() → respuesta 🧞
```

Mientras corre, la consola muestra cada **pregunta** y el **SQL generado**:
mírala para ver la magia por dentro. Y un detalle de privacidad importante:
a la IA solo se le envían los nombres de las columnas, **nunca tus datos**.
