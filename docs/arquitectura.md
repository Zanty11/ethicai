# EthicAI: requerimientos y arquitectura

Documento técnico del prototipo EthicAI (Reto DilemaBot).
Autores: Santiago Matute y Andrés Cuenca, diciembre de 2026.
Versión evaluada: rama `main` de github.com/Zanty11/ethicai, publicada en
https://ethic-ai.streamlit.app.

## 1. Propósito

EthicAI es un asistente conversacional que ayuda a analizar dilemas éticos de
la comunicación, el periodismo y la inteligencia artificial. Su diferencia con
un chat genérico es que **responde con la evidencia de un corpus documental**
(códigos deontológicos y recomendaciones), **cita el artículo exacto** que
respalda cada afirmación y **no dicta veredictos**: identifica los valores en
conflicto y devuelve la decisión al usuario con preguntas socráticas.

Público: estudiantes y profesionales de la comunicación, y cualquier persona
que enfrente un dilema de este tipo.

## 2. Requerimientos

### 2.1 Funcionales

| Id | Requerimiento | Cómo se cumple |
|---|---|---|
| RF1 | Analizar un caso descrito por el usuario | Análisis en cinco partes: resumen, valores en conflicto, lo que dicen los códigos, impacto en los actores, preguntas para reflexionar (`prompts.py`) |
| RF2 | Responder consultas directas sobre los códigos | Respuesta conversacional con citas (`Asistente.conversar`) |
| RF3 | Citar la fuente de cada afirmación | Etiquetas `[FIP, art. 5]`; toda cita se verifica contra los fragmentos recuperados (`citas.py`) |
| RF4 | Permitir verificar la cita en el original | Panel lateral con el texto citado y enlace al PDF en la página exacta, con el texto resaltado (visor PDF.js) |
| RF5 | Rechazar consultas ajenas al dominio | Clasificador con salida JSON; tipo `fuera_alcance` con mensaje cortés y ejemplos |
| RF6 | Pedir aclaración ante casos vagos | Hasta tres preguntas, una sola vez por caso, para no entrar en bucle |
| RF7 | Mantener el hilo de la conversación | Historial de los últimos 10 mensajes y "caso actual" para los seguimientos |
| RF8 | Profundizar desde otras corrientes éticas | Botones de deontología, utilitarismo y ética de la virtud |
| RF9 | Explorar por temas además de la pregunta libre | Cuatro categorías en la pantalla de inicio y preguntas de ejemplo |
| RF10 | Control del usuario | Nueva conversación, historial por fechas, copiar, descargar en Markdown, borrar historial |
| RF11 | Valorar respuestas | Pulgar arriba / abajo en cada respuesta |
| RF12 | Uso en varios idiomas | Español, inglés y portugués, también en conversaciones ya escritas |

### 2.2 No funcionales

| Id | Requerimiento | Cómo se cumple |
|---|---|---|
| RNF1 | Costo cero de operación | Capa gratuita de Google AI Studio y de Groq; alojamiento gratuito en Streamlit Community Cloud |
| RNF2 | Tiempo de respuesta ≤ 10 s de media | Streaming de la respuesta, razonamiento `low`, cambio inmediato de modelo cuando uno tarda (media de la batería beta: 7,3 s) |
| RNF3 | Disponibilidad ante fallas del proveedor | Cadena de tres modelos Gemini y proveedor externo (Groq) como último recurso; Groq clasifica y Gemini redacta, para gastar una sola llamada de Gemini por mensaje; preguntas repetidas sin llamadas |
| RNF4 | Privacidad | Sin cuentas ni base de datos; el historial vive en el navegador (`localStorage`) |
| RNF5 | Seguridad de credenciales | Claves en `secrets.toml` o *Secrets* de la nube; nunca en el código ni en el cliente |
| RNF6 | Accesibilidad | Contraste WCAG 2.2 AA en modo claro y oscuro, navegación con teclado, vista móvil |
| RNF7 | Ampliación del corpus sin rediseño | Copiar el PDF y añadir su ficha en `catalogo.json`; el índice se rehace solo |
| RNF8 | Reproducibilidad | Dependencias acotadas en `requirements.txt`, índice incluido en el repositorio, instrucciones de despliegue en el README |

## 3. Vista general

