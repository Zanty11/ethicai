# EthicAI: base de conocimiento y preprocesamiento

Cómo se construye, se procesa y se consulta el corpus documental de EthicAI.
Corresponde al criterio 2.3 de la rúbrica (cobertura y tratamiento del corpus).
Fecha de actualización del corpus: 15 de diciembre de 2026.

## 1. Documentos incorporados

| Sigla | Documento | Organismo | Ámbito | Tipo | Año | Idioma | Páginas | Fragmentos |
|---|---|---|---|---|---|---|---|---|
| FIP | Carta Mundial de Ética para Periodistas | Federación Internacional de Periodistas | Internacional | Código deontológico | 2019 | es | 1 | 17 |
| SPJ | Código de Ética de la SPJ | Society of Professional Journalists | Estados Unidos | Código deontológico | 2026 | en | 3 | 39 |
| UNESCO | Recomendación sobre la ética de la inteligencia artificial | UNESCO | Internacional | Recomendación de un organismo internacional | 2021 | es | 45 | 158 |
| FENAJ | Código de Ética de los Periodistas Brasileños | Federação Nacional dos Jornalistas | Brasil | Código deontológico | 2007 | pt | 4 | 19 |
| LGPD | Ley General de Protección de Datos Personales (Ley 13.709) | República Federativa de Brasil (traducción oficial de la ANPD) | Brasil | Ley | 2018 | es | 38 | 103 |
| Ley 1581 | Ley Estatutaria de Protección de Datos Personales | Congreso de la República de Colombia | Colombia | Ley | 2012 | es | 9 | 38 |
| MinTIC | Guía Ética para el Uso de Sistemas de IA en Entidades Públicas | Presidencia de la República y Ministerio TIC | Colombia | Guía de ética de la IA | 2025 | es | 62 | 126 |
| Constitución Argentina | Constitución de la Nación Argentina | Convención Nacional Constituyente | Argentina | Constitución | 1994 | es | 24 | 157 |
| Ley 26.032 | Ley de Libertad de Expresión en Internet | Congreso de la Nación Argentina | Argentina | Ley | 2005 | es | 1 | 2 |
| Ley 26.522 | Ley de Servicios de Comunicación Audiovisual, con notas, decretos 1225/2010, 1525/2009 y 1526/2009 y estatuto de RTA | Congreso de la Nación Argentina | Argentina | Ley | 2009 | es | 226 | 542 |
| Ley 11.723 | Ley de Propiedad Intelectual y su Decreto 41.233/34 | Congreso de la Nación Argentina | Argentina | Ley | 1933 | es | 21 | 143 |
| Ley 27.078 | Ley Argentina Digital | Congreso de la Nación Argentina | Argentina | Ley | 2014 | es | 27 | 112 |
| Ley 25.326 | Ley de Protección de los Datos Personales | Congreso de la Nación Argentina | Argentina | Ley | 2000 | es | 15 | 51 |
| Ley 12.908 | Estatuto del Periodista Profesional | Congreso de la Nación Argentina | Argentina | Ley (estatuto profesional) | 1946 | es | 16 | 86 |
| Disp. 2/2023 | Recomendaciones para una Inteligencia Artificial Fiable | Subsecretaría de Tecnologías de la Información | Argentina | Disposición (directrices éticas) | 2023 | es | 27 | 72 |
| Res. 161/2023 | Programa de Transparencia y Protección de Datos Personales en el Uso de la IA | Agencia de Acceso a la Información Pública | Argentina | Resolución | 2023 | es | 6 | 7 |
| ADEPA 2026 | Inteligencia artificial y medios argentinos 2026 | ADEPA | Argentina | Informe | 2026 | es | 57 | 106 |
| Guía ADEPA | Guía para el uso de la IA en los medios argentinos | ADEPA | Argentina | Guía de recomendaciones | 2025 | es | 6 | 12 |
| Chequeado | Política de uso de IA en Chequeado | Chequeado | Argentina | Política editorial de un medio | 2025 | es | 4 | 12 |
| Todo Jujuy | Uso e instrumentación de la IA en Todo Jujuy | Todo Jujuy | Argentina | Declaración editorial de un medio | — | es | 2 | 5 |
| | **Total (20 documentos)** | | | | | | **594** | **1.807** |

Cobertura: **los 13 documentos del reto** (la tabla "Normas argentinas
ejercicio periodístico" que entregó el docente: Constitución, leyes, normas
sobre IA y pautas de medios argentinos), más los códigos internacionales (FIP,
SPJ, UNESCO) y documentos nacionales de Brasil (un código deontológico y una
ley) y de Colombia (una ley y una guía de ética de la IA). Otros documentos se
pueden incorporar sin cambiar el código (sección 6).

