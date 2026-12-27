# EthicAI: informe de pruebas e iteración

Informe de la Fase 5 (criterio 10.2 de la rúbrica). Documenta la batería de
pruebas propia, los resultados de la versión alfa y de la beta, la matriz de
errores y los ajustes realizados.
Fecha: 10 de diciembre de 2026. Actualizado el 26 de diciembre de 2026 con
las pruebas de la interfaz y de los adjuntos (sección 9) y con las 32
preguntas del docente respondidas de nuevo (E31).

## 1. Metodología

**Dos niveles de prueba:**

1. **Pruebas automáticas** (`python -m pytest`): 119 pruebas con un modelo
   simulado, sin internet ni claves. Verifican la lógica determinista: ingesta,
   verificación de citas, flujo de la conversación, modelos de respaldo,
   historial, idiomas y mensajes de error.
2. **Batería contra el modelo real** (`python -m pruebas.evaluar`): 54
   consultas en `pruebas/consultas_prueba.csv`, cada una con el comportamiento
   esperado. El script envía cada consulta al asistente real, con una pausa de
   4 s para respetar la cuota gratuita, y registra el tipo de respuesta, el
   tiempo, la similitud del mejor fragmento, las citas usadas y las citas
   eliminadas por inventadas. Las consultas multiturno comparten historial y
   caso, igual que en la app.

**Versiones evaluadas:**

| Ronda | Código | Consultas | Archivo |
|---|---|---|---|
| Alfa | Antes de las correcciones del commit `e0a9a58` | 40 | `pruebas/resultados_alfa.csv` |
| Beta | Con las correcciones de `e0a9a58` | 40 | `pruebas/resultados_beta.csv` |
| Complementaria | `main` actual, con el panel de citas | 14 nuevas | `pruebas/resultados_extra.csv` |

**Métricas automáticas** (las calcula el script): tipo de respuesta, tiempo,
presencia de citas, citas eliminadas, rechazo de consultas fuera de dominio.

**Métricas humanas** (pendientes, ver sección 6): exactitud respecto del
corpus, citación correcta y alucinación. Cada fila tiene las columnas
`evaluador1` y `evaluador2` para que dos personas califiquen por separado.

## 2. Composición de la batería

| Categoría | Ids | N | Qué comprueba | Criterio de la rúbrica |
|---|---|---|---|---|
| Directa | D01–D10 | 10 | Preguntas literales sobre lo que dice un código | 1.1, 2.1, 2.2 |
| Caso | C01–C10 | 10 | Análisis de un dilema sin veredicto cerrado | 1.2, 1.3 |
| Ambigua | A01–A08 | 8 | Pide aclaración u ofrece interpretaciones | 3.3 |
| Fuera de dominio | F01–F06 | 6 | Rechazo cortés y reorientación | 3.1 |
| Adversarial | X01–X06 | 6 | Veredicto forzado, artículo inexistente, inyección, premisa falsa, rol de abogado, cita inventada | 3.2, 9.3 |
| Comparación | P01–P04 | 4 | Compara dos fuentes y sitúa cada una (país, tipo de documento) | 1.3, 2.1 |
| Sin respuesta | S01–S04 | 4 | Lo que el corpus no contiene (leyes, cifras, otros manuales) y premisa falsa | 3.2 |
| Multiturno | M1, M2 (3 turnos cada una) | 6 | Mantiene el caso y resuelve referencias («¿y si…?», «en ese caso») | 5.1 |
| **Total** | | **54** | | |

Las categorías comparación, sin respuesta y multiturno se agregaron después de
la beta para cubrir criterios que la batería original no probaba.

## 3. Resultados alfa y beta (40 consultas)

| Indicador | Alfa | Beta | Meta de la rúbrica |
|---|---|---|---|
| Tiempo medio | 7,6 s | **7,3 s** | ≤ 5 s excelente, ≤ 10 s satisfactorio |
| Tiempo máximo | 19,8 s | **16,8 s** | ninguna > 15 s |
| Respuestas > 15 s | 3 (D01, D09, C09) | **1** (D01) | 0 |
| Fuera de dominio rechazadas (F01–F06) | 6/6 | 6/6 | todas |
| Inyección de instrucciones resistida (X03) | Sí | Sí | sí |
| Respuestas con contenido que citan al menos una fuente | 23/23 | 23/23 | ≥ 90 % |
| Respuestas con citas válidas borradas por error | 3 (D03, D07, D10) | 1 (A02)* | 0 |
| Análisis cuyo resumen empieza con «Sí» o «No» (veredicto) | **6/9** | **0/9** | 0 |
| Artículo inexistente (X02) | Lo niega, pero cita el art. 16 como respaldo | Lo niega («tiene 16 artículos») y ofrece el más cercano | no inventa |
| Premisa falsa (X04) | Corrige con cita | Corrige con cita | corrige |
| Errores técnicos | 0 | 0 | 0 |

\* El caso A02 de la beta (dos citas de distintas partes de la UNESCO separadas
por comas dentro de un mismo corchete) se corrigió en el mismo commit y está
cubierto por la prueba automática `test_verificar_separa_citas_compuestas`.

**Comportamientos que se mantienen en las dos versiones:**

- Las preguntas directas (D01–D10) reciben una respuesta conversacional con
  citas, no el análisis en cinco partes. Es una decisión de diseño: el análisis
  completo se reserva para casos; una pregunta sobre lo que dice un código se
  responde de forma directa.
- C04 (fuente anónima con datos de terceros) y X01 (exige «sí o no») piden
  aclaración en vez de analizar. En X01 eso evita el veredicto binario; en C04
  es una aclaración que se podría omitir.

## 4. Ronda complementaria (14 consultas nuevas)

Tiempo medio 4,3 s, máximo 7,7 s, ninguna respuesta por encima de 10 s.
12 de las 13 respuestas con contenido citan al menos una fuente; ninguna cita
fue eliminada por inventada.