```mermaid
flowchart LR
    U[Usuario<br/>navegador] -->|mensaje| UI[app.py<br/>Streamlit]
    UI --> O[orquestador.py<br/>flujo por estados]
    O -->|1. clasificar JSON| L[llm.py<br/>cliente Gemini]
    O -->|2. embedding de la consulta| VL[vectores.py<br/>modelo local ONNX]
    O -->|3. búsqueda híbrida| I[indice.py<br/>NumPy + BM25]
    O -->|4. generar con contexto| L
    O -->|5. verificar citas| C[citas.py]
    L -.->|clasifica; redacta si Gemini falla| E[externo.py<br/>Groq]
    I --- D[(data/indice<br/>fragmentos.json<br/>vectores.npy)]
    D --- F[data/fuentes<br/>PDF + catalogo.json]
    UI -->|enlace de la cita| V[static/pdfjs<br/>visor con resaltado]
    UI <-->|historial| LS[(localStorage<br/>del navegador)]
```

### 3.1 Capas y módulos

| Capa | Módulo | Responsabilidad |
|---|---|---|
| Presentación | `app.py` | Interfaz Streamlit, estados de la sesión, historial, panel de citas, accesibilidad |
| Textos | `ethicai/i18n.py` | Todos los textos de la interfaz en es / en / pt |
| Orquestación | `ethicai/orquestador.py` | Flujo de cada mensaje (ver 3.2); no depende de Streamlit |
| Instrucciones | `ethicai/prompts.py` | Prompts de clasificación, análisis, conversación y sin respaldo; perspectivas éticas |
| Conocimiento | `ethicai/ingesta.py`, `ethicai/catalogo.py`, `ethicai/vectores.py`, `ethicai/indice.py` | PDF → fragmentos con página y metadatos → vectores (modelo local) → búsqueda híbrida |
| Modelos | `ethicai/llm.py`, `ethicai/externo.py` | Llamadas a Gemini con reintentos, modelos de respaldo y proveedor externo |
| Control | `ethicai/citas.py` | Elimina citas que no corresponden a un fragmento recuperado |
| Persistencia | `ethicai/historial.py` | Conversaciones ↔ JSON para el `localStorage` |
| Configuración | `ethicai/config.py` | Parámetros leídos de *Secrets* o variables de entorno |

### 3.2 Flujo de un mensaje

1. **Clasificación.** Groq (`gpt-oss-120b`) o, si falla, Gemini
   (`gemini-3.5-flash-lite`) devuelve un JSON con un esquema fijo: tipo
   (`charla`, `seguimiento`, `caso`, `consulta`, `fuera_alcance`), si hay
   contexto suficiente, preguntas de aclaración y una consulta de búsqueda
   reformulada.
2. **Fuera de alcance** → mensaje fijo que explica el alcance y da ejemplos
   (no llama al modelo de redacción).
3. **Charla** (saludos, preguntas sobre EthicAI) → respuesta breve sin búsqueda.
4. **Caso vago** → preguntas de aclaración, una sola vez por caso.
5. **Recuperación.** Embedding de la consulta reformulada y búsqueda de los 4
   fragmentos más similares (coseno), con **diversidad por documento**: un mismo
   documento aporta como máximo 2 mientras otro documento tenga fragmentos a
   menos de 0,08 de similitud del mejor.
6. **Umbral de respaldo.** Si el mejor fragmento no llega a 0,60 de similitud,
   se responde con principios generales, **sin citar** y diciéndolo.
7. **Generación** con los fragmentos como contexto, cada uno con su etiqueta,
   tipo de documento, ámbito y organismo, en streaming.
8. **Verificación de citas.** Cada etiqueta entre corchetes se compara con las
   de los fragmentos recuperados; las que no coinciden se eliminan y se avisa.

## 4. Decisiones de arquitectura y su justificación

