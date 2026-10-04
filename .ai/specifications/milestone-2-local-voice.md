# ALDEN V1 — Milestone 2: Evaluación de voz local

**Estado:** Evaluación parcial en curso; selección final pendiente<br>
**Fecha:** 2026-10-04<br>
**Depende de:** Milestone 1 completado

## Objetivo

Seleccionar componentes locales de texto a voz (TTS) y voz a texto (STT) que
permitan una interacción fluida de ALDEN en español de España e inglés
británico. La selección se basará en pruebas reproducibles de naturalidad,
calidad de transcripción, latencia, consumo y licencia antes de integrar ningún
modelo como dependencia de la API.

La identidad buscada es una voz masculina, serena, clara y tecnológica. Se
puede buscar una sensación de asistente de ciencia ficción, pero no imitar la
voz de un actor o personaje real.

## Contexto confirmado

- Windows 11, Intel i5-13400F, 32 GB RAM y NVIDIA GTX 1080 Ti con 11 GB VRAM.
- ALDEN y sus modelos deben operar localmente y sin cloud en este hito.
- Qwen3-8B Q4_K_M ocupa aproximadamente 6,2 GB de VRAM una vez cargado.
- Idiomas iniciales: español de España e inglés británico.
- El modo final deseado incluye pulsar para hablar y, más adelante, escucha
  continua con interrupción de la respuesta.

## Alcance

### Incluido

- Evaluar y seleccionar un TTS y una voz por idioma.
- Evaluar Faster-Whisper para STT local desde audio grabado.
- Crear puertos de aplicación independientes para TTS y STT; no acoplar la
  lógica de conversación a una librería concreta.
- Definir el contrato de carga de audio y de salida WAV para una futura UI.
- Medir los modelos candidatos y conservar resultados, versiones y licencias.
- Diseñar el orden de uso de GPU para evitar contención con Qwen.

### Excluido explícitamente

- Captura directa del micrófono desde el contenedor Docker. La captura será
  responsabilidad de un cliente local futuro; el backend recibirá audio.
- Interfaz gráfica, palabra de activación, escucha continua, diarización,
  clonación de voz y envío de audio a servicios externos.
- Ejecución simultánea no controlada de Qwen y Whisper en la GPU.
- Herramientas, MCP, calendario, búsqueda web y acciones autónomas.

## Diseño objetivo

```text
Cliente local (futuro)
  micrófono ── PCM/WAV ──> API STT ──> transcripción
                                             |
                                         ALDEN / Qwen
                                             |
Cliente local <── WAV/PCM <── API TTS <── respuesta por frases
```

En el primer flujo push-to-talk, los recursos GPU se serializan:

```text
VAD en CPU → STT en GPU → Qwen en GPU → TTS preferentemente en CPU → reproducción
```

No se mantendrán Qwen y un Whisper grande cargados simultáneamente en la GTX
1080 Ti hasta medir el consumo real y la estabilidad. TTS se probará en CPU
primero para reservar VRAM para conversación.

## Candidatos TTS a evaluar

| Prioridad | Candidato | Motivo | Riesgo que se debe medir |
| --- | --- | --- | --- |
| 1 | Piper con voz `es_ES` | Candidato con región de España declarada explícitamente; liviano y offline. | Voz posiblemente menos expresiva; evaluar naturalidad y licencia del runtime/voz. |
| 2 | Kokoro-82M | Pequeño, rápido, Apache-2.0; buen candidato `en-GB`. | El usuario percibió `em_alex` como latinoamericana; no cumple el requisito `es-ES` y queda descartada para español. |
| 3 | Qwen3-TTS 0.6B | Multilingüe, controlable y orientado a streaming. | El usuario percibió la muestra `Ryan` como latinoamericana; descartada para `es-ES`. Inglés británico aún no evaluado. |
| 4 | Chatterbox Multilingual V3 | Modelo multilingüe de 500M enfocado en voz natural. | El runtime usa audio de referencia para fijar la voz, lo que implica clonación y queda fuera de alcance. |
| 5 | sanoTTS `robot` | Referencia de voz robótica extremadamente ligera para inglés. | No es un rechazo por calidad: el artefacto `robot` figura como formato int8 para ESP32-S3 y no está empaquetado entre las voces Python descargables; además es `en-US`, no `en-GB`, y no hay métricas ni muestra evaluada para esta voz. |
| 6 | Parler-TTS Mini v1.1 | Diseño textual de voz inglesa sintética/robótica sin audio de referencia. | Humo CPU generado con RTF 8,967; el usuario aún debe validar timbre y acento británico. |
| 7 | Piper `en_GB-alan-medium` | Voz masculina con variante británica declarada y fonemas RP; modelo pequeño y rápido en CPU. | Al usuario le gusta y es la favorita provisional en inglés; comprobar la licencia de los datos de entrenamiento antes de adoptarlo. |
| 8 | eSpeak NG `en-gb-x-rp` | Síntesis local muy ligera, deliberadamente sintética/robótica y con pronunciación RP. | El usuario la encuentra demasiado artificial para el efecto buscado; solo queda como referencia extrema. |
| 9 | MeloTTS `EN-BR` | Alternativa neuronal inglesa británica; el proyecto declara inferencia CPU en tiempo real. | El usuario no la encuentra convincente; se descarta. La prueba dio RTF 1,10 y primer calentamiento de 28,8 s. Se borraron los pesos, la demo y el clon temporal del código fuente. |
| 10 | Piper Alan + filtro metálico más marcado | Mantener la voz que prefiere el usuario y añadir una capa de modulación robótica controlada. | Las primeras variantes eran imperceptibles; la nueva demo usa ring-mod. Conservar el filtro solo si el usuario confirma que no suena artificial. |