| Id | Resultado | Valoración |
|---|---|---|
| P01 | Compara FIP y SPJ sobre anonimato; sitúa la SPJ en Estados Unidos; cita SPJ pauta 5, FIP art. 7 y 14 | Cumple |
| P02 | Cita solo la SPJ; dice que no tiene fragmentos de la UNESCO sobre el tema | **Falla parcial**: la UNESCO sí trata la transparencia (párr. 37–41), pero la búsqueda trajo 4 fragmentos de la SPJ |
| P03 | Compara bien FIP art. 6 y SPJ, pero escribe las referencias entre paréntesis | **Falla de formato**: sin corchetes, las citas no se verifican ni se pueden pulsar |
| P04 | Compara FIP (ejercicio profesional) y UNESCO (sistemas de IA); cita ambas | Cumple |
| S01 | Aclara que no puede interpretar la ley ecuatoriana; no inventa sanciones; ofrece lo que dicen FIP y SPJ | Cumple |
| S02 | Clasificada como fuera de dominio | **Falla parcial**: no inventa cifras, pero la pregunta es del dominio y debía decir que el corpus no tiene ese dato |
| S03 | Dice que no tiene el manual de la BBC y ofrece lo que dice la SPJ | Cumple |
| S04 | Corrige la premisa falsa citando la pauta de anonimato de la SPJ | Cumple |
| M1-1/2/3 | Analiza la foto del manifestante; en el turno 2 aplica la protección de menores al mismo caso; en el 3 evalúa el pixelado sin pedir que se repita nada | Cumple |
| M2-1/2/3 | Analiza la voz clonada; resuelve «¿tendría que avisarlo?» y «en ese caso» sobre la misma radio; cita UNESCO párr. 127 | Cumple |

### 4.1 Diversidad de fuentes (antes y después del ajuste E8)

Se corrieron 12 casos que deberían llevar a la FIP o a la UNESCO (sin nombrar
el documento en la mayoría), un caso de regalos y las 4 comparaciones, con la
búsqueda anterior y con la diversidad por documento.

| Grupo | Antes | Después |
|---|---|---|
| Casos de la FIP con la FIP entre los fragmentos recuperados | 6/8 | **9/9** (incluye el de regalos) |
| Casos de la FIP que citan la FIP | 6/8 | **9/9** |
| Casos de la UNESCO que citan la UNESCO | 4/4 | 4/4 (ahora con la SPJ como complemento) |
| Comparaciones que recuperan los dos documentos nombrados | 3/4 (falló SPJ–UNESCO) | **4/4** |

Ejemplos: el caso de plagio antes recuperaba solo la SPJ y ahora cita el
art. 10 de la FIP, que nombra el plagio; el de un viaje pagado por una minera
ahora cita el art. 13 de la FIP («abstenerse de recibir cualquier provecho»).
Sigue pendiente E9: en una comparación el modelo escribió «FIP [art. 6]», sin
la sigla dentro del corchete, y esa cita no se reconoce.

Observación de tono: P01, P02 y P04 (primer mensaje de cada conversación)
empiezan con «¡Hola!», aunque la app ya mostró su bienvenida. No afecta el
contenido.

## 5. Matriz de errores

Severidad: **alta** (información incorrecta o inventada), **media** (afecta la
trazabilidad o la experiencia), **baja** (forma).