De los 13 documentos argentinos, siete se recibieron en PDF. Los otros seis
solo se publican como página web (la Ley 26.032 y la Ley 27.078 en InfoLEG,
la Disposición 2/2023 y la Resolución 161/2023 en argentina.gob.ar, y las
políticas de IA de Chequeado y Todo Jujuy): se guardó una copia en PDF del
texto de la página, sin menús ni publicidad, con la URL y la fecha de consulta
(15 de diciembre de 2026) en la portada. La ficha de cada uno incluye además
el **tipo de medio** al que se aplica, tomado de la tabla del reto (prensa en
general, radio y TV, periodismo digital, protección de datos, trabajo
periodístico, IA en medios...), y se envía al modelo con cada fragmento.

El PDF de la Ley 26.522 es una compilación de 226 páginas: la ley, las notas
del proyecto, el decreto que la reglamenta con su anexo, dos decretos de
creación de organismos y el estatuto de Radio y Televisión Argentina. Cada
parte numera sus artículos desde 1, por lo que se citan por separado
("Ley 26.522, reglamentación, art. 68"; sección 2.3). La Ley 11.723 incluye
también su decreto reglamentario.

La FENAJ está en portugués: el modelo la cita en su idioma original y la
explica en el idioma del usuario. La LGPD se usa en la traducción al español
que publica la propia autoridad brasileña de protección de datos (ANPD),
actualizada con sus reformas; su artículo 4 excluye del ámbito de la ley el
tratamiento con fines exclusivamente periodísticos, lo que la hace útil para
contrastar la obligación legal con la deontológica.

Colombia no tiene un código deontológico periodístico oficial publicado en
línea. El más citado, el del Círculo de Periodistas de Bogotá (CPB), solo se
encontró reproducido en libros con derechos de autor, por lo que no se
incorporó; queda pendiente conseguirlo del propio CPB. El Marco Ético para la
IA de la Presidencia (2021) tampoco estaba disponible en su enlace oficial; se
usó la guía de 2025, oficial y vigente.

Cada documento tiene una ficha en `data/fuentes/catalogo.json` con sigla,
nombre, organismo, ámbito (país o internacional), tipo de documento, año,
idioma y enlace oficial. Esos metadatos:

- se envían al modelo junto a cada fragmento, para que **sitúe la fuente**
  ("la SPJ, un código deontológico de Estados Unidos...") y no mezcle marcos;
- se muestran en la interfaz (barra lateral, panel de citas y "Acerca de").

## 2. Canal de procesamiento

```
PDF ──pypdf──> texto por página ──limpieza──> fragmentación por unidad normativa
    ──> asignación de página ──> ficha del catálogo ──> embedding ──> índice
```

Código: `ethicai/ingesta.py` (extracción, limpieza y fragmentación),
`ethicai/catalogo.py` (fichas) y `ethicai/indice.py` (vectores y búsqueda).
Para revisar el resultado: `python -m ethicai.ingesta`.

### 2.1 Extracción

El texto se extrae página por página con `pypdf`. Se conserva el texto de cada
página para saber después en qué página empieza cada fragmento.

### 2.2 Limpieza