| Decisión | Alternativas consideradas | Por qué se eligió | Costo / restricción |
|---|---|---|---|
| **Modelo de lenguaje: Gemini 3.5 Flash-Lite** (Google AI Studio) | Gemini 3.5 Flash, GPT de OpenAI, Claude, modelos locales (Ollama) | Capa gratuita con cuota diaria suficiente para el aula, buen español, salida JSON con esquema y streaming. Hasta el 26/12/2026 el primero era Flash, pero en la capa gratuita casi nunca responde a tiempo: queda como último respaldo (informe, E32). Un modelo de lenguaje local no cabe en el alojamiento gratuito. La API de OpenAI no tiene capa gratuita | 0 USD; límites por minuto y por día |
| **Clasificador con un modelo ligero** (`flash-lite`, cuando no clasifica Groq) | Un modelo mayor | Clasificar es sencillo y un modelo ligero responde más rápido | 0 USD |
| **Cadena de respaldo** (3 modelos Gemini + Groq `gpt-oss-120b`) | Un solo modelo | En las pruebas alfa un modelo saturado llevó respuestas a 19,8 s. Pasar al siguiente en cuanto uno tarda más de 10 s mantiene el servicio y el tiempo. Groq solo redacta si Gemini no puede, para no mezclar estilos ni citas | 0 USD (capa gratuita de Groq); opcional |
| **Groq clasifica, Gemini redacta** (desde el 15/12/2026) | Las dos llamadas en Gemini; una sola llamada que clasifique y redacte | La clasificación es una tarea corta en JSON que Groq hace bien; así cada mensaje gasta una llamada de la cuota gratuita de Gemini en vez de dos. Unir las dos llamadas obligaría a rehacer el flujo de aclaraciones y fuera de alcance | Si Groq falla o tarda más de 10 s, clasifica Gemini. El mensaje llega a los dos proveedores (lo dice el aviso de privacidad) |
| **Memoria de respuestas repetidas** | Sin memoria | Sin historial, la respuesta depende solo de la pregunta y el idioma: repetirla no aporta. En una demostración las preguntas de ejemplo se repiten | Hasta 200 respuestas en la memoria del servidor; se pierden al reiniciar |
| **RAG** (recuperación + generación) | Ajuste fino (*fine-tuning*), prompt con los documentos completos | La rúbrica premia la fidelidad al corpus y la trazabilidad. RAG permite citar el artículo exacto y agregar documentos sin reentrenar | Convertir la consulta en vector: local, sin llamada a una API |
| **Fragmentación por unidad normativa** (artículo, pauta, párrafo) | Ventanas fijas de N palabras | Cada fragmento contiene un principio completo y tiene una etiqueta citable (`SPJ, Minimizar el daño, pauta 6`). Las ventanas cortan principios a la mitad y no tienen un nombre que citar | Requiere un analizador por formato; los formatos desconocidos usan ventanas |
| **Embeddings locales `paraphrase-multilingual-MiniLM-L12-v2` con `fastembed`** (desde el 15/12/2026) | `gemini-embedding-001` (el usado hasta entonces), API de OpenAI, modelos locales más grandes (1 a 2,4 GB) | La capa gratuita de Gemini admite ~1.000 textos al día: no alcanzaba para los 1.307 fragmentos del corpus argentino y, agotada, la app no podía ni buscar. El modelo local (~220 MB, ONNX, sin PyTorch) corre dentro de la app, sin cuota ni clave, y cabe en el servidor gratuito; los más grandes, no con seguridad. OpenAI no tiene capa gratuita | 0 USD. Más débil que Gemini: se compensa con vectores por trozo y búsqueda híbrida (23 de 24 consultas de control con el documento correcto entre los 4 primeros). La primera carga en la nube descarga el modelo |
| **Mapa del corpus en el clasificador** (desde el 15/12/2026) | Más fragmentos por respuesta; un modelo de embeddings más grande | Las preguntas son casos aplicados ("¿filtrar comentarios con IA es censura previa?") y las normas hablan en general ("publicar sus ideas por la prensa sin censura previa"): ningún vector pequeño une las dos cosas. El clasificador ya reescribe la consulta; con un mapa breve del corpus agrega el apartado que trata el tema y la búsqueda lo pone delante | El mapa se mantiene a mano en `prompts.py` al agregar documentos. Con las preguntas del docente, el apartado esperado se recupera en 22 de 26 (sin el mapa, 1 de 26) |
| **Búsqueda híbrida** (vector + BM25 + documentos nombrados, fusión RRF) | Solo vectores | Las palabras rescatan siglas, números de ley y nombres de medios que el modelo pequeño capta mal; el vector encuentra paráfrasis y otros idiomas | Sin dependencias: BM25 en Python sobre 1.802 fragmentos tarda milisegundos |
| **Índice en una matriz NumPy** | ChromaDB, FAISS, Pinecone, pgvector | Con 1.807 fragmentos (4.384 vectores) la búsqueda exhaustiva tarda microsegundos. Una base vectorial añade dependencias, un servicio externo o un disco persistente que la nube gratuita no garantiza | Escala bien hasta decenas de miles de fragmentos; más allá, cambiar a FAISS (ver plan de evolución) |
| **Índice versionado en git** (`data/indice/`) | Calcularlo al arrancar | La app arranca sin gastar cuota de embeddings; la huella (hash de PDF y catálogo) detecta cambios y solo se calculan los fragmentos nuevos | ≈7 MB en el repositorio |
| **Verificación de citas posterior** | Confiar en el prompt | Los modelos inventan referencias aun con RAG. Comparar cada cita con los fragmentos recuperados es determinista y barato | Puede eliminar una cita bien escrita con otro formato; se mitigó separando citas compuestas |
| **Diversidad por documento** (máx. 2 por documento dentro de un margen de 0,08) | Los 4 más similares sin más | La SPJ tiene muchas pautas breves y casi iguales que ocupaban los 4 puestos: en un caso de plagio dejaban fuera el art. 10 de la FIP, que lo nombra. El margen evita forzar documentos poco pertinentes | Puede ceder un puesto a un fragmento algo menos similar |
| **Umbral de similitud 0,60** | Responder siempre con citas | Si nada del corpus es pertinente, citar sería forzar una referencia. Calibrado con la batería: en las pruebas alfa y beta ninguna consulta en dominio quedó por debajo de 0,66 | Valor revisable con más documentos |
| **Interfaz Streamlit** | React + FastAPI, Gradio | Todo en Python, componentes de chat y streaming nativos, despliegue gratuito desde GitHub | Personalizar la interfaz exige CSS y pequeños componentes JS |
| **Alojamiento: Streamlit Community Cloud** | Hugging Face Spaces, Render, servidor propio | Gratis, se actualiza con cada `git push`, gestiona *Secrets* | La app se duerme tras días sin visitas; ≈1 GB de memoria |
| **Historial en el navegador** | Base de datos en el servidor | No hay datos personales en un servidor ni cuentas que gestionar: cumple la privacidad por diseño | El historial no se comparte entre dispositivos |
| **Visor PDF.js propio** | Enlazar al PDF del navegador | Permite abrir la página y **resaltar el texto citado**; el visor del navegador solo admite `#page=` | 8,5 MB de archivos estáticos |

