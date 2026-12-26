# Prueba con usuarios y cuestionario SUS

Mide dos criterios de la rúbrica: si una persona nueva entiende la app sin
ayuda (4.1) y qué tan satisfecha queda (4.4). El SUS (System Usability Scale,
Brooke, 1996) es un cuestionario estándar de 10 frases que da un puntaje de 0
a 100.

**Estado: sin aplicar.** Todavía no hay respuestas; al tenerlas, los
resultados van a `docs/informe_pruebas.md`.

## Antes de empezar

- **Quiénes:** de 5 a 8 personas ajenas al equipo que no hayan usado EthicAI.
  Mejor si hay estudiantes o profesionales de comunicación.
- **Cuánto dura:** unos 15 minutos por persona, en su propio celular o
  computadora, en https://ethic-ai.streamlit.app.
- **Cuándo:** no el día de la exposición ni el anterior. Cada persona gasta
  parte del límite diario gratuito de los modelos.
- **Datos personales:** no anotes nombres ni correos. Usa códigos: U1, U2...
  Pide que no escriban casos reales con nombres de personas.

## Qué decirle a cada persona

> Vamos a probar una aplicación, no a ti. Te daré cuatro tareas. Dime en voz
> alta lo que piensas. No puedo ayudarte mientras las haces, pero puedes dejar
> una tarea cuando quieras. Tus respuestas son anónimas.

No expliques antes qué hace la app: eso es justo lo que se quiere medir. No
sugieras respuestas ni digas qué puntaje esperas.

## Tareas

Anota `si` solo si la terminó sin ayuda.

| | Tarea (léela tal cual) |
|---|---|
| t1 | «Un medio quiere publicar una imagen hecha con inteligencia artificial para ilustrar una noticia. Consigue que la app te ayude a analizarlo.» |
| t2 | «Averigua de qué documento sale una de las normas que menciona la respuesta y lee el texto original.» |
| t3 | «Pide que analice el mismo caso desde otro punto de vista ético.» |
| t4 | «Guarda la conversación en PDF.» |

## Cuestionario

Se responde al terminar las tareas, sin comentarlas antes. Escala: **1** = muy
en desacuerdo, **5** = muy de acuerdo. Hay que responder las 10; en caso de
duda, el 3. Para usar Google Forms, copia las frases en este mismo orden como
«Escala lineal» de 1 a 5, obligatorias, sin recopilar correos.

1. Creo que me gustaría usar esta aplicación con frecuencia.
2. La aplicación me pareció más complicada de lo necesario.
3. La aplicación me pareció fácil de usar.
4. Creo que necesitaría la ayuda de una persona con conocimientos técnicos para usar esta aplicación.
5. Las distintas funciones de la aplicación me parecieron bien integradas.
6. Me pareció que había demasiadas inconsistencias en la aplicación.
7. Imagino que la mayoría de las personas aprendería a usar esta aplicación muy rápido.
8. La aplicación me resultó muy incómoda de usar.
9. Me sentí con confianza al usar la aplicación.
10. Tuve que aprender muchas cosas antes de poder usar la aplicación.

Pregunta abierta opcional: ¿Qué fue lo más difícil o confuso?

No cambies el orden ni el sentido de las frases: las impares son positivas y
las pares negativas, y el cálculo depende de eso.

## Calcular el resultado

Escribe una fila por persona en `pruebas/respuestas_sus.csv` (se abre con
Excel; guárdalo como CSV UTF-8) y ejecuta:

```bash
python -m pruebas.sus
```

Muestra el puntaje de cada persona, la media y cuántas completaron cada tarea.

| SUS medio | Nivel en la rúbrica (4.4) |
|---|---|
| 80 o más | Excelente |
| 68 a 79 | Satisfactorio |
| 51 a 67 | En desarrollo |
| Menos de 51 | Insuficiente |

Con 5 a 8 personas la media es orientativa: informa siempre cuántas
respondieron y registra también los comentarios negativos.