| Problema del PDF | Tratamiento |
|---|---|
| Guiones blandos (U+00AD) | Se eliminan |
| Palabras partidas al final de línea ("perio-\ndista") | Se unen |
| Saltos de línea y espacios múltiples | Se normalizan a un espacio |
| Texto en negrita que el PDF dibuja dos veces ("EEll  ppeerriiooddiissttaa") | Se detecta (cada carácter repetido) y se colapsa ("El periodista"); se usa en el preámbulo de la FIP |
| Números de página sueltos y títulos de sección pegados al párrafo anterior (UNESCO) | Se separan: el párrafo termina en la última línea con `.`, `;` o `:`; lo que sigue es título |
| Portada, índice y preámbulo de la Conferencia General (UNESCO) con su propia numeración 1., 2., 3. | Se localiza el inicio real de la Recomendación ("1. La presente Recomendación...") |
| Notas finales pegadas al último artículo o pauta (FIP, SPJ) | Se recortan |
| Números que no son de artículo (fechas, notas al pie, listas internas) | Un número solo abre bloque si es el **siguiente** de la secuencia (1, 2, 3...) |
| Encabezados y pies que se repiten en cada página ("LEY Nº 13.709…" en la LGPD, "Ley 1581 de 2012 5 EVA - Gestor Normativo" en la Ley 1581) | Se quitan las líneas de los bordes de la página que, sin contar sus cifras, aparecen en al menos el 40 % de las páginas, y los números sueltos en esos bordes. En un libro con encabezados alternos (Ley 26.522: "Servicios de comunicación audiovisual" en unas páginas, "decreto 1225/2010" en otras) también se quitan los títulos cortos (hasta 3 palabras) que se repiten en al menos el 8 % de las páginas. Nunca se quita un encabezado de artículo |
| Formatos de artículo de otros países ("Art. 1º", "Art 9º" sin punto, "Art. 55-A" de una reforma, artículos vetados que dejan huecos) | Se reconocen el ordinal, la falta de punto y los artículos con letra; se admite un salto de hasta 3 números |
| Notas de una ley que solo comentan algunos artículos ("NOTA artículo 6º", "NOTA artículos 2º y 3º") | Se dividen por nota; basta con que los números vayan en orden |
| Varias normas en un mismo PDF, cada una numerada desde 1 (Ley 26.522 y sus decretos; Ley 11.723 y su decreto; Disposición 2/2023 y su anexo) | La ficha del catálogo indica dónde empieza cada parte ("partes"); cada una se fragmenta por separado y su nombre entra en la cita. El decreto que solo promulga la ley se omite |
| Líneas del índice ("1. INTRODUCCIÓN.......2") | Se descartan; un título con puntos suspensivos ("¿Y ahora qué...?") no cuenta como índice |
| Informe con infografías, cifras y menús repetidos (ADEPA 2026) | Su numeración no es estructura: la ficha indica sus secciones (qué cambió, hallazgos 01 a 05, nuevo escenario, situación en Argentina, desafíos, conclusiones, anexos) y cada una se divide en ventanas de 150 palabras |
| Letra capital separada del párrafo (Guía ADEPA: "ransparentar..." y una "T" suelta, a veces junto al número siguiente, "P 03") y la introducción impresa dos veces | Con "capitular": true la letra vuelve a su palabra; la copia de la introducción se omite |
| Números solos arriba de la página ("02", "05") | Un número con cero inicial no es número de página: numera un principio o un hallazgo |

### 2.3 Fragmentación

Cada fragmento es **una unidad normativa completa**, con una etiqueta que el
modelo copia como cita y el usuario puede buscar en el original:

| Documento | Unidad | Etiqueta de ejemplo |
|---|---|---|
| FIP | Artículo numerado (1 a 16) y preámbulo | `FIP, art. 5` |
| SPJ | Pauta (viñeta ►) dentro de cada uno de los cuatro principios, más la introducción de cada principio y el preámbulo. Los principios se traducen al español | `SPJ, Minimizar el daño, pauta 6` |
| UNESCO | Párrafo numerado (1 a 141), anotado con su sección o ámbito de actuación; el preámbulo en ventanas de 150 palabras | `UNESCO, párr. 115` |
| Guías por secciones (MinTIC, anexo de la Disp. 2/2023) | Sección numerada ("2.1.", "3.2.1."; un primer nivel "1. Título" solo si está en mayúsculas o sigue la numeración de las secciones y no la de una lista que se está enumerando; los títulos pueden empezar con "¿"), glosario y anexos. El anexo antepone su nombre a sus secciones, que vuelven a empezar en 1. Se descartan el índice, las siglas y la bibliografía | `MinTIC, secc. 3.2.1` |
| Otros (FENAJ, LGPD, Ley 1581 y las leyes argentinas) | "Artículo N" / "Art. N" / "Art. Nº" / "Art. N-A" / "Artículo N bis" (Constitución, art. 14 bis; Ley 11.723, arts. 34, 55 y 72 bis); si no hay, secciones de guía; si no hay, numerales "N."; si tampoco, ventanas de 150 palabras con 30 de solape. Un artículo de más de 260 palabras se divide en trozos de 220 | `LOC, art. 22` |
| Documentos con varias partes (Ley 26.522, Ley 11.723, Constitución, Disp. 2/2023, Res. 161/2023) | Cada parte con la misma regla; su nombre va en la cita | `Ley 26.522, notas, art. 32`, `Constitución Argentina, disposiciones transitorias, parte 2` |
| Pautas de medios (Chequeado, Todo Jujuy) e informe de ADEPA (ADEPA 2026) | Ventanas de 150 palabras con 30 de solape (no tienen artículos ni secciones numeradas); en el informe, dentro de cada sección | `Chequeado, parte 8`, `ADEPA 2026, hallazgo 04 (1)` |
| Guía ADEPA | Un fragmento por principio (01 a 08) | `Guía ADEPA, principio 04` |