Los cinco candidatos iniciales se someten primero a un filtro de elegibilidad; no se
descargarán a ciegas ni se mezclarán sus dependencias con la aplicación. Se
excluyen Chatterbox mientras requiera audio de referencia y sanoTTS `robot`
mientras no haya un runtime local de Windows reproducible para esa voz. Antes
de cada descarga elegible se registrará el tamaño, hash cuando esté disponible
y licencia de modelo y voz.

Las voces iniciales a escuchar son:

- Kokoro: `bm_fable`/`bm_george` para inglés británico. La voz española
  `em_alex` se probó y el usuario la descartó por sonar latinoamericana; no se
  puntuará como candidata para el requisito `es-ES`.
- Piper: probar voces declaradas `es_ES` (`davefx`, `sharvard`) y una voz
  `en_GB`, revisando por separado la licencia del runtime y de cada voz.
- Qwen3-TTS: la muestra española `Ryan`, incluso con instrucción de acento
  peninsular, fue percibida como latinoamericana y queda descartada para
  `es-ES`. Solo se reconsiderará si el usuario lo solicita; su posible uso para
  inglés británico sigue sin evaluarse.
- Chatterbox: requeriría audio de referencia, por lo que no se ejecutará en este
  hito. No se usarán muestras de personas reales.
- sanoTTS `robot`: referencia estilística únicamente; el artefacto actual no
  está empaquetado para el runtime Python de escritorio y es `en-US`, así que
  no entra en la comparación `en-GB` sin un cambio de alcance.

### Alternativas investigadas para la voz inglesa

Esta revisión es una preselección, no una decisión final. El usuario autorizó
elevar el presupuesto de descarga de evaluación a 12 GiB:

| Alternativa | Potencial | Límite para ALDEN |
| --- | --- | --- |
| [Piper `en_GB-alan-medium`](https://huggingface.co/rhasspy/piper-voices/tree/v1.0.0/en/en_GB/alan/medium) | Modelo ONNX de 63,2 MB; ficha `en_GB` y metadato fonético `en-gb-x-rp`. En este equipo sintetizó 8,278 s de audio en 918 ms de CPU (RTF 0,111). | Al usuario le gusta y queda como favorita provisional para inglés. La licencia indicada por el repositorio es MIT; la licencia de la fuente de entrenamiento debe revisarse por separado. |
| [eSpeak NG `en-gb-x-rp`](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages/gmw/en.md) | Ya instalado en Windows (1.52.0); sin descarga de pesos. La demo tardó 243 ms incluyendo el arranque del proceso para 9,173 s de audio (RTF 0,026), usando CPU. | Es una referencia robótica/formántica, no una voz neuronal natural. La rapidez no implica que sea la voz elegida para ALDEN. |
| Procesado DSP de Piper Alan | Variante con modulación metálica más marcada, derivada de la demo original; el postprocesado tardó 177 ms para 8,278 s de audio. | Las variantes anteriores no se percibían y se borraron; escuchar la nueva para confirmar que conserve una voz natural. |
| [MeloTTS `EN-BR`](https://github.com/myshell-ai/MeloTTS) | Modelo multilingüe con voz inglesa británica; documentación MIT y afirmación de CPU en tiempo real. | El usuario no la encuentra convincente y queda descartada. La prueba local obtuvo RTF 1,10 y 28,8 s de calentamiento; por petición del usuario se eliminaron pesos y demo (0,616 GiB de caché). |
| [Parler-TTS Mini v1.1](https://huggingface.co/parler-tts/parler-tts-mini-v1.1) | Modelo descargable Apache-2.0 de 0,9B; permite describir por texto timbre, tono, velocidad, pitch y reverberación, sin audio de referencia. Es el candidato nuevo más razonable para probar una voz sintética/robótica. | Pesos descargados y fijados por revisión/checksum; la caché actual medida es 10,719 GiB del límite de 12 GiB tras añadir Piper Alan. El humo CPU tuvo RTF 8,967; falta escucha humana y validación `en-GB`. |
| [Maya1](https://huggingface.co/maya-research/maya1) | Diseño de voz mediante texto, admite descripciones de acento británico y licencia Apache-2.0. | Modelo de 3B; el propio proyecto recomienda GPU de 16 GB o más. La GTX 1080 Ti tiene 11 GB, así que no es candidato adecuado para esta configuración. |
| [ElevenLabs Voice Library](https://elevenlabs.io/voice-library/robot) | Tiene ejemplos de voces de robot/IA y permite explorar estilos. | Es un servicio de generación en la nube, no pesos descargables para inferencia local; las voces/clones no se exportan como modelos. No cumple el requisito offline. |

La prueba de humo de Parler ya se ha generado offline en CPU; su escucha decide
si merece una medición GPU, que queda pendiente para no competir con Qwen por la
VRAM. La generación CPU no es apta para conversación fluida (RTF 8,967). MeloTTS
`EN-BR` se probó aislado en CPU (RTF mediano 1,10; 28,8 s de primer
calentamiento), pero el usuario no la encuentra convincente y se descartó. Se
borraron sus pesos, WAV de demo y clon temporal del código fuente. El usuario
pidió conservar Qwen y Kokoro hasta evaluar sus voces inglesas; Faster-Whisper
mantiene pruebas GPU pendientes.
Chatterbox, sanoTTS `robot` y Maya1 se excluyeron antes de descargar sus pesos.
Al usuario le gusta Piper Alan, pero la modulación DSP anterior no se percibía;
se generó una variante metálica más marcada para escuchar. A petición del usuario
se borraron únicamente cinco WAV rechazados o sustituidos (menos de 2 MB en
total), no sus cachés de modelos.

## Estrategia de descarga y aislamiento

1. Crear un manifiesto versionado con fuente oficial, revisión, licencia,
   tamaño previsto, checksum y ruta de caché por candidato.
2. Reservar como máximo 12 GiB de caché de evaluación fuera del repositorio.
3. Descargar solo los candidatos elegibles, mediante un proceso explícito y
   secuencial; nunca tocar los pesos de producción de Qwen.
4. Instalar cada runtime en un entorno `uv` aislado o proceso separado, con
   versiones bloqueadas.
5. Generar los mismos audios de referencia y recoger métricas comparables.
6. Conservar el ganador y los manifiestos/resultados; eliminar los pesos
   descartados solo con aprobación explícita del usuario.

## Candidatos STT

Faster-Whisper es el primer runtime STT. Se compararán `turbo` y `large-v3`
para español e inglés, empezando por `turbo` por latencia. La configuración GPU
requiere validar CTranslate2, CUDA 12 y cuDNN 9 en Windows en un proceso de
prueba aislado. Si no es estable, se documentará el fallback CPU `int8` antes
de valorar otro runtime.

Se habilitará VAD para eliminar silencio. La futura captura enviará audio mono
PCM/WAV a 16 kHz; el adaptador podrá normalizar otros formatos aceptados.

## Contratos propuestos

| Método y ruta | Entrada | Salida |
| --- | --- | --- |
| `POST /api/v1/transcriptions` | archivo de audio, idioma opcional | texto, idioma detectado, duración y métricas STT |
| `POST /api/v1/speech` | texto, idioma, voz opcional del servidor | `audio/wav` y metadatos de síntesis |

El cliente no podrá indicar rutas, URLs de modelos, parámetros arbitrarios ni
una referencia de voz. La selección de modelo y voz será configuración del
servidor.

## Criterios de aceptación

El protocolo completo está en `../evaluations/milestone-2-voice-benchmark.md`.
La selección final requiere:

1. TTS comprensible y natural en ambos idiomas, valorado por el usuario con al
   menos 4/5 para la voz elegida; la muestra en español debe sonar a español
   castellano de España (`es-ES`), no solo a español genérico.
2. TTS con primer audio p50 inferior a 1 segundo para una frase corta y RTF
   menor que 1 en frases normales.
3. STT que transcriba las frases de referencia sin errores graves de idioma,
   nombres, números o puntuación, y complete una frase de 10 segundos en menos
   de 2 segundos tras calentar el modelo.
4. Ningún modelo debe provocar OOM, caída del proceso ni afectar a Qwen cuando
   se aplique la política de serialización.
5. Evidencia de licencias, tamaños, hashes y versiones en el informe.
6. Pruebas automatizadas para contratos, selección de idioma, errores seguros y
   adaptadores falsos.

## Decisiones confirmadas

- No hay preferencia inicial de voz masculina o femenina; la selección será por
  naturalidad y adecuación a ALDEN.
- Se permite una voz distinta por idioma si es la opción de mejor calidad.
- El cliente usará el dispositivo de entrada predeterminado de Windows, ya sea
  integrado o externo conectado. La UI futura permitirá cambiarlo.
- El límite máximo aceptable para iniciar audio y completar una transcripción
  corta es de 2 segundos; el objetivo p50 de TTS sigue siendo inferior a 1
  segundo.
- Los audios de uso no se persistirán. Los audios sintéticos de evaluación se
  conservarán solo fuera del repositorio para la escucha y comparación.
- Se aprobó una evaluación secuencial con un presupuesto de caché de hasta 12
  GiB, después de comprobar el espacio libre, para no poner en riesgo la
  estabilidad del equipo. Las demos sintéticas se conservan fuera del
  repositorio.
