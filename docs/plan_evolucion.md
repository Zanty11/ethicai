# EthicAI: escalabilidad y plan de evolución regional

Cómo puede crecer EthicAI de prototipo de aula a recurso regional para
estudiantes y profesionales de la comunicación en América Latina.
Corresponde al criterio 11.2 de la rúbrica.

## 1. Punto de partida: qué ya permite crecer sin rediseño

| Necesidad | Cómo la resuelve la arquitectura actual |
|---|---|
| Agregar documentos de otros países | Copiar el PDF en `data/fuentes/` y añadir su ficha en `catalogo.json` (sigla, organismo, **país**, tipo, año, idioma). No se toca el código |
| Documentos con formatos distintos | Divisor genérico: por "Artículo N", por numerales "N." o, si no hay estructura, por ventanas de 150 palabras |
| Citar documentos nuevos | Las siglas de todo el corpus se registran al cargar el índice: sus citas se verifican, se pueden pulsar y abren el PDF resaltado como las de la FIP, la SPJ y la UNESCO |
| Situar cada fuente | El país, el tipo de documento y el organismo de la ficha llegan al modelo junto a cada fragmento; el prompt exige decir de dónde es cada fuente al comparar |
| Costo de ampliar el índice | Solo se calculan los embeddings de los fragmentos nuevos; los demás se reutilizan |
| Usuarios de otros países | Interfaz y respuestas en español, portugués e inglés; corpus multilingüe |
| Otra interfaz (web institucional, app, LMS) | El núcleo `ethicai/` no depende de Streamlit: puede exponerse como API |

Las pruebas automáticas cubren estos casos: documento nuevo con artículos y
ficha, documento llamado "Carta…" que no es la de la FIP, citas de una sigla
nueva y reutilización de vectores.

## 2. Ajustes pendientes antes de ampliar el corpus

Detectados al revisar el código y en la batería complementaria:

1. **Textos que nombraban los tres documentos iniciales (hecho).** El saludo,
   el mensaje de "Consultar códigos éticos" y dos prompts decían "la FIP, la
   SPJ y la UNESCO". Ahora el mensaje enumera los documentos del índice y los
   demás textos hablan de "códigos de ética y normas de referencia". Falta
   traducir el nombre de cada documento nuevo en `i18n.py` (`documentos`); si
   no se traduce, se muestra en español.
2. **Recuperación por país.** La búsqueda ya limita a 2 los fragmentos de un
   mismo documento cuando otros documentos tratan lo mismo. Con muchos países,
   conviene además filtrar por el país o el documento que nombre la pregunta,
   usando la ficha del catálogo.
3. **Formato de cita** (E9) y **preguntas sin dato en el corpus** (E10): ajustes
   de prompts descritos en el informe de pruebas.
4. **Párrafos muy largos.** El divisor de la UNESCO no parte párrafos de más de
   260 palabras; aplicarle el mismo límite que al divisor genérico.

## 3. Fases

### Fase 1 · Completar el corpus del reto (1 a 2 semanas)

- ~~Incorporar los 13 documentos del reto con sus fichas completas.~~ Hecho
  el 15 de diciembre de 2026: las 13 normas y pautas argentinas de la tabla del
  reto, con su tipo de medio; la Ley 26.522 dividida en ley, notas, decretos y
  estatuto (ver `docs/base_conocimiento.md`).
- ~~Revisar la fragmentación de cada uno y anotar los problemas.~~ Hecho
  (encabezados alternos, notas de ley, varias normas en un PDF, informe con
  infografías).
- Hacer los ajustes 1, 3 y 4 de la sección 2.
- Repetir la batería completa y la calificación humana; ajustar el umbral de
  similitud (0,60) con los nuevos resultados.

**Indicador de salida:** los 13 documentos consultables, tasa de citación
correcta ≥ 90 %, alucinación 0 % en la batería.

### Fase 2 · Corpus regional latinoamericano (1 a 3 meses)

- **Contenido.** Incorporar, por país, los tipos de documento que más usan los
  periodistas:
  - leyes de comunicación y de protección de datos personales;
  - códigos deontológicos de gremios y colegios de periodistas;
  - manuales de estilo y de ética de medios públicos;
  - estándares interamericanos, como la Declaración de Principios sobre
    Libertad de Expresión de la CIDH y los informes de su Relatoría Especial.
