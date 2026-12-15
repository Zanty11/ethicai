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
| LGPD | Ley General de Protección de Datos Personales (Ley 13.709) | República Federativa de Brasil (traducción oficial de la ANPD) | Brasil | Ley | 2018 | es | 38 | 106 |
| Ley 1581 | Ley Estatutaria de Protección de Datos Personales | Congreso de la República de Colombia | Colombia | Ley | 2012 | es | 9 | 39 |
| MinTIC | Guía Ética para el Uso de Sistemas de IA en Entidades Públicas | Presidencia de la República y Ministerio TIC | Colombia | Guía de ética de la IA | 2025 | es | 62 | 130 |
| | **Total** | | | | | | **162** | **508** |

Cobertura: **3 de los 13 documentos** del reto, más documentos nacionales de
Brasil (un código deontológico y una ley) y de Colombia (una ley y una guía de
ética de la IA). Los demás se pueden
incorporar sin cambiar el código (sección 6).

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
| Encabezados y pies que se repiten en cada página ("LEY Nº 13.709…" en la LGPD, "Ley 1581 de 2012 5 EVA - Gestor Normativo" en la Ley 1581) | Se quitan las líneas de los bordes de la página que, sin contar sus cifras, aparecen en al menos la mitad de las páginas, y los números sueltos en esos bordes |
| Formatos de artículo de otros países ("Art. 1º", "Art 9º" sin punto, "Art. 55-A" de una reforma, artículos vetados que dejan huecos) | Se reconocen el ordinal, la falta de punto y los artículos con letra; se admite un salto de hasta 3 números |

### 2.3 Fragmentación

Cada fragmento es **una unidad normativa completa**, con una etiqueta que el
modelo copia como cita y el usuario puede buscar en el original:

| Documento | Unidad | Etiqueta de ejemplo |
|---|---|---|
| FIP | Artículo numerado (1 a 16) y preámbulo | `FIP, art. 5` |
| SPJ | Pauta (viñeta ►) dentro de cada uno de los cuatro principios, más la introducción de cada principio y el preámbulo. Los principios se traducen al español | `SPJ, Minimizar el daño, pauta 6` |
| UNESCO | Párrafo numerado (1 a 141), anotado con su sección o ámbito de actuación; el preámbulo en ventanas de 150 palabras | `UNESCO, párr. 115` |
| Guías por secciones (MinTIC) | Sección numerada ("2.1.", "3.2.1."; un primer nivel "1. TÍTULO" solo si está en mayúsculas, para no confundirlo con una lista), glosario y anexos. El anexo antepone su nombre a sus secciones, que vuelven a empezar en 1. Se descartan el índice, las siglas y la bibliografía | `MinTIC, secc. 3.2.1` |
| Otros (documentos nuevos: FENAJ, LGPD, Ley 1581) | "Artículo N" / "Art. N" / "Art. Nº" / "Art. N-A"; si no hay, secciones de guía; si no hay, numerales "N."; si tampoco, ventanas de 150 palabras con 30 de solape. Un artículo de más de 260 palabras se divide en trozos de 220 | `LOC, art. 22` |

Por qué así y no en ventanas fijas: una ventana corta un principio a la mitad
y mezcla dos artículos, lo que empeora la búsqueda y no da una referencia que
citar. Con la unidad normativa, "cita = fragmento recuperado" y la
verificación de citas puede ser exacta.

Tamaño resultante (palabras por fragmento): FIP 47 de media (16 a 158), SPJ 22
(4 a 71), UNESCO 117 (21 a 691), FENAJ 9 a 234, LGPD 7 a 248, Ley 1581 11 a
225, MinTIC 11 a 225. En la LGPD
faltan los artículos vetados (28 y 55 a 59) y el 55-B, revocado: no tienen texto.

### 2.4 Página de origen

Cada fragmento guarda la página donde empieza: se busca su comienzo en el texto
"compacto" (sin espacios, guiones ni mayúsculas) de cada página; si no aparece,
se prueba con otro trozo y, como último recurso, hereda la página del anterior.
Los 508 fragmentos tienen página asignada. Con ella el enlace de cada cita abre
el PDF en la página correcta y resalta el texto.

### 2.5 Embeddings e índice

- Modelo: `gemini-embedding-001`, multilingüe (el corpus mezcla español e
  inglés y las consultas pueden llegar en tres idiomas).
- Texto que se vectoriza: `documento. apartado. texto`, para que el vector
  incluya de qué norma se trata.
- Tipos de tarea distintos para documentos (`RETRIEVAL_DOCUMENT`) y consultas
  (`RETRIEVAL_QUERY`).
- Índice: matriz NumPy normalizada; búsqueda por similitud de coseno de los 4
  fragmentos más cercanos. Umbral de respaldo: 0,60.
- Diversidad: un documento aporta como máximo 2 de los 4 fragmentos mientras
  haya fragmentos de otros documentos a menos de 0,08 del mejor. Con 39 pautas
  breves, la SPJ tendía a ocupar los 4 puestos aunque la FIP o la UNESCO
  trataran lo mismo; si ningún otro documento está cerca, se completa con los
  más similares.
- Persistencia: `data/indice/fragmentos.json` (texto y metadatos) y
  `data/indice/vectores.npy`, incluidos en el repositorio.
- Huella: hash SHA-256 de los PDF y del catálogo. Si cambia, el índice se
  rehace al arrancar, **reutilizando los vectores de los fragmentos que no
  cambiaron**; solo se piden a la API los nuevos.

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
- Visor: se midió si el texto de cada fragmento se encuentra tal cual en el PDF
  (para el resaltado). Con el texto completo o sus primeras 12 palabras se
  encuentran 212 de los 214 de la FIP, la SPJ y la UNESCO; los dos restantes (preámbulos) se abren en su página
  sin resaltar.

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