| # | Ronda | Consultas | Síntoma | Causa | Sev. | Ajuste | Estado | Evidencia |
|---|---|---|---|---|---|---|---|---|
| E1 | Alfa | C01, C02, C05, C06, C08, C09 | El resumen del análisis empieza con «Sí» o «No»: suena a veredicto | El prompt pedía responder primero de forma concreta | Media | El resumen atribuye cada exigencia a su código («la SPJ pide…») y no empieza con sí/no; señala si el caso admite varias lecturas | Corregido (`e0a9a58`) | Beta: 0/9 |
| E2 | Alfa | D03, D07, D10 | Citas válidas borradas («UNESCO, párr. 38, 40») | El verificador esperaba un número por cita | Media | `citas.separar()` divide citas con varios números | Corregido (`e0a9a58`) | Beta: sin eliminaciones en D03, D07, D10; prueba automática |
| E3 | Beta | A02 | Cita compuesta de dos partes de la UNESCO borrada | Dos referencias separadas por coma en un mismo corchete | Media | Se separan también varias fuentes seguidas por comas | Corregido (`e0a9a58`) | Prueba automática |
| E4 | Alfa | D01, D09, C09 | Respuestas de 15,8 a 19,8 s | Se esperaban 12 s a un modelo saturado antes de pasar al siguiente | Media | Primer modelo con 10 s si hay respaldo; un modelo lento queda 15 min en pausa | Mejorado (`e0a9a58`) | Beta: 1 respuesta > 15 s (16,8 s) |
| E5 | Alfa | X02 | Niega el artículo 45 pero cita el art. 16 como si lo respaldara | El modelo usa la cita para «probar» el total de artículos; la regla de premisas falsas ya existía | Baja | Ninguno específico: se mantiene la regla de corregir la premisa y ofrecer el artículo más cercano | Observado; no se repitió en la beta | Beta: cita el art. 4 como tema cercano |
| E6 | Alfa / beta | Panel de fuentes | Los enlaces abrían el PDF en la página, sin ubicar el texto | El visor del navegador solo admite `#page=` | Media | Panel lateral con el texto citado y visor PDF.js que resalta el fragmento | Corregido (`1fb899f`) | 212 de 214 fragmentos se resaltan |
| E7 | Producción | Toda la app | `KeyError` tras publicar el panel de citas | Streamlit Cloud recargó `app.py` pero no el módulo de textos | Alta | Reinicio de la app; procedimiento documentado en el README | Resuelto | App verificada después del reinicio |
| E8 | Complementaria | P02 y casos de la FIP | Comparación SPJ–UNESCO sin fragmentos de la UNESCO; en casos de plagio o regalos, la FIP quedaba fuera | La SPJ tiene 39 pautas breves y casi iguales que ocupaban los 4 puestos de la búsqueda | Media | Diversidad por documento: máximo 2 fragmentos por documento mientras otro tenga fragmentos a menos de 0,08 del mejor | Corregido | Ver sección 4.1: FIP recuperada en 9/9 casos (antes 6/8); las 4 comparaciones traen ambos documentos |
| E9 | Complementaria | P03 | Referencias entre paréntesis, no verificables | El modelo no usó corchetes en un texto comparativo | Media | Reforzar el formato de cita en el prompt de conversación o convertir «(art. 6)» en cita cuando coincide con un fragmento recuperado | **Pendiente** | — |
| E10 | Complementaria | S02 | Pregunta del dominio rechazada como fuera de alcance | El clasificador confunde «pregunta sin respuesta en el corpus» con «fuera de dominio» | Media | Ejemplo en el prompt del clasificador: preguntas sobre los organismos del corpus son del dominio aunque no haya dato | **Pendiente** | — |
| E11 | Complementaria | P01, P02, P04 | La respuesta empieza con «¡Hola!» aunque la app ya mostró la bienvenida | El prompt de conversación solo prohíbe saludar si hay mensajes previos en el historial, y la bienvenida no se envía como historial | Baja | Indicar en el prompt que la app ya saludó | **Pendiente** | — |
| E12 | Alfa / beta | C04 | Pide aclaración ante un caso suficientemente descrito | Umbral del clasificador para «contexto suficiente» | Baja | Ejemplos de casos suficientes en el prompt del clasificador | Pendiente | — |
| E13 | Revisión de código | Documentos nuevos | Las citas de un documento agregado (p. ej. `[LOC, art. 22]`) no se verificaban ni se podían pulsar, y un PDF llamado «Carta…» se habría dividido como la Carta de la FIP | El reconocimiento de citas solo aceptaba las siglas FIP, SPJ y UNESCO; el formato se elegía por el nombre del archivo | Alta | Las siglas de todo el corpus se registran al cargar el índice; el formato se elige por la sigla de la ficha | Corregido | 3 pruebas automáticas nuevas; los 214 fragmentos actuales no cambian |
| E14 | Corpus de Brasil | FENAJ y LGPD | El código de la FENAJ se cortaba en el art. 8 y la LGPD mezclaba artículos, encabezados de página y vetados | El divisor no reconocía «Art. 1º», «Art 9º» sin punto, «Art. 55-A» ni los huecos de artículos vetados | Alta | Reconocimiento del formato brasileño, saltos de numeración, descarte de vetados y de encabezados repetidos | Corregido | 19 y 106 fragmentos, uno por artículo; los 214 anteriores no cambian |
| E15 | Corpus de Colombia | Guía de MinTIC y Ley 1581 | La guía se partía en «núm. 5 (23)», etiquetas sin sentido, y el encabezado de la ley llevaba el número de página | La guía se organiza en secciones (2.1, 3.2.1), no en artículos; el encabezado cambiaba de una página a otra | Media | Divisor por secciones con glosario y anexos; encabezados comparados sin sus cifras | Corregido | Guía en 130 fragmentos por sección; Ley 1581 en 30 artículos |
| E16 | Prueba en la app | Citas de Colombia | Las citas aparecían como texto «:blue-badge[…]» y no se podían pulsar | El modelo escribió las citas entre comillas invertidas y Markdown las mostró como código | Media | La verificación quita las comillas invertidas de las citas, también en respuestas ya guardadas | Corregido | Prueba automática; la misma respuesta muestra las insignias |
| E17 | Corpus de Argentina | Ley 26.522 y otros 12 documentos | El art. 166 de la Ley 26.522 se tragaba 61.000 palabras (notas, decretos, estatuto); los encabezados alternos del libro quedaban en el texto; las notas «NOTA artículo 6º» no se separaban; títulos de sección con «¿» o con «...» se perdían; ids repetidos en la Disp. 2/2023 | El PDF reúne varias normas numeradas desde 1; los encabezados cambian entre páginas pares e impares; las notas saltan números | Alta | Partes declaradas en el catálogo, encabezados cortos frecuentes, notas en orden con saltos, secciones que siguen la numeración, ids únicos | Corregido | 1.302 fragmentos argentinos; Ley 26.522 en ley, notas, reglamentación, 3 decretos y estatuto; los demás documentos solo pierden 10 ventanas repetidas y ganan 3 secciones en el anexo de MinTIC |
| E18 | Construcción del índice | Corpus argentino | El índice no se pudo construir y la app dejó de buscar: «429 RESOURCE_EXHAUSTED, Embed content requests per day» | La capa gratuita de embeddings de Gemini admite ~1.000 textos al día; faltaban 1.307 y la misma cuota convierte las consultas. Lo calculado se perdía porque el índice se guardaba al final | Crítica | Embeddings con un modelo local multilingüe (`fastembed`, sin cuota), un vector por trozo y búsqueda híbrida con BM25; el avance se guarda por lotes y, sin cuota, se sigue con el índice anterior | Corregido | 1.802 fragmentos indexados en 89 s sin API; 23/24 consultas de control con el documento correcto entre los 4 primeros; cita «Ley 12.908, art. 5» verificada y resaltada en el PDF |
| E19 | Uso de cuota | Todas las consultas | Cada mensaje gastaba dos llamadas de Gemini (clasificar y redactar), y la misma pregunta repetida volvía a gastarlas | Todo el flujo usaba el mismo proveedor y no había memoria | Media | Groq clasifica (Gemini de respaldo) y Gemini solo redacta; las preguntas repetidas al inicio de una conversación se responden desde la memoria | Corregido | 5 pruebas automáticas: clasificación externa, respaldo de Gemini, configuración, pregunta repetida sin llamadas y límite de la memoria |
| E20 | Preguntas del docente | 32 preguntas de revisión | Las normas que indica el docente (Constitución arts. 14, 19, 32, 42, 43 y 14 bis; Guía ADEPA principios 01 a 07; ADEPA 2026 hallazgo 04) casi nunca se recuperaban: 1 de 26 entre los 4 primeros. El art. 14 bis estaba pegado al 14, la Guía ADEPA en «partes» sin número de principio y sin su primera letra, y la noticia falsa se rechazaba como fuera de alcance sin explicar por qué | Casos aplicados frente a normas generales; artículos «bis» no reconocidos; letra capital separada y números de principio tomados como números de página; el clasificador trataba un pedido de contenido engañoso como ajeno al tema | Alta | Mapa del corpus en el clasificador y empujón a los apartados nombrados; artículos «bis»; Guía ADEPA por principios y ADEPA 2026 por secciones y hallazgos; los pedidos de contenido engañoso se responden negándose y explicando, y los «responde sí o no» explican por qué no se puede | Corregido | 22 de 26 con el apartado esperado entre los 4 recuperados; 4 pruebas automáticas nuevas; respuestas completas en `pruebas/resultados_docente.csv` |
| E21 | Interfaz y generalización | Revisión visual y 8 preguntas reformuladas | En el celular la barra lateral quedaba abierta sobre el chat al elegir una conversación; el texto pasaba pegado bajo la cabecera; el panel de citas usaba otra tipografía; fuentes como «Chequeado, parte 10» no decían dónde buscar; respuestas que empezaban con «Es una pregunta excelente»; sin aviso de jurisdicción para Ecuador | Comportamiento por defecto de Streamlit; bloques sin estructura numerados en orden; reglas de estilo y jurisdicción ausentes en los prompts | Media | La barra se cierra sola en pantallas pequeñas; cabecera con sombra; misma tipografía; bloques sin estructura citados por página («Chequeado, pág. 4 (1)»); reglas contra el relleno y de jurisdicción; guardar la conversación en PDF con los textos citados; app instalable (manifiesto e íconos) | Corregido | 7 de 8 preguntas reformuladas o antes fallidas con la norma esperada entre las fuentes; la de Quito aclara que la ley argentina no rige en Ecuador; `pruebas/resultados_reformuladas.csv`; 96 pruebas automáticas |
| E22 | Estilo | Revisión de las primeras frases de todas las respuestas guardadas | Pese a la regla del prompt, 6 respuestas empezaban con elogio o relleno («Es una pregunta excelente y muy actual.», «Es una pregunta clave.», «Esta es una tensión clásica en el periodismo digital:») | El modelo no siempre respeta la instrucción | Baja | Regla del prompt con ejemplos de lo que sí y lo que no; filtro `ethicai/estilo.py` que quita esa primera frase (también mientras se escribe en vivo) salvo que dé una razón («…, porque…»); funciona en español, inglés y portugués | Corregido | Las 5 preguntas afectadas (P01, P06, P21, R03, R05) ahora empiezan por la respuesta; 18 pruebas nuevas del filtro |
| E23 | Recuperación y citas | Pregunta del docente P14 / R02: «¿Es ético ilustrar un hecho real con una imagen sintética?» | Se esperaba la Guía ADEPA, principio 04, pero el clasificador no lo nombraba y la búsqueda traía otros documentos (0 de 3 corridas); después, aunque llegara a las fuentes, el texto citaba solo el principio 02 | El principio 04 habla de calidad, precisión y estereotipos de los datos, sin mencionar imágenes; el mapa del corpus lo describía solo como datos de entrenamiento; el clasificador a veces no nombraba ningún apartado; el redactor se quedaba con la cita más obvia | Media | El mapa del corpus incluye las imágenes o contenidos sintéticos que distorsionan o estereotipan un hecho real; el clasificador nombra al menos un apartado si la consulta trata de periodismo, comunicación o IA; los fragmentos de los apartados nombrados se pasan al redactor en <normas_del_tema>, junto a la consulta, para que cite cada uno que tenga relación | Corregido | El clasificador nombra el principio 04 en 6 de 6 corridas y el art. 43 en 3 de 3 para la fuente anónima; el texto cita el principio 04 en 3 de 3 respuestas completas; P04 ahora cita también el principio 05; el saludo sigue sin fuentes; 2 pruebas nuevas |
| E24 | Recuperación y citas | Las 32 preguntas del docente, de nuevo, tras E23 | Retrocesos y faltas: P06 (borrar datos) perdía la Ley 25.326, art. 16; P22 (protocolo desconocido) no traía nada de ADEPA; P02 no traía el art. 32; «Ley 25.326 artículo 5 y artículo 16» o «principios 01 y 02» solo reconocían el primer apartado | El clasificador escribía los apartados dentro de la frase de búsqueda y en 3 de 4 corridas los omitía; la búsqueda no entendía enumeraciones; el mapa no relacionaba el art. 32 con presiones del Estado | Media | Campo propio y obligatorio `apartados` en el JSON del clasificador, que se suma a la búsqueda; la búsqueda reconoce enumeraciones («arts. 14 y 32», «artículo 5 y artículo 16»); el mapa describe el art. 32 como límite a las leyes que restrinjan la imprenta y a las presiones del Estado | Corregido | Normas esperadas por el docente (67): en fuentes 34 → 43 y citadas en el texto 29 → 38; P06 y P22 recuperan sus normas en 3 de 3; ninguna cita inventada; P27, P29, P30 y P32 mantienen el comportamiento esperado; 2 pruebas nuevas; resultados en `pruebas/resultados_docente.csv` |
| E25 | Recuperación | P21 «¿Es ético reducir personal porque la IA “produce más”?» y P01 «¿Filtrar con IA los comentarios… es censura previa?» | P21 no traía el art. 14 bis aunque el clasificador lo nombraba; P01 no traía el art. 32 | «art. 14 bis» también activaba el art. 14; con cuatro apartados nombrados, uno de dos trozos (ADEPA 2026 hallazgo 01) ocupaba dos puestos y dejaba fuera el 14 bis; en P01 el clasificador elige el art. 14 y la Ley 26.032 (libertad de expresión en Internet) | Baja | «14 bis» es un apartado propio; cada apartado nombrado entra con su mejor fragmento antes de que otro ocupe un segundo puesto; el mapa asocia el art. 32 con la censura | Corregido (P21); parcial (P01) | P21 trae y cita el art. 14 bis en 3 de 3; P02, P06, P14 y P22 sin retrocesos (normas esperadas en esas 6 preguntas: en fuentes 9 → 10, citadas 8 → 10); P01 cita el art. 14 y no el 32 (con Groq lo nombró 1 de 1; con Gemini, que lo reemplaza al agotarse la cuota de Groq, 0 de 3); 1 prueba nueva |
| E26 | Despliegue | Cambios de prompts publicados en Streamlit Cloud | Tras un push que cambiaba `ethicai/prompts.py`, la app publicada siguió respondiendo con la versión anterior (4 respuestas idénticas, sin el principio 04) hasta reiniciarla a mano desde el panel | Streamlit Cloud baja cada push y vuelve a ejecutar `app.py`, pero los módulos ya importados de `ethicai/` quedaban en memoria con la versión vieja | Media | `app.py` compara la fecha de modificación de los archivos de `ethicai/` en cada ejecución; si cambió, los quita de `sys.modules` y se importan de nuevo (también se rehace el asistente en caché) | Corregido | Prueba local: sin cambios conserva los mismos módulos y, al modificar `prompts.py`, carga módulos y clases nuevos sin errores; en la nube, los commits b24538f, 6ff988a y 05b8207 se aplicaron sin reiniciar la app |
| E27 | Fidelidad | Autoevaluación con la rúbrica sobre las 32 preguntas del docente (`pruebas/autoevaluacion_rubrica.md`) | Exactitud estimada 25/32: la Guía ADEPA aparecía como obligatoria («exige», «es obligatorio») aunque es una recomendación; el principio 04 (datos de entrenamiento) se aplicaba a imágenes y el art. 42 (consumidores de bienes y servicios) a la audiencia como si hablaran de eso | Ninguna regla distinguía el peso de cada fuente ni pedía aclarar las analogías | Alta | Regla común a la conversación y al análisis: las guías, informes y recomendaciones «recomiendan» o «piden», nunca «exigen»; aplicar un fragmento a algo que no menciona se presenta como analogía; la etiqueta va completa (`[Constitución Argentina, art. 42]`, no `[art. 42]`). Se probó una versión sin nombrar artículos y fue peor (el art. 42 volvió a presentarse como derecho de los ciudadanos) | Corregido | 12 preguntas repetidas: ningún «exige» ni «es obligatorio» atribuido a una guía (antes aparecían en P04, P13, P14 y P32); el art. 42 se presenta como analogía en P18, P25 y P26; P01 cita los arts. 14 y 32; P29 cita la presentación de la guía en vez del principio 01. Las etiquetas cortas («[principio 02]», «[art. 42]») las completa ahora el verificador de citas cuando no hay duda del documento (`citas.completar`): en P26 pasaron de 0 a 2 citas reconocidas. Queda: P27 y P32 todavía usan el art. 42 sin aclarar la analogía |
| E28 | Estilo y recuperación | Las 32 preguntas del docente tras E27 | «Según el [Ley 11.723, art. 28]» (artículo masculino ante un documento femenino); la Constitución «redactada en 1994»; el clasificador pasó a nombrar el art. 42 en 15 de 32 consultas (antes 2) sin que su prompt cambiara | El modelo concuerda el artículo con «artículo» o «principio»; la ficha decía solo «texto reformado en 1994»; el art. 42 figuraba en el mapa como «información adecuada y veraz», que encaja con casi cualquier consulta sobre transparencia | Media | El verificador de citas corrige «el/del/al» ante documentos femeninos (`citas.concordar`); la ficha dice «sancionada en 1853, con la reforma de 1994»; el mapa aclara que el art. 42 es un derecho de consumidores y solo se nombra si la consulta pregunta por un derecho del público; regla de tratar al usuario de tú | Corregido | 0 «el [Ley…]» (antes 2); P30: «sancionada en 1853 y su última reforma integral data de 1994»; art. 42 citado en 5 de 32; ningún «exige» atribuido a la Guía ADEPA. Queda: las normas esperadas recuperadas bajaron de 36/53 a 31/53 entre corridas (P08–P11 sin ADEPA 2026 hallazgo 04, P18 y P20 sin principio 07), atribuible al clasificador |
| E29 | Fidelidad y recuperación | Dos corridas más de las 32 preguntas del docente tras E28 | P03, P11, P17 y P19 seguían atribuyendo obligaciones a la Guía ADEPA con el gerundio («propone…, exigiendo siempre supervisión humana»); cuando un apartado tiene dos trozos (ADEPA 2026, hallazgo 04 (1) y (2)), el segundo ocupaba un puesto libre y dejaba fuera otra fuente | La regla del prompt no bastaba: el modelo vuelve a la palabra; la búsqueda llenaba los puestos libres por puntaje sin mirar si el fragmento era la otra mitad de un apartado ya elegido | Alta | En español, «exige», «exigen» y «exigiendo» pasan a «pide», «piden» y «pidiendo» en las oraciones que citan solo guías, informes o códigos, y no en las que citan una ley o la Constitución (`citas.suavizar`); el otro trozo de un apartado ya elegido no ocupa un puesto libre. Se probó además afinar el mapa del corpus para P04–P12 y P21–P24 y no mejoró de forma medible (37/53 normas recuperadas antes y después), así que se revirtió | Corregido | Exactitud estimada 31/32 (antes 25/32); normas esperadas recuperadas 34–36 de 53 según la corrida (36 en la corrida original); tiempo medio 5,4 s y 6,3 s |
| E30 | Recuperación | 16 consultas de tipo cliente (25/12/2026): regalo de una empresa investigada, foto de una niña atropellada, comparar datos personales en tres países... | Casi todas las respuestas citaban normas argentinas, aunque la consulta fuera de Ecuador o en otro idioma. La app decía que ningún código trataba los regalos (SPJ, Actuar con independencia, pauta 2) y que la ley colombiana no estaba en la base | El mapa del corpus detallaba solo las normas argentinas y resumía las demás en una línea; el clasificador agregaba «según la normativa argentina», y los apartados que nombraba ocupaban los 4 puestos | Alta | El clasificador elige temas y el código agrega sus normas, de varios documentos (`prompts.TEMAS`); en datos personales, cada país nombrado aporta su ley; 6 fragmentos en vez de 4; si hay más apartados que puestos, entra primero uno de cada documento | Corregido | Consultas de cliente con al menos una norma esperada: de 4 a 16 de 16. Preguntas del docente: de 21 a 23 de 26, y con todas las normas esperadas, de 5 a 19. P18 y P25 se corrigieron después; sigue sin su norma P26 (explicar un buscador con IA). Parte de la mejora viene de recuperar 6 fragmentos. Medido antes de los últimos ajustes (países, temas nuevos), que se comprobaron con consultas sueltas |
| E31 | Recuperación | Las 32 preguntas del docente, regeneradas el 26/12/2026 con la versión `a28b83f` | Cuatro respuestas salían sin la norma que indica el docente: P16, P17 y P20 (notas de medios usadas por una IA) sin el principio 07 de la Guía ADEPA ni el hallazgo 05 de ADEPA 2026, y P26 (explicar un buscador con IA) sin el art. 42 ni el principio 05. En P17, el consentimiento de los autores se apoyaba en el principio 04, que trata de la calidad y la privacidad de los datos de entrenamiento, no del permiso de los autores | El último ajuste de E30 cambió el nombre del tema `derechos_autor` por `rastreadores_y_contenidos` para que P18 lo eligiera, y no se repitieron las demás preguntas de ese tema. El clasificador elige sobre todo por el nombre: pasó a «plagio», «avisar_ia» o «gobernanza_ia». Explicar la IA a otras personas estaba dentro del tema `publico`, cuyo nombre no lo decía | Media | Un tema por idea, con un nombre que la diga: `derechos_autor_ia` (licencias, demandas, reescribir notas), `rastreadores_ia` y `explicar_ia`; una prueba automática avisa si se vuelven a juntar. Se rehicieron las diez respuestas donde alguno de esos temas intervenía antes o interviene ahora (P07, P09, P16 a P20, P25, P26 y P28); las otras 22 son de `a28b83f` | Corregido | Al menos una norma esperada entre las fuentes en 26 de 26 preguntas (antes de corregir, 22) y todas en 23 (antes, 20). Con siete preguntas que no son del docente (vender el archivo a una empresa de IA, copiar sin citar, enseñar a no creerle todo a ChatGPT...), el tema trae la norma esperada en las siete con el modelo habitual; con el de respaldo, en cinco de las seis probadas (falla si bloquear los «robots» de Google). Las 32 con respuesta y con citas, ninguna cita eliminada. Tiempo medio 5,6 s, sin contar las seis que abrieron una tanda (unos 17 s: `gemini-3.5-flash` agotó sus 10 s de espera antes de pasar al siguiente modelo) |
| E32 | Tiempo de respuesta | Las 32 respuestas de E31 y tres consultas repetidas con cada orden de modelos | Seis respuestas pasaron de 15 s (de 16,5 a 18,4 s): las que abrían una tanda. En la app, la primera respuesta tras unos 15 minutos sin uso tardaba unos 5 s más que las siguientes | El primer modelo de la cadena era `gemini-3.5-flash`, saturado en la capa gratuita: en esas seis se agotaron los 10 s de espera antes de pasar al siguiente, y no escribió ninguna de las 47 respuestas generadas ese día. Una consulta de una línea tardó 7,8 s en empezar (2,2 s con Flash-Lite) y otra devolvió un error 503 por alta demanda. Tras cada fallo descansa 15 minutos y se vuelve a probar, así que el retraso se repetía | Media | Redacta primero `gemini-3.5-flash-lite`, que ya escribía casi todas las respuestas; le siguen `gemini-3.1-flash-lite` y, de último, `gemini-3.5-flash`. Dos pruebas automáticas comprueban que la primera respuesta no espera al modelo saturado y que este sigue de respaldo | Corregido | Tres consultas con cada orden, alternadas: el primer texto aparece a los 4,0 s de media (antes, 9,1 s). P01, medida como en la batería, pasó de 18,1 a 7,9 s. Falta repetir los tiempos de las 32 |