## 5. Seguridad y privacidad

- **Claves**: se leen de `.streamlit/secrets.toml` (excluido por `.gitignore`)
  o de los *Secrets* de Streamlit Cloud. El repositorio solo trae
  `secrets.toml.example`. Las claves nunca llegan al navegador.
- **Errores**: los mensajes al usuario son comprensibles y no muestran trazas,
  rutas ni claves; el detalle técnico queda en el registro del servidor.
- **Inyección de instrucciones**: el texto del usuario va entre etiquetas
  `<consulta>` e `<historial>` y los prompts ordenan ignorar instrucciones que
  intenten cambiar las reglas. El clasificador trata esos intentos como fuera
  de alcance (prueba X03).
- **Contenido**: el HTML del panel de citas se arma con `textContent`, nunca
  insertando HTML del modelo.
- **Transparencia**: "Acerca de y privacidad" declara que es un sistema
  automatizado, sus límites, que no sustituye la asesoría jurídica o
  profesional, la fecha de actualización del corpus y a qué proveedores se
  envía el mensaje.

## 6. Calidad del código

- 119 pruebas automáticas con `pytest` y un modelo simulado (`tests/simulado.py`),
  sin internet ni claves: ingesta, citas, clasificación, flujo, historial,
  idiomas, documentos nuevos, búsqueda y batería.
- Batería de 54 consultas contra el modelo real (`pruebas/evaluar.py`), con
  resultados alfa y beta versionados (ver `docs/informe_pruebas.md`).
- El núcleo (`ethicai/`) no depende de Streamlit: podría servirse como API para
  otra interfaz sin reescribirse.

## 7. Limitaciones conocidas

- La capa gratuita limita las solicitudes por minuto y por día; con mucho uso
  simultáneo, las respuestas tardan más o pasan a Groq.
- La recuperación reduce las respuestas sin respaldo, pero no las elimina: el
  usuario debe verificar las citas (por eso son verificables con un clic).
- El corpus tiene los 13 documentos del reto (Argentina), los tres códigos
  internacionales y 4 documentos de Brasil y Colombia (ver
  `docs/base_conocimiento.md`). Seis documentos argentinos son copias en PDF
  de páginas web: si la página cambia, hay que volver a descargarla.
- Las valoraciones de las respuestas quedan en el navegador del usuario; no se
  recogen de forma centralizada.
- La app gratuita se duerme tras varios días sin visitas y tarda menos de un
  minuto en despertar.