- **Navegación por país y tipo de documento** (criterio 6.1). Filtros en la
  pantalla de inicio que limiten la búsqueda a un país o a un tipo de documento;
  la ficha del catálogo ya tiene esos campos.
- **Comparador entre países.** Un modo que, ante un caso, muestre lado a lado
  qué dice cada país seleccionado, con sus citas. Reutiliza la diversidad por
  documento de la búsqueda.
- **Calidad del preprocesamiento:** OCR para PDF escaneados y extracción de
  tablas para documentos que las tengan.
- **Curaduría.** Un responsable por país que proponga documentos, verifique la
  versión vigente, la fecha y la licencia de cada PDF, y revise las citas de una
  muestra de respuestas.

**Indicador de salida:** al menos 3 países con su legislación y un código
deontológico nacional; la batería incluye preguntas por país y comparaciones.

### Fase 3 · Servicio institucional (3 a 12 meses)

- **Infraestructura.** Separar el núcleo en una API (por ejemplo FastAPI) y
  alojarla en un servidor de la universidad o en un servicio con disco
  persistente. La interfaz Streamlit puede seguir como cliente o reemplazarse
  por una web propia.
- **Índice.** La matriz NumPy sirve hasta decenas de miles de fragmentos. Si el
  corpus regional los supera, pasar a FAISS o a una base vectorial (pgvector),
  cambiando solo `indice.py`.
- **Modelos.** Pasar de la capa gratuita a una cuenta de pago con límites
  acordes al uso, o a un modelo abierto alojado por la institución, manteniendo
  la cadena de respaldo. El cliente de modelos (`llm.py`, `externo.py`) ya
  admite cualquier API compatible con OpenAI.
- **Modo docente.** Casos de clase preparados, con preguntas guía, y una vista
  para que el docente revise las conversaciones que sus estudiantes decidan
  compartir.
- **Valoraciones agregadas.** Recoger de forma anónima y con aviso las
  valoraciones 👍/👎 para detectar respuestas problemáticas (hoy quedan solo en
  el navegador).
- **Panel de administración del corpus** para que la curaduría agregue
  documentos sin usar git.

## 4. Estimación de recursos

- **Consumo por consulta** (registro de la batería): unas 700 a 1.300 unidades
  de texto (*tokens*) para clasificar y 1.500 a 2.000 de entrada más 200 a 500
  de salida para redactar, además de un embedding de la consulta. En total,
  unos 3.000 a 4.000 tokens por pregunta.
- **Fórmula de costo mensual** con un modelo de pago:
  `consultas al mes × tokens por consulta × precio por token`. El precio se
  debe consultar en la tarifa vigente del proveedor elegido en el momento de
  pasar a producción.
- **Embeddings del corpus:** un pago único al agregar cada documento; con el
  reaprovechamiento de vectores, actualizar un documento solo recalcula sus
  fragmentos.
- **Personas:** un desarrollador a tiempo parcial para el mantenimiento y una
  persona de curaduría por país en la fase 2.

## 5. Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| La capa gratuita no alcanza para muchos usuarios | Cadena de modelos de respaldo; en la fase 3, cuenta de pago o modelo propio |
| Documentos desactualizados | Fecha del corpus visible en la app; curaduría por país con revisión periódica |
| Derechos de los PDF | Usar documentos públicos oficiales y enlazar a la fuente; registrar la licencia en la ficha |
| Confundir marcos de distintos países | Metadatos de país y tipo en cada fragmento, filtros por país y regla de situar cada fuente |
| Más documentos empeoran la precisión de la búsqueda | Recuperación por documento en comparaciones, filtros por país y recalibración del umbral con la batería |
| El proveedor retira un modelo | Los nombres de los modelos son configurables sin tocar el código |

## 6. Cómo se medirá el avance

- Batería de pruebas ampliada en cada fase, con las mismas métricas: exactitud,
  citación correcta, alucinación, tiempo medio y rechazo fuera de dominio.
- Cuestionario SUS con usuarios de cada país incorporado.
- Número de países y documentos consultables, y fecha de su última revisión.