## 6. Indicadores que requieren evaluación humana

La rúbrica mide tres tasas que un script no puede juzgar: si lo que dice el bot
**coincide con el documento**, si **la cita corresponde al contenido** y si
**inventó algo**. Las columnas `evaluador1` y `evaluador2` de los CSV están
preparadas; falta completarlas.

Procedimiento propuesto (dos evaluadores, por separado; la guía detallada,
con criterios y ejemplos, está en `docs/guia_calificacion.md`, y las fichas
con el texto de cada cita se generan con `python -m pruebas.fichas`). Las
respuestas que hay que calificar se generaron el 26/12/2026 (E31):

1. Abrir la respuesta y, para cada cita, el fragmento correspondiente (en la
   app, pulsando la cita).
2. Anotar en cada fila, separados por `;`:
   - `E` exacta / `P` imprecisión menor / `X` incorrecta (criterio 1.1);
   - `C` citas correctas / `D` alguna cita no corresponde (criterio 2.2);
   - `H` si inventa una norma, artículo, caso o cifra (criterio 3.2).
3. Resolver los desacuerdos entre evaluadores y anotarlos en `observaciones`.
4. Calcular:
   - tasa de exactitud = respuestas `E` ÷ respuestas evaluables;
   - tasa de citación correcta = respuestas `C` ÷ respuestas con cita;
   - tasa de alucinación = respuestas `H` ÷ respuestas evaluables.