Por qué así y no en ventanas fijas: una ventana corta un principio a la mitad
y mezcla dos artículos, lo que empeora la búsqueda y no da una referencia que
citar. Con la unidad normativa, "cita = fragmento recuperado" y la
verificación de citas puede ser exacta.

Tamaño resultante (palabras por fragmento): FIP 47 de media (16 a 158), SPJ 22
(4 a 71), UNESCO 117 (21 a 691), FENAJ 9 a 234, LGPD 7 a 248, Ley 1581 11 a
225, MinTIC 12 a 225; las leyes argentinas 9 a 259 y los documentos en
ventanas (ADEPA, Chequeado, Todo Jujuy) hasta 150. En la LGPD
faltan los artículos vetados (28 y 55 a 59) y el 55-B, revocado: no tienen texto.

### 2.4 Página de origen

Cada fragmento guarda la página donde empieza: se busca su comienzo en el texto
"compacto" (sin espacios, guiones ni mayúsculas) de cada página; si no aparece,
se prueba con otro trozo y, como último recurso, hereda la página del anterior.
Los 1.807 fragmentos tienen página asignada. Con ella el enlace de cada cita abre
el PDF en la página correcta y resalta el texto.

### 2.5 Embeddings e índice

- Modelo: `paraphrase-multilingual-MiniLM-L12-v2` (unos 50 idiomas, ~220 MB),
  que corre **dentro de la propia app** con `fastembed` (ONNX, sin PyTorch),
  en la PC y en Streamlit Cloud. Hasta el 15 de diciembre de 2026 se usaba
  `gemini-embedding-001` por API; se cambió porque su capa gratuita admite
  unos 1.000 textos al día: no alcanzaba para los 1.307 fragmentos nuevos del
  corpus argentino y, una vez agotada, tampoco se podían convertir las
  consultas, así que la app dejaba de buscar. El modelo local no tiene cuota
  ni necesita clave. Gemini sigue disponible
  (`ETHICAI_MODELO_EMBEDDINGS=gemini-embedding-001`; cambiarlo obliga a
  recalcular todo el índice).
- Texto que se vectoriza: `documento. apartado. texto`, para que el vector
  incluya de qué norma se trata. El modelo local lee como máximo ~90 palabras,
  así que cada fragmento se divide en trozos de 60 palabras con un vector cada
  uno (4.384 vectores para 1.807 fragmentos), y **el fragmento puntúa con su
  trozo más parecido** a la consulta.
- **Apartados nombrados.** El clasificador conoce un mapa breve del corpus
  (qué artículo o principio trata cada tema: Constitución art. 14 y censura
  previa, art. 43 y hábeas data, Guía ADEPA principio 04 y sesgos...) y lo
  agrega a la consulta reformulada ("...; Constitución Argentina artículo 14").
  Un apartado nombrado así pasa delante en la búsqueda. Con las 32 preguntas
  del docente (casos aplicados, sin nombres de normas), el apartado que él
  indica quedó entre los 4 fragmentos recuperados en **22 de 26** preguntas
  con fuente esperada; sin el mapa, en 1 de 26.
- **Temas** (desde el 25/12/2026). El mapa detallaba las normas argentinas y
  resumía las demás en una línea, así que el clasificador nombraba casi
  siempre normas argentinas: ante un viaje pagado a un periodista, la app
  decía que ningún código lo trataba, aunque la SPJ pide rechazarlo (Actuar con
  independencia, pauta 2). Ahora el clasificador elige uno o dos temas de una
  lista (`TEMAS` en `prompts.py`: regalos, víctimas y menores, fuentes,
  derechos de autor...) y el código agrega las normas de cada tema, de varios
  documentos. Nombra apartados por su cuenta solo si la consulta menciona un
  documento o un país, o pide comparar. En los temas de datos personales, cada
  país nombrado aporta su ley. **Al agregar un documento hay que sumarlo al
  mapa y a los temas que trate**; una prueba automática comprueba que cada
  norma nombrada existe en el índice. El clasificador elige sobre todo por el
  **nombre** del tema: al cambiar uno hay que repetir todas las preguntas de
  ese tema, no solo la que fallaba (E31 del informe de pruebas).
