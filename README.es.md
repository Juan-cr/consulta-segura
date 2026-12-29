# 🔒 ConsultaSegura

**Haga preguntas en español sobre datos de hogares y vea la respuesta en un mapa, sin mostrarle ningún registro a la IA.**

*[Read in English](README.md)*

![Demostración: mapa de la República Dominicana por provincia, una provincia resaltada y dos preguntas rechazadas por privacidad](docs/demo.gif)

Los programas sociales reúnen datos que muchas personas necesitan y pocas saben consultar. Entregárselos a un chatbot crea dos problemas: puede exponer datos personales y puede inventar cifras. ConsultaSegura separa las tareas:

> **La IA interpreta la pregunta. Python la valida. La base de datos calcula la respuesta.**

Todos los datos son **sintéticos**. El mapa y los nombres de las provincias son reales, pero los hogares y todas las cifras son inventados. Nada de lo que se muestra describe la realidad del país.

## Cómo protege los datos

| Riesgo | Qué hace el sistema |
|---|---|
| La IA ve registros personales | Solo recibe la pregunta y el diccionario de datos |
| La IA inventa una cifra | Nunca calcula. Lo hace SQL, y la frase sale de una plantilla |
| La IA devuelve algo dañino | Su respuesta no se da por confiable y se reconstruye con listas permitidas |
| Inyección de SQL o cambios en los datos | Los valores viajan como parámetros y SQLite solo permite leer una tabla |
| Un grupo pequeño identifica a alguien | No se muestran resultados de menos de 10 casos y los conteos se redondean a 5 |
| Un grupo oculto se deduce restando | Si hay que ocultar un grupo, se oculta al menos otro más |

## El error que definió esta versión

En el primer prototipo, la tabla reemplazaba los conteos pequeños por "<5", pero el gráfico usaba los números originales y los mostraba.

Ahora todo resultado pasa por **un único control** antes de crear el texto, el mapa, la tabla o el gráfico, y [las pruebas](tests/test_privacy.py) verifican que el mapa y el gráfico nunca muestren más que la tabla.

## Mapas

Cuando la respuesta trata de provincias, la aplicación las colorea en un mapa.

- **Cantidad y porcentaje son preguntas distintas.** El mapa de cantidades muestra sobre todo qué provincias son más grandes. El de porcentajes permite compararlas.
- **Las provincias ocultas siguen ocultas.** Se ven en el mismo gris que cualquier provincia sin resultado publicado.
- **La advertencia es parte de la imagen.** "Datos sintéticos" aparece en el mapa, incluso en una captura de pantalla.

Los límites provienen de [Natural Earth](https://www.naturalearthdata.com/) (dominio público). Son simplificados y no son oficiales.

## Cómo probarlo

Requiere Python 3.11 o posterior. Descargue o clone el repositorio, abra una terminal en su carpeta y ejecute:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Las seis preguntas de ejemplo funcionan **sin clave de API**, con interpretaciones escritas a mano. Para escribir las suyas, obtenga una [clave de Gemini](https://aistudio.google.com/apikey) y guárdela en la variable de entorno `GEMINI_API_KEY`.

## Resultados

- **69 pruebas automáticas** comprueban las cifras con pandas y simulan una IA comprometida.
- El prototipo pasó de **16/18 a 18/18** en su conjunto de preguntas. No demuestra una exactitud general, porque el prompt se corrigió con esas mismas preguntas.
- Esta versión incluye [25 preguntas nuevas](evaluation/cases.py), todavía sin medir con el modelo.

## Limitaciones

- Es una demostración, no un sistema de privacidad certificado. Quien haga muchas preguntas relacionadas podría deducir algo al comparar las respuestas.
- El texto de la pregunta se envía a Google Gemini. No incluya datos personales.
- La IA puede interpretar mal una pregunta. Por eso la aplicación muestra su interpretación y el SQL.
- "Nivel de condiciones de vida" es un puntaje creado para la demostración, no un índice oficial de pobreza.

## Autor

**Juan Carlos Pascual**. Comenzó como mi proyecto final de Inteligencia Artificial en UTESA, República Dominicana, y se reconstruyó con datos sintéticos para publicarlo. Es un proyecto independiente, sin afiliación ni respaldo de ninguna institución.

[Licencia MIT](LICENSE)