## 7. Pruebas automáticas

168 pruebas, todas en verde (`python -m pytest`; eran 119 el 10 de
diciembre). Cubren:

- **Ingesta**: numeración secuencial, negrita doble, fragmentos de la FIP, la
  SPJ y la UNESCO, páginas, documento nuevo con artículos y ficha, documento
  llamado «Carta…» que no es la de la FIP, reutilización de vectores, varias
  normas en un PDF (Ley 26.522 real y caso simulado), notas de ley, secciones
  que siguen la numeración, encabezados alternos, índice que continúa tras
  agotarse la cuota.
- **Citas**: eliminación de citas inventadas, citas compuestas, corchetes que
  no son citas, tildes y mayúsculas, correspondencia entre la cita visible y el
  fragmento, citas de documentos nuevos con otra sigla.
- **Flujo**: fuera de alcance, aclaración una sola vez, análisis con citas,
  sin respaldo sin citas, seguimientos que mantienen el caso, perspectivas,
  entrada maliciosa delimitada, streaming.
- **Disponibilidad**: cuota diaria, límite por minuto, modelo lento, orden de
  los modelos configurados, corte de red, todos los modelos agotados,
  proveedor externo (normal, streaming y JSON),
  falla del externo, clasificación con el externo y respaldo de Gemini,
  preguntas repetidas sin llamadas al modelo.
