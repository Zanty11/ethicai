# EthicAI ⚖️

Asistente socrático para el análisis de dilemas éticos en inteligencia
artificial, periodismo y comunicación, pensado para cualquier persona:
estudiantes, periodistas, comunicadores, desarrolladores o curiosos.

Autores: Santiago Matute y Andrés Cuenca (2026).

**Pruébalo en línea:** [ethic-ai.streamlit.app](https://ethic-ai.streamlit.app)
(sin registro; si estuvo varios días sin visitas, pulsa el botón para
despertarla y espera menos de un minuto).

EthicAI no emite veredictos: identifica los valores en conflicto, cita el
artículo o principio pertinente de **20 documentos** (1.807 fragmentos) y
devuelve la decisión al usuario con preguntas:

- **Internacionales:** Carta Mundial de Ética para Periodistas (FIP), Código
  de Ética de la SPJ (2026) y Recomendación de la UNESCO sobre la ética de la IA.
- **Brasil:** código de ética de la FENAJ y LGPD.
- **Colombia:** Ley 1581 de 2012 y Guía Ética de IA de MinTIC.
- **Argentina:** Constitución Nacional, leyes de datos personales, propiedad
  intelectual, servicios audiovisuales, internet y estatuto del periodista,
  normas de IA de la Jefatura de Gabinete y la AAIP, Guía e informe 2026 de
  ADEPA y las políticas de IA de Chequeado y Todo Jujuy.

Cada cita se puede pulsar para leer el texto original resaltado en el PDF, y
la conversación se puede guardar en PDF con los textos citados. En el celular
se instala como app ("Añadir a pantalla de inicio").

## Arquitectura

| Capa | Tecnología | Archivo |
|---|---|---|
| Presentación | Streamlit | `app.py` |
| Orquestación | Python (flujo por estados, clasificador JSON) | `ethicai/orquestador.py` |
| Conocimiento | Fragmentación por artículo + embeddings locales multilingües (`fastembed`) + búsqueda híbrida (vectores + BM25) sobre un índice NumPy | `ethicai/ingesta.py`, `ethicai/vectores.py`, `ethicai/indice.py` |
| Clasificación | Groq (`gpt-oss-120b`), con Gemini de respaldo | `ethicai/externo.py`, `ethicai/llm.py` |
| Generación | Gemini 3.5 Flash-Lite (Google AI Studio), con modelos y proveedor de respaldo | `ethicai/llm.py`, `ethicai/prompts.py` |
| Control de citas | Verificación de citas contra los fragmentos recuperados | `ethicai/citas.py` |

## Documentación

| Documento | Contenido |
|---|---|
| [docs/arquitectura.md](docs/arquitectura.md) | Requerimientos, arquitectura y justificación de cada decisión |
| [docs/base_conocimiento.md](docs/base_conocimiento.md) | Documentos, preprocesamiento, fragmentación e índice |
| [docs/manual_usuario.md](docs/manual_usuario.md) | Manual de usuario |
| [docs/informe_pruebas.md](docs/informe_pruebas.md) | Batería, resultados alfa / beta y matriz de errores |
| [docs/guia_calificacion.md](docs/guia_calificacion.md) | Cómo calificar las respuestas (exactitud, citas, alucinación) |
| [docs/prueba_usuarios.md](docs/prueba_usuarios.md) | Guion de la prueba con usuarios y cuestionario SUS |
| [docs/plan_evolucion.md](docs/plan_evolucion.md) | Escalabilidad y plan de evolución regional |

## Puesta en marcha (local)

1. Instala Python 3.10 o superior.
2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. Crea una clave gratuita en [Google AI Studio](https://aistudio.google.com/apikey).
4. Copia `.streamlit/secrets.toml.example` como `.streamlit/secrets.toml` y pega tu clave.
5. Ejecuta (los PDF de la FIP, la SPJ y la UNESCO ya vienen en `data/fuentes/`):
   ```bash
   streamlit run app.py
   ```

## Configuración

Todos los parámetros se leen de `.streamlit/secrets.toml` (o de los *Secrets*
de Streamlit Cloud) o, si no están ahí, de variables de entorno. Solo la clave
es obligatoria; la clave nunca va en el código.

| Variable | Por defecto | Qué controla |
|---|---|---|
| `GEMINI_API_KEY` | — | Clave de Google AI Studio (obligatoria) |
| `ETHICAI_MODELO_CHAT` | `gemini-3.5-flash-lite` | Modelo que redacta las respuestas |
| `ETHICAI_MODELO_CLASIFICADOR` | `gemini-3.5-flash-lite` | Modelo que clasifica cada mensaje |
| `ETHICAI_MODELOS_RESPALDO` | `gemini-3.1-flash-lite,gemini-3.5-flash` | Modelos de respaldo si uno se agota, se satura o tarda |
| `ETHICAI_MODELO_EMBEDDINGS` | `local:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | Modelo de embeddings del índice: local (corre dentro de la app, sin cuota) o `gemini-embedding-001`. Cambiarlo recalcula todo el índice |
| `ETHICAI_TOP_K` | `6` | Fragmentos recuperados por consulta |
| `ETHICAI_UMBRAL` | `0.35` (`0.60` con Gemini) | Similitud mínima para considerar que hay respaldo |
| `ETHICAI_MAX_POR_DOCUMENTO` | `2` | Fragmentos máximos de un mismo documento cuando otro documento tiene fragmentos cercanos (`0` = sin límite) |
| `ETHICAI_MARGEN_DIVERSIDAD` | `0.08` | Distancia máxima a la similitud del mejor fragmento para dar lugar a otro documento |
| `ETHICAI_TEMPERATURA` | `0.3` | Temperatura de generación |
| `ETHICAI_RAZONAMIENTO` | `low` | Nivel de razonamiento del modelo (menos = más rápido) |
| `ETHICAI_TIEMPO_MAXIMO` | `12` | Segundos de espera al último modelo disponible |
| `ETHICAI_TIEMPO_PRIMER_INTENTO` | `10` | Segundos de espera al primer modelo cuando hay otro de respaldo (Gemini no admite menos de 10) |
| `ETHICAI_PAUSA_LENTO` | `15` | Minutos sin usar un modelo que no respondió a tiempo |
| `ETHICAI_FECHA_CORPUS` | `2026-12-15` | Fecha de actualización de la base (se muestra en "Acerca de") |
| `ETHICAI_MAX_CARACTERES` | `2000` | Largo máximo de un mensaje |
| `ETHICAI_EXTERNO_API_KEY` | — | Clave del proveedor externo de respaldo (opcional, ver abajo) |
| `ETHICAI_EXTERNO_NOMBRE` | `Groq` | Nombre del proveedor (se muestra en "Acerca de y privacidad") |
| `ETHICAI_EXTERNO_URL` | `https://api.groq.com/openai/v1` | URL de su API compatible con OpenAI |
| `ETHICAI_EXTERNO_MODELO` | `openai/gpt-oss-120b` | Modelo del proveedor externo |
| `ETHICAI_EXTERNO_RAZONAMIENTO` | `low` | `reasoning_effort` del modelo externo (vacío si no lo admite) |
| `ETHICAI_EXTERNO_TIEMPO_MAXIMO` | `30` | Segundos de espera al proveedor externo |
| `ETHICAI_CLASIFICADOR` | `externo` | Quién clasifica los mensajes: `externo` (con Gemini de respaldo) o `gemini` |
| `ETHICAI_EXTERNO_TIEMPO_CLASIFICAR` | `10` | Segundos de espera al externo al clasificar; después clasifica Gemini |
| `ETHICAI_MEMORIA_RESPUESTAS` | `200` | Preguntas repetidas (al inicio de una conversación) que se responden sin llamar al modelo; `0` lo desactiva |

### Proveedor externo de respaldo (opcional)

Si los tres modelos de Gemini fallan (cuota diaria agotada, servicio saturado
o caído, cortes de red), EthicAI puede responder con otro proveedor en lugar
de mostrar un error. No se mezclan respuestas de varios modelos: Gemini
redacta siempre que puede y el proveedor externo solo redacta cuando Gemini no
puede. Así las citas siguen siendo coherentes y la latencia no aumenta.

Con la clave configurada, el proveedor externo además **clasifica** cada
mensaje (decide si está en el tema, si es un caso y cómo buscar). Así cada
mensaje gasta una sola llamada de Gemini, la de la respuesta, en lugar de dos.
Si el externo falla o tarda más de 10 s, clasifica Gemini. Con
`ETHICAI_CLASIFICADOR=gemini` se vuelve al comportamiento anterior.

Además, una pregunta repetida al inicio de una conversación (mismo texto y
mismo idioma) se responde con la respuesta ya generada, sin llamar a ningún
modelo. Útil en demostraciones, donde se repiten las preguntas de ejemplo.

- Por defecto se usa Groq con `openai/gpt-oss-120b` (tiene capa gratuita):
  crea una clave en [console.groq.com/keys](https://console.groq.com/keys) y
  pégala como `ETHICAI_EXTERNO_API_KEY`. Sirve cualquier API compatible con
  OpenAI cambiando `ETHICAI_EXTERNO_URL` y `ETHICAI_EXTERNO_MODELO`.
- Sin esa clave no se usa ningún otro proveedor.
- La búsqueda en la base de conocimiento no usa ningún proveedor: los
  embeddings los calcula un modelo local dentro de la app.
- Cuando está configurado, "Acerca de y privacidad" avisa que el mensaje puede
  enviarse a ese proveedor.

## Agregar documentos a la base de conocimiento

1. Copia el PDF en `data/fuentes/`.
2. Agrega su ficha en `data/fuentes/catalogo.json` (sigla, nombre, organismo,
   ámbito o país, tipo de documento, año, idioma y enlace oficial).
3. Actualiza `ETHICAI_FECHA_CORPUS` y abre la app: el índice se rehace solo y
   únicamente calcula los embeddings de los fragmentos nuevos.

Los documentos con artículos ("Artículo 1", "Art. 2") o numerales ("1.", "2.")
se dividen en un fragmento por artículo; los demás, en ventanas de unas 150
palabras. Cada fragmento guarda su página, de modo que las citas abren el PDF
en la página exacta. Para revisar el resultado: `python -m ethicai.ingesta`.

## Publicar en Streamlit Community Cloud (gratis)

1. Sube este proyecto a un repositorio de GitHub (sin `secrets.toml`).
2. Entra a [share.streamlit.io](https://share.streamlit.io) con tu cuenta de GitHub y
   pulsa **Create app → Deploy a public app from GitHub**.
3. Elige el repositorio, la rama `main` y el archivo `app.py`. En **App URL**
   puedes poner un nombre corto (p. ej. `ethicai`).
4. En **Advanced settings** elige **Python 3.12** y, en **Secrets**, pega:
   ```toml
   GEMINI_API_KEY = "tu-clave-de-google-ai-studio"
   # Opcional, respaldo si Gemini no responde:
   ETHICAI_EXTERNO_API_KEY = "tu-clave-de-groq"
   ```
5. Pulsa **Deploy**. La app usa el índice incluido en `data/indice/`, así que no
   recalcula nada al arrancar; la primera vez descarga el modelo de embeddings
   (~220 MB) y tarda un poco más en despertar. Cada `git push` a `main` la
   actualiza.

Las apps gratuitas se duermen tras varios días sin visitas; al abrirla de nuevo
basta con pulsar el botón para despertarla (tarda menos de un minuto).

Si después de un `git push` la app muestra un error (por ejemplo `KeyError`),
suele ser porque Streamlit Cloud recargó `app.py` pero conservó en memoria la
versión anterior de un módulo de `ethicai/`. Se arregla con **Manage app → ⋮ →
Reboot app**; no borra las conversaciones, que viven en el navegador.

### Visita automática

Streamlit Cloud duerme la app tras unas 12 horas sin visitas. Para evitarlo,
GitHub Actions la abre cada hora con un navegador real
(`.github/workflows/visita.yml`) y, si la encuentra dormida, la despierta. Es
tan seguido porque GitHub se salta algunas de estas tareas. No hace preguntas,
así que no gasta cuota de los modelos. GitHub apaga las tareas
programadas tras 60 días sin cambios en el repositorio: se reactivan en la
pestaña **Actions**, donde también se puede lanzar una visita a mano.

## Pruebas

```bash
pip install -r requirements-dev.txt
python -m pytest            # pruebas automáticas, sin internet (modelo simulado)
python -m pruebas.evaluar   # 54 consultas contra el modelo real -> pruebas/resultados.csv
python -m ethicai.ingesta   # muestra cómo quedaron los fragmentos
```

## Estructura

```
app.py                     interfaz Streamlit
ethicai/
  config.py                parámetros (modelos, top-k, umbral, temperatura)
  catalogo.py              fichas de los documentos (data/fuentes/catalogo.json)
  ingesta.py               PDF -> fragmentos con su página
  vectores.py              embeddings locales (modelo multilingüe con fastembed)
  indice.py                índice vectorial y búsqueda híbrida (vectores + BM25)
  llm.py                   cliente de Gemini con reintentos y modelos de respaldo
  externo.py               proveedor externo de respaldo (API compatible con OpenAI)
  prompts.py               mensajes, prompt de sistema y perspectivas éticas
  orquestador.py           flujo conversacional
  citas.py                 verificación de citas
  estilo.py                quita arranques de relleno ("Es una pregunta excelente.")
data/fuentes/              PDF de la base de conocimiento y su catálogo
static/fuentes/            copia de los PDF que sirve la app (se crea sola, no va a git)
static/pdfjs/              visor PDF.js 6.5.438 de Mozilla (Apache 2.0) que resalta la cita
static/manifest.json       app instalable en el celular (íconos: static/crear_iconos.py)
tests/                     pruebas automáticas (pytest)
pruebas/                   54 consultas de prueba, las 32 preguntas del docente, script de evaluación y resultados
docs/                      documentación técnica, manual, informe de pruebas y plan
```

**Citas verificables.** Cada cita de una respuesta se puede pulsar: abre a un
lado el texto del fragmento y un enlace al documento original, que se abre en
el visor PDF.js con ese texto resaltado. `static/pdfjs/` es la distribución
oficial de PDF.js sin mapas de depuración ni idiomas que la app no usa; el
único añadido es `web/ethicai.mjs` (cargado desde `viewer.html`), que busca el
fragmento completo y, si cruza un salto de página, sus primeras palabras, y
pone en la pestaña el nombre del documento.

## Limitaciones

- Depende de la capa gratuita de Google AI Studio, que tiene límites de
  solicitudes por minuto y por día. Cuando un modelo se satura, la app pasa
  al siguiente sin esperar; con todos saturados, las respuestas tardan más.
- La recuperación documental reduce las respuestas sin respaldo, pero no las
  elimina; el usuario debe verificar las citas en el documento original.
- El umbral de similitud (0,35 con el modelo local) se calibró con la batería
  de `pruebas/`: las consultas del dominio obtuvieron 0,38 a 0,86 y las de
  fuera de dominio 0,18 a 0,46 (estas las descarta antes el clasificador).
- El "mapa del corpus" que ayuda al clasificador a nombrar el artículo o
  principio de cada tema (`ethicai/prompts.py`) se mantiene a mano: al agregar
  un documento hay que sumarlo allí.
- La base todavía no incluye normativa de Ecuador; ante una consulta de otra
  jurisdicción, el bot debe aclarar que los documentos no son de ese país.
- La app necesita ~700 MB de memoria por el modelo de búsqueda local: entra en
  Streamlit Community Cloud, pero no en servidores gratuitos de 512 MB.
