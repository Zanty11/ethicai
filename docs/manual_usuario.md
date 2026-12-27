# EthicAI: manual de usuario

EthicAI te ayuda a pensar dilemas éticos de la comunicación, el periodismo y la
inteligencia artificial. No te dice qué hacer: te muestra qué valores entran en
conflicto, qué dicen los códigos de ética y te deja preguntas para que tomes
tu propia decisión.

**Dirección:** https://ethic-ai.streamlit.app. No necesitas cuenta ni
instalar nada. Funciona en computadora, tableta y celular.

> Si la página muestra un botón para "despertar" la app, púlsalo y espera
> menos de un minuto: el alojamiento gratuito la duerme tras días sin visitas.

## 1. Qué puede y qué no puede hacer

**Puede:**

- analizar un caso que le describas (por ejemplo, usar una foto de una víctima
  tomada de redes sociales);
- decirte qué establecen sobre un tema los **20 documentos de su base**:
  códigos de ética periodística, leyes, guías sobre IA y políticas de medios
  de Argentina, Brasil, Colombia, Estados Unidos y organismos internacionales
  (lista completa más abajo);
- comparar cómo tratan un mismo dilema documentos de distintos países,
  diciendo siempre de dónde es cada uno;
- mostrarte el texto exacto de cada cita y abrirlo resaltado en el documento
  original;
- volver a analizar el caso desde otra corriente ética.

**No puede:**

- darte asesoría jurídica: cita leyes de Argentina, Brasil y Colombia para
  que sepas qué dicen, pero no reemplaza a un abogado;
- aplicar normas de países que no están en su base (por ejemplo, Ecuador o
  México): te lo aclara y usa lo que tiene solo como referencia comparada;
- responder temas ajenos a la ética de la comunicación (recetas, deportes,
  tareas de matemáticas…): te lo dirá y te propondrá ejemplos;
- decidir por ti si algo "es ético o no".

EthicAI es un sistema automatizado y puede equivocarse: **verifica siempre las
citas** (sección 4).

### Los documentos de la base

La lista también aparece en la barra lateral, en **Base de conocimiento**,
agrupada por país: pulsa un país para ver sus documentos. La etiqueta es lo que
verás en las citas.

**Internacionales y de Estados Unidos**

| Etiqueta | Documento | Tipo |
|---|---|---|
| FIP | Carta Mundial de Ética para Periodistas (2019) | Código deontológico internacional |
| UNESCO | Recomendación sobre la ética de la inteligencia artificial (2021) | Recomendación de un organismo internacional |
| SPJ | Código de Ética de la Society of Professional Journalists (2026) | Código deontológico de Estados Unidos (en inglés) |

**Argentina**

| Etiqueta | Documento | Tipo |
|---|---|---|
| Constitución Argentina | Constitución de la Nación Argentina (1994) | Constitución |
| Ley 26.032 | Ley de Libertad de Expresión en Internet (2005) | Ley |
| Ley 26.522 | Ley de Servicios de Comunicación Audiovisual (2009) | Ley |
| Ley 11.723 | Ley de Propiedad Intelectual (1933) | Ley |
| Ley 27.078 | Ley Argentina Digital (2014) | Ley |
| Ley 25.326 | Ley de Protección de los Datos Personales (2000) | Ley |
| Ley 12.908 | Estatuto del Periodista Profesional (1946) | Ley (estatuto profesional) |
| Disp. 2/2023 | Recomendaciones para una Inteligencia Artificial Fiable (2023) | Disposición (directrices éticas) |
| Res. 161/2023 | Programa de Transparencia y Protección de Datos Personales en el Uso de la IA (AAIP, 2023) | Resolución |
| Guía ADEPA | Guía para el uso de la IA en los medios argentinos (2025) | Guía de recomendaciones |
| ADEPA 2026 | Inteligencia artificial y medios argentinos 2026 | Informe |
| Chequeado | Política de uso de IA en Chequeado (2025) | Política editorial de un medio |
| Todo Jujuy | Uso e instrumentación de la inteligencia artificial en Todo Jujuy | Declaración editorial de un medio |

**Brasil**

| Etiqueta | Documento | Tipo |
|---|---|---|
| FENAJ | Código de Ética de los Periodistas Brasileños (2007) | Código deontológico (en portugués) |
| LGPD | Ley General de Protección de Datos Personales (2018) | Ley |

**Colombia**

| Etiqueta | Documento | Tipo |
|---|---|---|
| Ley 1581 | Ley Estatutaria de Protección de Datos Personales (2012) | Ley |
| MinTIC | Guía Ética para el Uso de Sistemas de IA en Entidades Públicas (2025) | Guía de ética de la IA |

