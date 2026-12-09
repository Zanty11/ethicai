# EthicAI ⚖️

Asistente socrático para el análisis de dilemas éticos en inteligencia
artificial, periodismo y comunicación, pensado para cualquier persona:
estudiantes, periodistas, comunicadores, desarrolladores o curiosos.

Autores: Santiago Matute y Andrés Cuenca (2026).

EthicAI no emite veredictos: identifica los valores en conflicto, cita los
artículos pertinentes de la **Carta Mundial de Ética para Periodistas (FIP)**,
el **Código de Ética de la SPJ (2026)** y la **Recomendación de la UNESCO sobre
la ética de la IA**, y devuelve la decisión al usuario con preguntas.

## Arquitectura

| Capa | Tecnología | Archivo |
|---|---|---|
| Presentación | Streamlit | `app.py` |
| Orquestación | Python (flujo por estados, clasificador JSON) | `ethicai/orquestador.py` |
| Conocimiento | Fragmentación por artículo + embeddings `gemini-embedding-001` + índice NumPy | `ethicai/ingesta.py`, `ethicai/indice.py` |
| Generación | Gemini 3.5 Flash (Google AI Studio) | `ethicai/llm.py`, `ethicai/prompts.py` |
| Control de citas | Verificación de citas contra los fragmentos recuperados | `ethicai/citas.py` |

## Puesta en marcha (local)

1. Instala Python 3.10 o superior.
2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. Crea una clave gratuita en [Google AI Studio](https://aistudio.google.com/apikey).
4. Copia `.streamlit/secrets.toml.example` como `.streamlit/secrets.toml` y pega tu clave.
5. Copia los PDF de la FIP y la UNESCO en `data/fuentes/` (ver `data/fuentes/LEEME.txt`).
6. Ejecuta:
   ```bash
   streamlit run app.py
   ```

## Publicar en Streamlit Community Cloud (gratis)

1. Sube este proyecto a un repositorio de GitHub (sin `secrets.toml`).
2. Entra a [share.streamlit.io](https://share.streamlit.io), elige el repositorio y `app.py`.
3. En **Advanced settings → Secrets** pega `GEMINI_API_KEY = "tu-clave"`.
4. Despliega. La primera carga construye el índice (unos segundos).

## Pruebas

```bash
pip install -r requirements-dev.txt
python -m pytest            # pruebas automáticas, sin internet (modelo simulado)
python -m pruebas.evaluar   # 40 consultas contra el modelo real -> pruebas/resultados.csv
python -m ethicai.ingesta   # muestra cómo quedaron los fragmentos
```

## Estructura

```
app.py                     interfaz Streamlit
ethicai/
  config.py                parámetros (modelos, top-k, umbral, temperatura)
  ingesta.py               PDF -> fragmentos con metadatos
  indice.py                embeddings e índice vectorial
  llm.py                   cliente de Gemini con reintentos
  prompts.py               mensajes, prompt de sistema y perspectivas éticas
  orquestador.py           flujo conversacional
  citas.py                 verificación de citas
data/fuentes/              PDF de la base de conocimiento
tests/                     pruebas automáticas (pytest)
pruebas/                   40 consultas de prueba y script de evaluación
```

## Limitaciones

- Depende de la capa gratuita de Google AI Studio, que tiene límites de
  solicitudes por minuto.
- La recuperación documental reduce las respuestas sin respaldo, pero no las
  elimina; el usuario debe verificar las citas en el documento original.
- El umbral de similitud (0,60) es un valor inicial que debe calibrarse con
  los resultados de `pruebas/evaluar.py`.