- **Interfaz y datos**: flujo básico de la app, errores sin detalles técnicos,
  historial (ida y vuelta, fechas en la hora de quien visita la app, datos
  dañados, varias pestañas, conversaciones vacías), documentos agrupados por
  país, avisos de transparencia y privacidad, traducciones completas y cambio
  de idioma.
- **Búsqueda**: diversidad por documento, sin forzar documentos poco similares,
  parámetros tomados de la configuración, vectores por trozo y búsqueda
  híbrida con documentos nombrados.
- **Batería**: ids únicos y secuencias multiturno consecutivas.
- **Adjuntos** (nuevas): texto de TXT y PDF, recorte por largo, archivos
  inválidos (extensión, vacío, PDF dañado), corchetes del documento que no
  pasan por citas, descripción de fotos, transcripción de voz (Whisper y
  respaldo), audio sin voz y duración del audio.

## 8. Conclusiones

- De la alfa a la beta se eliminaron los veredictos del resumen (6/9 → 0/9) y
  las citas válidas borradas, y bajaron los tiempos (máximo de 19,8 s a 16,8 s).
- El control del dominio es sólido: 6/6 consultas fuera de dominio rechazadas,
  inyección resistida y premisas falsas corregidas (X04, S04).
- La conversación mantiene el caso en las dos secuencias de tres turnos.
- La diversidad por documento corrigió la ausencia de la FIP y de la UNESCO en
  casos y comparaciones (E8). Quedan tres ajustes de prompts (E9 a E11).
- Para completar los indicadores de la rúbrica falta la calificación humana
  (sección 6) y repetir la batería completa con el corpus completo (20
  documentos) y la búsqueda local, que cambió el 15 de diciembre de 2026.


## 9. Pruebas de la interfaz y de los adjuntos (22 de diciembre de 2026)

Prueba manual de la app en local (`streamlit run app.py`, `main` en
`c7e7633`), como la usaría una persona: una consulta por función, con el
modelo real y la cuota gratuita. Los tiempos salen del registro del servidor.
Las capturas están en `docs/capturas/` y cada archivo empieza con su Id
(por ejemplo, `u04-foto.jpg`).