**Cómo usa documentos de países distintos.** Un código de ética orienta a los
periodistas; una ley obliga, pero solo en su país. Por eso, cuando EthicAI
compara fuentes, dice de dónde es y qué tipo de documento es cada una (por
ejemplo, "la SPJ, un código de Estados Unidos, frente a la ley de datos
personales de Colombia"), y distingue lo que una ley exige de lo que una guía
o un código solo recomienda. Si tu caso ocurre en un país concreto, dilo: te
aclarará qué normas son de ese país y cuáles sirven solo como referencia.
Los documentos en inglés o portugués se explican en el idioma de la
conversación.

## 2. La pantalla

```
┌──────────────────────┬──────────────────────────────────────────┐
│ ⚙ Ajustes            │                                          │
│ + Nueva conversación │                                          │
│                      │                                          │
│ Historial            │   ¿Qué dilema quieres analizar hoy?      │
│  Hoy                 │   [Dilemas de IA en medios] [Dilemas     │
│   ¿Puedo ilustrar…  ✕│    periodísticos] [Analizar un caso      │
│                      │    propio] [Consultar códigos éticos]    │
│ Base de conocimiento │                                          │
│  › Argentina (13)    │   Prueba con una pregunta: …             │
│  › Brasil (2)…       │                                          │
│ ⎙ Guardar en PDF     │                                          │
│ ⤓ Descargar          │                                          │
│ 🗑 Borrar historial   │  ┌────────────────────────────────────┐  │
│ ⓘ Acerca de          │  │ Escríbeme lo que quieras…        ↑ │  │
└──────────────────────┴──┴────────────────────────────────────┴──┘
```

- **Barra lateral** (en el celular se abre con el botón de arriba a la
  izquierda): nueva conversación, historial, documentos de la base, guardar en PDF,
  descargar, borrar historial y "Acerca de y privacidad".
- **Ajustes** (arriba de la barra lateral): idioma (español, inglés,
  portugués) y tema (claro u oscuro).
- **Cuadro de texto** (abajo): escribe con tus propias palabras y pulsa Enter o
  la flecha.

## 3. Cómo hacer una consulta

Tienes tres formas de empezar:

1. **Escribir directamente** tu caso o tu pregunta.
2. **Elegir una categoría** de la pantalla de inicio:
   - *Dilemas de IA en medios*: imágenes sintéticas, voces clonadas, textos
     automáticos;
   - *Dilemas periodísticos*: fuentes, privacidad, conflictos de interés;
   - *Analizar un caso propio*: te indica qué datos conviene dar;
   - *Consultar códigos éticos*: qué dicen los códigos y normas de la base.
3. **Pulsar una pregunta de ejemplo.**

**Para un buen análisis, cuenta:** qué ocurrió, quién toma la decisión,
quiénes podrían verse afectados y qué opciones se están considerando. Si falta
algo importante, EthicAI te hará hasta tres preguntas antes de analizar.

Mientras trabaja verás "Pensando" o "Analizando el caso y consultando los
códigos…", y la respuesta aparece a medida que se escribe.

## 4. Cómo leer una respuesta

Cuando describes un caso, la respuesta tiene cinco partes:

| Parte | Qué contiene |
|---|---|
| **En resumen** | Qué establecen los códigos sobre lo que preguntas, atribuido a cada uno |
| **Valores y derechos en conflicto** | Por ejemplo: derecho a la información frente a privacidad |
| **Lo que dicen los códigos** | Los artículos pertinentes, cada uno con su cita |
| **Impacto en los actores involucrados** | Quiénes se ven afectados y cómo |
| **Para reflexionar** | Preguntas para que decidas tú |

Las preguntas sueltas ("¿qué dice la SPJ sobre…?") y los seguimientos reciben
una respuesta más breve, también con citas.

### Verificar una cita

Las citas aparecen como etiquetas, por ejemplo `SPJ, Minimizar el daño, pauta 6`,
`UNESCO, párr. 115` o `Constitución Argentina, art. 14`.

1. **Pulsa la etiqueta**: se abre un panel a la derecha (abajo en el celular)
   con el documento, el texto citado completo y su tipo y país.
2. Pulsa **"Abrir en el documento original (pág. N)"**: se abre el PDF en una
   pestaña nueva, en la página exacta, con el texto **resaltado**.
3. Cierra el panel con la ✕, con la tecla **Esc** o pulsando fuera de él.

Debajo de cada respuesta, la fila **Fuentes** lista los documentos consultados
e indica cuáles se citaron.

Si EthicAI escribió una cita que no corresponde a lo que encontró, la borra y
te avisa ("Se eliminaron citas que no correspondían…").

Cuando no encuentra nada pertinente en su base, lo dice y responde con
principios generales, **sin citar**.

## 5. Seguir la conversación

- **Repregunta** con naturalidad: "¿y si la persona es menor de edad?", "¿qué
  cambia si pixelamos el rostro?". EthicAI recuerda el caso.
- **Otra perspectiva ética:** debajo del análisis pulsa *Deontología*
  (deberes), *Utilitarismo* (consecuencias) o *Ética de la virtud* (qué haría
  un profesional íntegro).
- **Otro tema:** debajo de cada respuesta están los cuatro temas (IA en medios, periodísticos, caso propio, códigos); pulsar uno abre sus ejemplos y empieza otro caso en la misma conversación. También puedes escribir el caso nuevo directamente.
- **Valorar:** pulsa 👍 o 👎 debajo de la respuesta.
- **Copiar:** el botón de copiar pone la respuesta en el portapapeles.

## 6. Historial, descarga y privacidad

- Cada conversación se guarda **solo en tu navegador**, agrupada por fecha
  (Hoy, Ayer, Últimos 7 días, Anteriores) según la hora de tu dispositivo.
  Púlsala para retomarla; la ✕ la elimina. Si solo pulsas una categoría y no
  escribes nada, no se guarda.
- **Nueva conversación** empieza de cero sin perder las anteriores.
- **Guardar en PDF** prepara la conversación abierta para imprimirla o
  guardarla como PDF, lista para entregar o compartir. Aparece en la barra
  lateral cuando la conversación ya tiene al menos una respuesta.
  1. Pulsa **Guardar en PDF**: se abre la ventana de impresión del navegador.
  2. En **Destino** (o **Impresora**) elige **Guardar como PDF** y pulsa
     **Guardar**. También puedes imprimirla en papel.

  El documento incluye la fecha, cada pregunta y cada respuesta y, debajo de
  cada respuesta, un anexo **Textos citados** con el texto completo de cada
  cita, su documento y su página. Así se pueden comprobar las citas sin
  abrir la app.
- **Descargar conversación** guarda la conversación abierta en un archivo de
  texto (Markdown) con las citas.
- **Borrar historial** elimina todas las conversaciones de este navegador; pide
  confirmación porque no se puede deshacer.
- Si cambias de idioma, puedes traducir las respuestas ya escritas.

**Privacidad:** EthicAI no pide cuentas ni guarda tus conversaciones en un
servidor. Para responder, tu mensaje se envía a la API de Google Gemini (y, si
Gemini no está disponible, a la de Groq). **No escribas datos personales o
sensibles.** Todo esto se explica en "Acerca de y privacidad", junto con la
fecha de actualización de la base.

## 7. Accesibilidad

- Se puede usar solo con el teclado: **Tab** recorre botones y citas, **Enter**
  o **Espacio** abre una cita y **Esc** cierra el panel.
- Los colores cumplen el contraste WCAG AA en los temas claro y oscuro.
- En el celular la barra lateral se pliega y el panel de citas se abre desde
  abajo.

## 8. Problemas frecuentes

| Qué ves | Qué hacer |
|---|---|
| "No pude contactar al modelo en este momento" | El servicio gratuito está saturado: espera un minuto y vuelve a enviar |
| "Por hoy se alcanzó el límite de consultas gratuitas" | Inténtalo más tarde; tu conversación queda guardada |
| "Esa consulta está fuera de lo que puedo analizar" | Reformula tu pregunta como un dilema de comunicación, periodismo o IA |
| El PDF abre la página pero no resalta el texto | Ocurre en pocas citas (por ejemplo, preámbulos): el texto está en esa página |
| "La base no incluye normativa de ese país" | Tu caso es de un país sin leyes en la base: lo citado sirve como referencia, no como norma aplicable allí |
| No aparecen mis conversaciones | Se guardan por navegador: no se ven desde otro dispositivo, ni si borraste los datos del navegador |
| La respuesta tarda | Normalmente responde en menos de 10 s; si un modelo está ocupado, cambia a otro automáticamente |

## 9. Ejemplos para empezar

- "Un medio local quiere publicar fotos de víctimas de un accidente tomadas de
  redes sociales."
- "¿Qué dice la SPJ sobre identificar la tecnología usada en una noticia?"
- "Compara cómo tratan la FIP y la UNESCO la privacidad."
- "Un diario argentino quiere usar IA para redactar notas. ¿Qué recomienda la
  Guía ADEPA?"
- "¿Cómo protegen los datos personales la ley de Argentina, la de Brasil y la
  de Colombia?"
- "¿Qué derechos le reconoce a un periodista el Estatuto del Periodista
  Profesional (Ley 12.908)?"
- "Una radio usa una voz clonada con IA para leer las noticias de la madrugada."
  Y después: "¿Tendría que avisarlo al aire?"