- **Búsqueda híbrida.** El modelo local es más pequeño que el de Gemini y
  confunde más; por eso su orden se combina (fusión de rangos, RRF) con una
  búsqueda por palabras (BM25) y con un empujón a los documentos que la
  consulta nombra ("Chequeado", "la Ley 25.326", "ADEPA"). En 24 consultas de
  control con el documento esperado conocido, el documento correcto quedó
  entre los 4 primeros en 17 con el vector solo (promedio de trozos), 19 solo
  con palabras y **23 con la búsqueda híbrida por trozos**. La que falla
  ("un colega publicó fotos de un menor accidentado...") recupera leyes en
  lugar de los códigos; en la app la consulta llega reformulada por el
  clasificador, lo que ayuda.
- Índice: matriz NumPy normalizada; se devuelven 6 fragmentos (4 hasta el
  25/12/2026). Umbral de
  respaldo: 0,35 con el modelo local (0,60 con Gemini). En la batería, las
  consultas del dominio obtuvieron 0,38 a 0,86 y las de fuera de dominio 0,18
  a 0,46 (estas las descarta antes el clasificador).
- Diversidad: un documento aporta como máximo 2 de los 6 fragmentos mientras
  haya fragmentos de otros documentos a menos de 0,08 del mejor. Con 39 pautas
  breves, la SPJ tendía a ocupar todos los puestos aunque la FIP o la UNESCO
  trataran lo mismo; si ningún otro documento está cerca, se completa con los
  más similares.
- Persistencia: `data/indice/fragmentos.json` (texto y metadatos) y
  `data/indice/vectores.npy`, incluidos en el repositorio.
- Huella: hash SHA-256 de los PDF y del catálogo. Si cambia, el índice se
  rehace al arrancar, **reutilizando los vectores de los fragmentos que no
  cambiaron**; solo se calculan los nuevos. Con Gemini, el avance se guarda
  cada 50 textos: si se agota la cuota a mitad, la app sigue con el índice
  anterior y la próxima vez continúa donde quedó.

### 2.6 Consulta reformulada

El usuario no escribe como un código deontológico. Antes de buscar, el
clasificador reformula la consulta en términos de búsqueda (por ejemplo, "¿y si
es menor?" dentro de un caso de fotos se convierte en una consulta sobre la
protección de menores en imágenes), lo que mejora la recuperación de
paráfrasis y seguimientos.

## 3. Control de calidad del corpus

- Pruebas automáticas de la ingesta (`tests/test_ethicai.py`): secuencia de
  numerales, negrita doble, número de fragmentos de la FIP, la SPJ y la UNESCO,
  páginas asignadas, documento nuevo con artículos y ficha, formato brasileño
  de artículos, encabezados repetidos (también con el número de página dentro)
  y guías por secciones.
- Visor: se midió en los 20 documentos si el texto de cada fragmento se
  encuentra tal cual en el PDF (para el resaltado). Se resaltan 1.789 de los
  1.807 (99 %), siempre en su página. Los 18 restantes se abren en su página sin
  resaltar; 8 son de la guía de ADEPA, donde la letra capital queda separada del
  resto de la palabra.

## 4. Tablas

Ninguno de los documentos actuales contiene tablas. `pypdf` extrae las
tablas como texto corrido, sin estructura de filas y columnas. Si un documento
nuevo trae tablas con contenido normativo, hay que revisarlas con
`python -m ethicai.ingesta` y, si se desordenan, transcribirlas o extraerlas con
una herramienta de tablas (ver plan de evolución).

## 5. Limitaciones

- Algunos párrafos largos de la UNESCO (hasta 691 palabras) quedan en un solo
  fragmento; el divisor genérico los partiría, el específico de la UNESCO no.
- Los PDF escaneados (imagen sin texto) no se pueden procesar sin OCR.
- La sigla de cada documento se usa en las citas; dos documentos no deben
  compartir sigla.

## 6. Cómo agregar un documento

1. Copiar el PDF en `data/fuentes/`.
2. Añadir su ficha en `data/fuentes/catalogo.json` con el nombre exacto del
   archivo como clave:
   ```json
   "Ley-Organica-Comunicacion-EC.pdf": {
     "sigla": "LOC",
     "nombre": "Ley Orgánica de Comunicación",
     "organismo": "Asamblea Nacional del Ecuador",
     "ambito": "Ecuador",
     "tipo": "Ley",
     "anio": 2019,
     "idioma": "es",
     "url": "https://..."
   }
   ```
3. Actualizar `ETHICAI_FECHA_CORPUS`.
4. Revisar la fragmentación con `python -m ethicai.ingesta` y abrir la app: el
   índice se rehace solo y calcula únicamente los embeddings nuevos.
5. Ejecutar `python -m pytest` y la batería (`python -m pruebas.evaluar`).