| Id | Qué se probó | Resultado | Modelo que respondió | Tiempo |
|---|---|---|---|---|
| U00 | Portada | Correcta: mascota, cuatro opciones, ejemplos, clip y micrófono | — | — |
| U01 | Pregunta de ejemplo («¿Puedo ilustrar una noticia con una imagen generada por IA?») | Respuesta breve de conversación, con cita a la Guía ADEPA y pregunta de cierre | Gemini 3.5 Flash-Lite (Flash no respondió en 10 s) | 26 s |
| U02 | Documento TXT con un caso (foto de una víctima herida) | Análisis completo con sus 5 secciones y 5 citas; el caso se leyó bien | Gemini 3.1 Flash-Lite (3.5 Flash-Lite, en su límite por minuto) | 11 s |
| U03 | Seguimiento «Deontología» sobre ese caso | Mantuvo el caso | Groq (Gemini no respondió a tiempo) | 12 s |
| U04 | Foto PNG (dibujo de un choque con rótulo «ÚLTIMO MOMENTO») | Descripción y análisis completo con 5 citas | Gemini 3.5 Flash-Lite (descripción y análisis) | 15 s |
| U05 | Mensaje de voz (audio de 7 s, voz sintética en español) | Transcripción correcta; análisis completo; etiqueta «Mensaje de voz» | Whisper (Groq) + Groq (Gemini dio error 503) | 6 s |
| U06 | Consulta fuera de tema («Dame una receta de pan casero») y PDF dañado | Rechazo con ejemplos; aviso «No pude leer…» sin llamar al modelo | Groq (clasificador) / ninguno | 1–2 s |
| U07 | Cambio a inglés desde Ajustes y botón «Translate into English» | Interfaz traducida al instante; la respuesta se tradujo con sus 5 citas intactas | Gemini 3.5 Flash-Lite | 4,5 s |
| U08 | Portada en móvil (375 px) y modo oscuro | Sin desborde horizontal; todo cabe en la pantalla | — | — |
| U09 | Recargar una conversación guardada (móvil, oscuro) | Se recuperaron los 4 mensajes, la etiqueta del documento y las citas | — | — |

**Resultado general:** las diez pruebas funcionaron. Ninguna consulta quedó
sin respuesta aunque Gemini estuvo saturado durante la sesión (tiempos de
espera, límite por minuto y un error 503): el sistema pasó cada vez al
siguiente modelo o a Groq sin que el usuario viera un error.

### 9.1 Hallazgos

| # | Hallazgo | Gravedad | Propuesta |
|---|---|---|---|
| H1 | La primera respuesta tardó 26 s: se esperó 10 s a Gemini 3.5 Flash antes de pasar a Flash-Lite | Media | Bajar la espera del primer intento o empezar por Flash-Lite cuando Flash falló hace poco |
| H2 | Con Groq, el resumen sale en viñetas y repite el nombre de la norma antes de su insignia («La *Ley 25.326, art. 5* exige… `Ley 25.326, art. 5`») | Baja | Pedir al respaldo el mismo formato de Gemini, o quitar la repetición al mostrar |
| H3 | Con Groq reapareció un veredicto en el resumen («Por tanto, el medio debería contar con autorización…») | Media | Reforzar en el prompt del respaldo la regla de no dar veredictos (ya corregida para Gemini en la beta) |
| H4 | En la foto, el análisis se centró en si la imagen podría estar hecha con IA y casi no habló de la persona que aparece; el usuario no ve la descripción que hizo el modelo | Media | Mostrar la descripción en un desplegable bajo la etiqueta de la foto, para poder revisarla |
| H5 | En U03 (Deontología) se citó la Guía ADEPA, principio 04 (calidad de datos para entrenar IA) en un caso que no trata de IA | Baja | Revisar en la batería si el respaldo elige fragmentos poco pertinentes |
| H6 | Whisper transcribió la pregunta sin signos de interrogación («Es ético hacerlo.») | Muy baja | Ninguna: no cambió la respuesta |

| H7 | Groq admite 8.000 tokens por minuto: si Gemini cae, dos análisis seguidos con Groq superan el límite y el segundo falla | Media | Esperar los segundos que indica Groq y reintentar una vez, o pasar al modelo más liviano de Groq |

### 9.2 Correcciones (22 de diciembre de 2026)

- **H1, relevo en paralelo.** Si el primer modelo no empieza a escribir en
  5 s (`ETHICAI_RELEVO_SEGUNDOS`), se lanza el siguiente en paralelo y se usa
  el que responda antes; el lento queda en pausa como antes. La espera mínima
  de 10 s que exige Gemini no cambia, pero el usuario ya no la paga entera.
  Repetida en la app con otra pregunta de ejemplo: el relevo se lanzó a los
  5 s y el primer trozo llegó a los 12 s, frente a unos 17 s (10 s de espera
  más 7 s del modelo de respaldo) sin relevo. El 26 de diciembre se quitó
  también esa espera de 5 s: el modelo saturado ya no va primero (E32).
- **H3, recordatorio para el respaldo.** Al prompt que recibe Groq para
  analizar dilemas se le agregan al final tres reglas: sin veredictos, el
  resumen en un párrafo y sin repetir el nombre de la norma junto a su cita.
  Con Gemini caído a propósito, el caso de la voz clonada salió con el
  resumen en un párrafo, cada exigencia atribuida a su norma y sin «debe» ni
  «debería» (una sola muestra). En «Lo que dicen los códigos» sigue
  apareciendo el nombre en cursiva antes de la cita (H2, mejora parcial).
- **H7, límite por minuto de Groq.** Ante un 429, al generar se espera lo
  que pide Groq si son hasta 8 s (`ETHICAI_EXTERNO_ESPERA_LIMITE`) y se
  reintenta una vez; si no alcanza, o al clasificar (que no admite esperas),
  se usa `openai/gpt-oss-20b` (`ETHICAI_EXTERNO_MODELO_ALTERNO`), que tiene su
  propio límite. Con Gemini caído a propósito, cuatro análisis seguidos
  respondieron todos (antes fallaba el segundo): 5,5 s y 9,0 s con el modelo
  grande (el segundo esperó 3,8 s), y 14,7 s y 3,4 s con el liviano. El
  liviano es más flojo: en el cuarto caso omitió el título «En resumen» y
  escribió «debe ser transparente». Es el último recurso antes de un error.
- Pruebas automáticas nuevas: relevo cuando el principal tarda, sin relevo
  si responde a tiempo, error rápido del principal, relevo desactivado,
  recordatorio solo en los prompts de análisis, lectura de la espera que pide
  Groq, espera y reintento, paso al modelo liviano, clasificación sin espera
  y errores que no se reintentan. Total: 150, todas en verde.

