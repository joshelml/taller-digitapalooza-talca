# ✨ Generador de publicaciones — Tienda Aurora

Una mini app web que escribe por ti **3 versiones de una publicación para
redes sociales** usando IA. Eliges un producto de tu inventario (o lo
escribes a mano), la plataforma (Instagram, Facebook Marketplace o
Mercado Libre) y el tono, y listo: copias la que más te guste con un clic.

La "receta" del prompt vive en `funciones_negocio.py` (en la carpeta raíz
del taller); esta app solo pone la vitrina.

## Cómo correrla

Desde esta carpeta, con el entorno del taller activado:

```
python generador.py
```

Y abre en tu navegador: **http://localhost:8060**

(Si quieres usar otro puerto, define la variable `PORT` antes de correrla.)

## Necesita tu API key de Gemini 🔑

Para que la IA funcione tienes que tener tu clave en el archivo `.env`
de la carpeta raíz del taller:

1. Copia `.env.example` y renómbralo como `.env`.
2. Pega tu clave en la línea `GEMINI_API_KEY=...`
   (se consigue gratis en https://aistudio.google.com/apikey).

Si no hay clave, la app igual abre, pero al generar te mostrará un
mensaje recordándote configurarla.