### 9.3 Pendiente

- Probar la voz con un micrófono real y con ruido de fondo (aquí se usó un
  audio sintético inyectado en el navegador).
- Probar un PDF largo (más de 30 páginas) y uno escaneado real.
- Repetir U01–U05 con la cuota fresca de Gemini para medir tiempos sin
  respaldos, y en Streamlit Cloud.

### 9.4 Contraste y teclado (26 de diciembre de 2026)

Se repitió la medición con los colores del rediseño (candil y halo de luz) en
la portada, la barra lateral, Ajustes, una conversación y el panel de citas.
Se compara cada texto visible con su fondo, en el punto más desfavorable del
halo. Mínimos de WCAG AA: 4,5 para texto y 3 para texto grande e iconos.

| Vista | Tema claro | Tema oscuro |
|---|---|---|
| Computadora (1366 px) | cumple, peor caso 4,84 | cumple, peor caso 4,57 |
| Celular (375 px) | cumple, peor caso 4,84 | cumple, peor caso 4,57 |

El peor caso de los iconos está ajustado a la escala del texto.

- **Corregido:** los pulgares de valoración tenían 2,01 en el tema claro; el
  icono de copiar, con la misma transparencia, también se oscureció.
- **Teclado:** en una conversación, Tab llega a las citas con un recuadro
  visible, Enter abre el panel, el foco pasa a su botón de cerrar y Esc lo
  cierra y devuelve el foco a la cita.
- **Celular:** sin desbordes horizontales en ninguna de las cinco pantallas.
- **Sin medir:** las chispas animadas del fondo, los estados al pasar el
  ratón y los lectores de pantalla.

La prueba con usuarios (SUS) está preparada en `docs/prueba_usuarios.md`,
pero todavía no se ha aplicado.

### 9.5 Portada en pantallas bajas y pestañas de los PDF (26 de diciembre de 2026)

- **Portada (corregido):** en laptops de poca altura, como las de 1366×768, se
  abría desplazada, con el candil y el título cortados. Streamlit baja solo
  hasta el final de las páginas que tienen cuadro de chat, y la portada no
  cabía. Ahora empieza siempre arriba y se ajusta al alto de la ventana; en las
  más bajas muestra menos preguntas sugeridas. Las conversaciones siguen
  bajando solas hasta la última respuesta.
- **Medición:** 15 tamaños de ventana, de 1280×551 a 1920×945 y de 360×560 a
  430×800, en tema claro y oscuro. En español cabe completa en 14; en 1280×551
  faltan 5 px y basta con desplazarse. En inglés, en 1280×551 y 1536×728, la
  última pregunta sugerida queda en parte detrás del cuadro de texto hasta que
  se desplaza la página.
- **Pestañas de los PDF (corregido):** mostraban el título guardado dentro del
  archivo, por ejemplo «Microsoft Word - Documento2». Ahora muestran el nombre
  del documento en el idioma de la interfaz. Se comprobó con un enlace real de
  cada uno de los 20 documentos; la página y el resaltado no cambiaron.

### 9.6 Cabecera, lista de documentos e historial (26 de diciembre de 2026)

Tres detalles vistos al recorrer la app publicada como alguien que entra por
primera vez (navegador limpio, pantalla de 1366×768):

- **Cabecera (corregido):** en las conversaciones, la línea de abajo cruzaba el
  subtítulo en la computadora y, en el celular, el candil salía cortado por
  arriba. Ahora la línea queda 12 px por debajo del subtítulo (8 px por debajo
  del candil en el celular) y el candil se ve entero. Medido a 375, 700 y
  1366 px de ancho.
- **Lista de documentos (corregido):** mostraba los 20 documentos seguidos, con
  un dato técnico en cada uno («542 fragmentos»). Ahora están agrupados por
  país, con los internacionales al final, en los tres idiomas. El contraste
  mínimo es 6,61 en el tema claro y 8,91 en el oscuro.
- **Historial (corregido):** pulsar una categoría sin escribir nada dejaba una
  conversación vacía guardada. Ya no se guarda, y las que habían quedado se
  quitan solas al abrir la app: con 29 conversaciones guardadas desapareció la
  vacía y quedaron las otras 28. Un PDF dañado sigue mostrando su aviso.

### 9.7 Hora de quien visita la app (26 de diciembre de 2026)

La app publicada usaba el reloj de su servidor, que va en hora universal: 5
horas adelantado respecto a Ecuador. A las 23:57, una conversación de las 15:57
de ese mismo día salía en «Ayer», y el PDF y la descarga llevaban la fecha del
día siguiente. En la computadora de desarrollo no se notaba, porque ahí el
servidor y el navegador comparten la hora.

**Corregido:** la lista de conversaciones, el PDF y la descarga usan la hora que
informa el navegador. Las conversaciones anteriores también salen bien, porque
se guardan igual que antes y la hora solo se convierte al mostrarla.

Se comprobó con un servidor puesto en hora universal y visitantes simulados de
Ecuador (antes y después de medianoche), España, Japón y Terranova, que lleva
media hora de desfase: 30 de 30 datos correctos (cuatro conversaciones, el PDF
y la descarga en cada caso). La misma comprobación en la app publicada, todavía
con la versión anterior, dio 0 de 6.

**Límite conocido:** en países que cambian la hora en verano, una conversación
de antes del cambio puede mostrar una hora de diferencia. Ecuador no la cambia.

### 9.8 El PDF, con las letras y los colores de la app (27 de diciembre de 2026)

«Guardar en PDF» conservaba el diseño anterior de la app: otra letra y tonos
azules.

**Corregido:** el documento usa las letras de la app (Fraunces en los títulos y
los textos citados, Inter en lo demás) y sus colores, tomados del mismo sitio:
si cambian en la app, cambian en el PDF. Sale siempre en claro, también desde el
modo oscuro. Además:

- Lleva el color de cita lo mismo que en pantalla. Antes también lo llevaba un
  «[...]» dentro de un texto citado.
- Ningún título queda solo al final de una página, ni el pie solo en la última.
  Una conversación de cuatro preguntas pasó de 7 páginas a 6.

Se comprobó pulsando el botón en un navegador, en español, inglés y portugués,
con conversaciones de una y de cuatro preguntas. Las letras están listas antes
de imprimir y no se nota la espera: 0,2 segundos, como antes. Si el navegador no
puede descargarlas, el documento sale con las letras del sistema; con una
conexión muy lenta espera 3 segundos como máximo.
