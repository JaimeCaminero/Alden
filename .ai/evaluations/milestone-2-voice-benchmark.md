# ALDEN V1 — Protocolo de evaluación de voz local

**Estado:** En curso; selección final pendiente<br>
**Fecha:** 2026-10-04

## Propósito

Evaluar los candidatos TTS propuestos y las alternativas incorporadas, además
de dos tamaños de Faster-Whisper, en el equipo objetivo. El filtro de
elegibilidad puede excluir un candidato antes de descargarlo si contradice el
alcance o no tiene un runtime local reproducible. La evaluación combina
métricas automáticas con escucha humana: la naturalidad de una voz no puede
decidirse solo con tiempo de inferencia.

## Manifiesto de candidatos

| ID | Runtime/modelo | Idiomas objetivo | Licencia esperada | Estado |
| --- | --- | --- | --- | --- |
| TTS-01 | Kokoro-82M | `en-gb` | Apache-2.0 | Prueba de humo superada en inglés; descartada para `es-ES` por acento percibido |
| TTS-02 | Qwen3-TTS 0.6B CustomVoice | español, inglés | Apache-2.0 | Muestra CPU lenta; usuario descarta su español por acento latinoamericano; inglés británico no evaluado |
| TTS-03 | Chatterbox Multilingual V3 | español, inglés | Verificar pesos y código | Excluido: el flujo documentado requiere audio de referencia, incompatible con la exclusión de clonación de voz |
| TTS-04 | Piper + voces seleccionadas | `es_ES`, `en_GB` | GPL-3.0 runtime; licencia individual de cada voz | `sharvard` es la favorita provisional del usuario; comparar candidatos restantes |
| TTS-05 | sanoTTS `robot` | inglés estadounidense, estilo robótico | GPL-3.0 | No se rechazó por calidad: el artefacto no está empaquetado para el runtime Python y es `en-US`; no hay evaluación auditiva ni métricas publicadas para esa voz |
| TTS-06 | Parler-TTS Mini v1.1 | inglés; diseño sintético/robótico | Apache-2.0 | Muestra CPU generada; escucha del usuario y validación `en-GB` pendientes; RTF CPU 8,967 |
| TTS-07 | Piper `en_GB-alan-medium` | inglés británico RP | MIT artefacto; runtime GPL-3.0; licencia de datos por verificar | Al usuario le gusta; voz inglesa favorita provisional; CPU RTF 0,111 |
| TTS-08 | eSpeak NG `en-gb-x-rp` | inglés británico RP, estilo robótico | GPL-3.0 | El usuario la encuentra demasiado artificial para el matiz deseado; se conserva solo como referencia. CPU RTF 0,026 |
| TTS-09 | MeloTTS `EN-BR` | inglés británico | MIT | Humo CPU: RTF mediano 1,10; 7,54 s para 6,85 s de audio. El usuario no la encuentra convincente; modelo, demo y clon temporal del código fuente eliminados. |
| STT-01 | Faster-Whisper `turbo` | español, inglés | MIT | CPU probado; transcribe bien, no alcanza latencia objetivo; GPU pendiente |
| STT-02 | Faster-Whisper `large-v3` | español, inglés | MIT | CPU probado; más lento que `turbo`; GPU pendiente |

Para cada candidato descargado se registra: URL oficial, revisión, tamaño,
hash, licencia del código, licencia de los pesos y licencia de cada voz.

sanoTTS `robot` no se descartó por sonar mal: todavía no se ha escuchado ni
medido. La ficha oficial distingue que el paquete Python sí existe para otras
voces, pero `robot` aparece como modelo de 567 k parámetros, int8 para ESP32-S3,
no empaquetado en la descarga de voces; además es inglés estadounidense. Eso lo
deja fuera del requisito `en-GB` y sin una ruta soportada de ejecución Python en
el PC. Véanse la [ficha de voces](https://huggingface.co/ampixa/sanoTTS) y el
[README del runtime](https://github.com/Ampixa/sanoTTS/blob/master/README.md).

### Alternativas investigadas para la voz inglesa

La investigación no selecciona por sí sola una voz; hace falta generar y
escuchar muestras con el mismo texto:

| Candidato | Ajuste potencial | Riesgo/estado |
| --- | --- | --- |
| [Piper `en_GB-alan-medium`](https://huggingface.co/rhasspy/piper-voices/tree/v1.0.0/en/en_GB/alan/medium) | Modelo ONNX local de 63,2 MB; metadatos `en_GB`/RP y RTF medido 0,111 en CPU. | La voz es apta por región y latencia; la impresión de mayordomo depende de la escucha. Licencia del dataset pendiente de verificar. |
| [eSpeak NG RP](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages/gmw/en.md) | Voz formántica `en-gb-x-rp`, sin modelo descargable; RTF medido 0,026 en CPU. | Sirve como referencia robótica muy rápida, pero no como voz neural natural. |
| [MeloTTS `EN-BR`](https://github.com/myshell-ai/MeloTTS) | Voz británica neural; proyecto MIT y afirma tiempo real en CPU. | El usuario no la encuentra convincente y se descarta. La prueba con seis hilos obtuvo RTF 1,10; por petición del usuario se eliminaron sus pesos, demo y clon temporal de código. |
| [Parler-TTS Mini v1.1](https://huggingface.co/parler-tts/parler-tts-mini-v1.1) | 0,9B, Apache-2.0, generación local por Transformers. Su descripción textual controla pitch, velocidad, reverberación y rasgos de voz, sin audio de referencia; se puede ensayar una voz de IA sintética y monótona. | Pesos oficiales: 3.751.321.772 bytes; SHA-256 registrado en el manifiesto. La caché era 10,66 GiB tras Parler y ahora mide 10,719 GiB tras añadir Alan, por debajo del límite de 12 GiB. La prueba CPU obtuvo RTF 8,967; aún falta escucharla. El acento `en-GB` no se puede dar por válido solo por la descripción: un issue del [repositorio oficial](https://github.com/huggingface/parler-tts/issues/153) también señala esta limitación. |
| [Maya1](https://huggingface.co/maya-research/maya1) | Apache-2.0; diseña voces mediante descripción, incluye ejemplos británicos y admite estilo/emoción sin audio de referencia. | 3B y BF16; el proyecto indica 16 GB o más de VRAM. La GTX 1080 Ti tiene 11 GB, así que no se propone para este equipo. |
| [ElevenLabs Robot Voice Library](https://elevenlabs.io/voice-library/robot) | La referencia comercial compartida por el usuario ofrece estilos robóticos convincentes para escuchar como objetivo estético. | No es un modelo local descargable: se usa mediante el servicio/API, y ElevenLabs indica que los modelos de voz no se exportan como archivos independientes ([documentación](https://elevenlabs.io/docs/help-center/product/voices/voice-cloning/can-i-export-my-voice-clones)). No cumple el requisito offline. |

La prueba de humo de Parler se completó en un entorno Python 3.12 aislado,
con PyTorch CPU 2.14.1 y Transformers 4.46.1. No se usó GPU ni se detuvo el
servidor Qwen. El usuario debe escuchar la muestra antes de decidir si merece
una medición GPU; la latencia CPU no es apta para conversación fluida. MeloTTS
`EN-BR` también se ejecutó en un contenedor CPU aislado, fijando revisión del
código y pesos: RTF mediano 1,10, carga 6,140 s y calentamiento 28,821 s. El
usuario no la encuentra convincente; se borraron los pesos, la demo y el clon
temporal del código fuente. Qwen y Kokoro se conservan hasta probar sus voces
inglesas, según indicó el usuario. A
petición del usuario se eliminaron los WAV rechazados/sustituidos de eSpeak,
Kokoro español, Qwen español y las dos primeras variantes DSP de Alan. El
usuario ha escuchado Piper Alan y le gusta; queda como favorita provisional para
inglés. eSpeak NG resultó demasiado artificial para el efecto buscado.

Chatterbox tampoco se descargará en este hito: el flujo multilingüe documentado
usa audio de referencia para fijar la voz, mientras la clonación está excluida
del alcance ([implementación oficial](https://github.com/resemble-ai/chatterbox/blob/master/src/chatterbox/mtl_tts.py)).

## Corpus TTS

Sintetizar exactamente los mismos textos con cada voz:

- 10 frases cortas de conversación en español de España.
- 10 frases cortas en inglés británico.
- 5 respuestas con números, fechas, siglas y puntuación.
- 5 respuestas de 80–150 palabras, segmentadas por frase.

No incluir datos personales, voces de terceros, credenciales ni documentos
privados. Guardar audios de evaluación fuera del repositorio y versionar solo
el texto de prueba y las métricas.

### Métricas TTS

| Métrica | Definición |
| --- | --- |
| TTFB de audio | Tiempo hasta el primer bloque reproducible. |
| RTF | Duración de síntesis dividida por duración del audio; menor que 1 es tiempo real. |
| Duración | Duración final de audio y velocidad efectiva de habla. |
| CPU/RAM/VRAM | Pico observado por proceso. |
| Estabilidad | Errores, ruido, silencios, repeticiones y cortes. |
| Naturalidad | Valoración del usuario 1–5. |
| Pronunciación | Valoración del usuario 1–5 para cada idioma. |

El usuario escuchará archivos identificados por un código ciego cuando sea
posible. Elegirá la voz tras comparar al menos tres frases cortas y dos largas
por idioma.

## Corpus STT

Grabar 20 muestras por idioma usando el micrófono habitual: frases cortas,
frases largas, números, fechas, siglas y una frase con ruido ambiental moderado.
Guardar una transcripción de referencia manual. Los audios no se versionan.

### Métricas STT

| Métrica | Definición |
| --- | --- |
| WER/CER | Comparación con la transcripción de referencia. |
| Latencia | Tiempo desde archivo completo hasta texto final. |
| RTF | Tiempo de transcripción dividido por duración del audio. |
| Idioma | Detección correcta o idioma fijado por el cliente. |
| Estabilidad | Errores, cuelgues y consumo pico. |

## Secuencia de ejecución

1. Registrar Windows, driver NVIDIA, VRAM libre, CPU, RAM y versiones de
   Python/CUDA/CTranslate2.
2. Ejecutar una petición de calentamiento que no se mida.
3. Ejecutar el corpus completo tres veces por candidato, una ejecución por vez.
4. Registrar p50 y p95, no solo la media.
5. Verificar que Qwen vuelve a responder después de cada prueba GPU.
6. Escuchar los resultados TTS y registrar la valoración del usuario.

## Informe de selección

El informe final incluirá una tabla de puntuación 1–5 ponderada: naturalidad
35 %, pronunciación 25 %, latencia 20 %, estabilidad 10 % y uso de recursos 10
%. Una puntuación no compensa un problema de licencia, privacidad o estabilidad.

## Progreso de ejecución

### TTS-01 — Kokoro-82M

Evaluado el 2026-10-04 en un entorno aislado de Python 3.12 con la revisión
`dfb907a02bba8152ca444717ca5d78747ccb4bec` del repositorio oficial y pesos
almacenados fuera del repositorio. Se instaló eSpeak NG 1.52.0 para el fonemizado
en español.

| Voz | Texto de humo | Audio | Síntesis | RTF | Resultado |
| --- | --- | ---: | ---: | ---: | --- |
| `bm_fable` (`en-gb`) | "Good evening. I am ALDEN, your local assistant." | 4,025 s | 2,136 s | 0,531 | Correcto; más rápido que tiempo real en CPU. |
| `em_alex` (`es`) | "Buenas noches. Soy ALDEN, tu asistente local." | 3,150 s | 3,186 s | 1,011 | Correcto; prácticamente tiempo real en CPU. |

Los dos WAV de escucha se conservan fuera del repositorio, en
`%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\kokoro`. Falta el corpus
completo, las tres repeticiones y la valoración de naturalidad/pronunciación por
el usuario antes de seleccionar el candidato.

### Requisito de acento `es-ES`

El usuario escuchó `em_alex` de Kokoro y la muestra de Qwen3-TTS `Ryan`; percibió
ambas como latinoamericanas y las descarta para `es-ES`. La etiqueta `Spanish`
de Kokoro no especifica región. En Qwen3-TTS, la instrucción textual de acento
peninsular no produjo el resultado requerido en esta muestra. La candidata
española que queda mejor posicionada es Piper, cuyas fichas indican `Spanish,
Spain`. Una voz etiquetada únicamente como `es` no supera este criterio. Qwen3
solo podría seguir evaluándose para inglés británico; ese idioma aún no se ha
probado con este modelo.

### TTS-04 — Piper `es_ES`

Pruebas de humo realizadas el 2026-10-04 con Piper `piper-tts` 1.8.0 y voces
fijadas a `rhasspy/piper-voices` v1.0.0. Ambas fichas declaran `Spanish, Spain`;
los artefactos descargados coinciden con sus SHA-256 publicados.

| Voz | Texto de humo | Audio | Inicialización | Síntesis | RTF | Resultado |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `es_ES-davefx-medium` | "Buenas noches. Soy ALDEN, tu asistente local." | 2,879 s | 3,688 ms | 358 ms | 0,124 | Generación correcta en CPU; no es la favorita provisional. |
| `es_ES-sharvard-medium` | Mismo texto | 2,798 s | 3,523 ms | 363 ms | 0,130 | Generación correcta; favorita provisional del usuario. |

La grabación se conserva fuera del repositorio en
`%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\piper`. Piper
usa runtime GPL-3.0. Los metadatos de los artefactos ONNX indican MIT; la ficha
de `davefx` indica dataset CC0 y la de `sharvard` CC BY 3.0. Las licencias quedan
diferenciadas por voz en el manifiesto. Estas pruebas validan generación y
rendimiento, no naturalidad ni aceptación final del acento por el usuario.

El usuario ha escuchado las muestras y prefiere `sharvard` por ahora. Se registra
como favorita provisional, no como selección final. Queda pendiente compararla
con más frases y con la voz inglesa; la naturalidad y pronunciación aún no se
han puntuado formalmente.

### TTS-02 — Qwen3-TTS 0.6B CustomVoice

Prueba de humo realizada el 2026-10-04 con `qwen-tts` 0.1.1, PyTorch 2.14.1
CPU y Transformers 4.57.3 en Python 3.12. Se utilizó el speaker `Ryan` (voz
nativa inglesa) con una instrucción explícita de acento castellano peninsular.
El usuario escuchó la muestra y la percibió como latinoamericana, por lo que
Qwen3-TTS queda descartado para el objetivo `es-ES`. La prueba no determina si
alguna otra configuración produce castellano; no se seguirá invirtiendo tiempo
en esa vía salvo que el usuario quiera reconsiderarla. El uso para inglés
británico sigue sin evaluarse.

| Texto de humo | Audio | Inicialización* | Síntesis CPU | RTF | Resultado |
| --- | ---: | ---: | ---: | ---: | --- |
| "Buenas noches. Soy ALDEN, tu asistente local. Mañana revisaré tu agenda y te diré qué tareas requieren atención." | 9,760 s | 43,647 ms | 93,288 ms | 9,558 | Sintetiza; demasiado lento en CPU para tiempo real. |

\*La inicialización incluye la primera descarga de pesos y no representa un
arranque con caché caliente. La GPU no se probó: `llama-server` mantenía unos
6,5 GiB ocupados en la GTX 1080 Ti durante esta ejecución. Tras el rechazo de
la voz española no se justifica medirla en GPU para `es-ES`; solo se reabriría
si una evaluación de inglés británico la mantiene como candidata. La muestra
escuchada está en
`%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\qwen3-tts`.

### TTS-06 — Parler-TTS Mini v1.1

Prueba de humo realizada en Windows con entorno Python 3.12 aislado, el runtime
oficial `parler-tts` fijado al commit `d108732cd57788ec86bc857d99a6cabd66663d68`,
PyTorch 2.14.1 CPU y Transformers 4.46.1. El modelo está fijado a la revisión
`fbb2dd281092c5b414ef29cf9d8895f386f1feef`; checksum y tokenizer auxiliar
constan en el manifiesto. Se generó sin red una descripción de voz masculina,
británica, grave, pausada, casi monótona y ligeramente metálica.

| Texto de humo | Audio | Inicialización* | Síntesis CPU | RTF | Resultado |
| --- | ---: | ---: | ---: | ---: | --- |
| "Good evening. I am ALDEN, your local assistant. I can help organise your day and answer questions. Shall we begin?" | 7,047 s | 18,109 ms | 63,195 ms | 8,967 | Generación correcta; escucha y aceptación del acento `en-GB` pendientes. |

La muestra está fuera del repositorio en
`%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\parler\\parler-en-gb-robot-smoke-masked.wav`.
El proceso fue CPU-only y offline. La GPU no se midió porque el servidor Qwen
seguía ocupando VRAM. La latencia CPU es unas nueve veces el tiempo real; solo
conviene probarla en GPU si el usuario aprueba primero el timbre y la
pronunciación. Parler permite diseñar un sonido sintético mediante texto, pero
esta prueba no demuestra por sí misma que la voz resultante sea británica o
robótica de forma convincente.

\*Inicialización con pesos locales ya descargados; no incluye descarga.

### TTS-07 — Piper `en_GB-alan-medium`

Prueba CPU realizada en Windows con Piper `piper-tts` 1.8.0. El modelo ONNX
oficial pesa 63.201.294 bytes (SHA-256
`0a309668932205e762801f1efc2736cd4b0120329622adf62be09e56339d3330`). Sus
metadatos declaran `en_GB` y usan el código fonético `en-gb-x-rp`. Se empleó el
mismo texto que en la demo de Parler.

| Audio | Carga fría del modelo | Síntesis | RTF | Resultado |
| ---: | ---: | ---: | ---: | --- |
| 8,278 s | 4.897 ms | 918 ms | 0,111 | WAV generado en CPU; al usuario le gusta el timbre. Favorita provisional en inglés. |

La demo original está fuera del repositorio en
`%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\piper\\en-gb-alan-butler-demo.wav`.
La carga de 4,897 ms ocurre al cargar el modelo; en el servicio de ALDEN deberá
mantenerse cargado para que no se repita por cada frase. El tiempo medido es
generación del WAV completo, no TTFB de streaming. El repositorio publica la
voz bajo MIT; el modelo card remite la licencia del conjunto de entrenamiento
a su fuente, que debe confirmarse antes de adopción.

### Procesado de voz — Alan con matiz tecnológico

Como al usuario le gusta Alan pero eSpeak NG le resulta excesivamente artificial,
se crearon dos tratamientos DSP reversibles sobre el mismo WAV de Piper, sin
descargar ni cargar otro modelo. Ambos conservan la voz original y añaden un
realce de presencia y una modulación de amplitud muy leve; el segundo suma una
reflexión corta de bajo nivel.

| Variante | Procesado añadido | Tiempo CPU | RTF | Escucha |
| --- | --- | ---: | ---: | --- |
| `metallic-strong` | EQ +2,8 dB a 2,85 kHz; modulación 10 % a 54 Hz; capa de ring-mod 16 % a 68 Hz; reflexión 6 % a 15 ms | 177 ms | 0,021 | Pendiente del usuario; las variantes anteriores no se percibían y sus WAV se borraron |

Los archivos están en `%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\piper\\processed`.
El script reproducible es `scripts/voice_evaluation/process_robotic_voice.py`.
Estos tiempos corresponden al postprocesado del WAV completo, no a una prueba
de TTFB con procesamiento por bloques.

### Prosodia — comparación `noise_w_scale` de Piper Alan

Se generó la misma frase con el entorno aislado `piper-tts 1.8.0` y la voz
`en_GB-alan-medium`. La variante base usó los valores del JSON de la voz
(`noise_scale=0.667`, `length_scale=1.0`, `noise_w=0.8`); las otras dos
modificaron únicamente `noise_w_scale` a `0.9` y `1.0`.

Frase: “Good Night Sir. How May I help you in this wonderful night?”

| Variante | `noise_w_scale` | Audio | Síntesis | RTF | Escucha |
| --- | ---: | ---: | ---: | ---: | --- |
| `default` | 0.8 (modelo) | 3,820 s | 429 ms | 0,112 | Referencia; sin diferencia perceptible frente a las variantes |
| `noise-w-0.9` | 0.9 | 3,924 s | 290 ms | 0,074 | El usuario no aprecia una diferencia relevante |
| `noise-w-1.0` | 1.0 | 3,994 s | 281 ms | 0,070 | El usuario no aprecia una diferencia relevante |

El generador reproducible es `scripts/voice_evaluation/compare_piper_noise_w_scale.py`.
Los WAV se guardan fuera del repositorio bajo
`%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\piper\\noise-w-scale`.
Todas las demás opciones quedan en sus valores predeterminados; `noise_w_scale`
puede variar la duración de fonemas, no asignar énfasis o una curva de tono a
palabras concretas. La síntesis de la primera muestra incluye el coste de la
primera inferencia (posible calentamiento); estos tiempos no deben interpretarse
como que aumentar `noise_w_scale` acelera la generación. Se conserva el valor
predeterminado `0.8`; esta opción no se considera útil para lograr una entonación
perceptiblemente más expresiva en Alan.

### TTS-09 — MeloTTS `EN-BR`

Prueba de humo CPU aislada en Docker Desktop, sin GPU ni cambios a los
contenedores de ALDEN. Se fijaron MeloTTS al commit
`209145371cff8fc3bd60d7be902ea69cbdb7965a`, el checkpoint
`myshell-ai/MeloTTS-English` a `bb4fb7346d566d277ba8c8c7dbfdf6786139b8ef`,
Python 3.10.22, PyTorch CPU 2.5.1 y seis hilos. La prueba usó una ruta local al
diccionario ligero `unidic_lite` porque Melo importa su limpiador japonés incluso
para la voz inglesa; también requirió el recurso `averaged_perceptron_tagger_eng`
de NLTK. Estos ajustes pertenecen al contenedor temporal de evaluación, no a
la aplicación ALDEN.

| Audio | Carga del modelo | Primer calentamiento | Síntesis medidas | Mediana | RTF mediano | Resultado |
| ---: | ---: | ---: | --- | ---: | ---: | --- |
| 6,853 s | 6.140 ms | 28.821 ms | 7.537 / 8.199 / 5.201 ms | 7.537 ms | 1,10 | CPU cerca de tiempo real, pero más lenta que la reproducción si se espera al WAV completo; escucha de naturalidad y acento pendiente. |

La demo se guardó en
`%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\melotts\\en-br-melotts-smoke.wav`;
tras escucharla, el usuario decidió que Melo no le convence y pidió borrarla,
junto con el checkpoint de 207.860.748 bytes y el resto de su caché (661.513.692
bytes). La caché global llegó a 12.170.449.596 bytes (11,33 GiB); tras retirar
Melo queda en 11.508.935.904 bytes (10,72 GiB), dentro del límite de 12 GiB.
No se midió TTFB ni streaming por fragmentos. La documentación oficial declara
CPU en tiempo real, pero la prueba local de generación completa no alcanzó esa
velocidad sostenidamente.

### TTS-08 — eSpeak NG `en-gb-x-rp`

Prueba CPU realizada con eSpeak NG 1.52.0, ya instalado en Windows. Se usó la
voz Received Pronunciation con velocidad 145 palabras/minuto, pitch 35 y
amplitud 160; no se descargaron pesos. El generador reproducible está en
`scripts/voice_evaluation/run_espeak_ng_smoke.py`.

| Audio | Tiempo total, incluido arranque del proceso | RTF | Resultado |
| ---: | ---: | ---: | --- |
| 9,173 s | 243 ms | 0,026 | El usuario la encuentra demasiado artificial para el matiz deseado. |

La demo se generó originalmente en
`%USERPROFILE%\\.local\\alden\\voice-evaluation\\outputs\\espeak\\en-gb-rp-robot-demo.wav`,
pero se eliminó a petición del usuario junto a las otras muestras rechazadas.
El usuario la encuentra demasiado artificial para la identidad buscada; se
retira como candidata de voz y se conserva solo como referencia de síntesis
robótica extrema. La medición mide un archivo completo; una integración
conversacional deberá medir además el primer bloque de audio reproducible.

### STT-01 — Faster-Whisper `turbo`

Evaluado con Faster-Whisper 1.2.1, CTranslate2 4.8.2, PyAV 18.0.0 y CPU `int8`
en 10 hilos. Se fijó PyAV a 18.0.0 porque Faster-Whisper 1.2.1 pasa a
`av.open` un argumento que PyAV 18.1 y 19 retiraron. Se usaron audios TTS
sintéticos en español e inglés, no grabaciones de micrófono.

| Idioma/audio | Calentamiento | p50 | p95 | RTF p50 | Resultado de transcripción |
| --- | ---: | ---: | ---: | ---: | --- |
| Español, 11,517 s | 9,672 ms | 9,446 ms | 9,463 ms | 0,82 | Texto correcto; representó “cinco” como “5”. |
| Inglés, 4,025 s | 8,399 ms | 8,123 ms | 8,128 ms | 2,018 | "Good evening, I am ALDEN, your local assistant." |

La precisión de estas dos muestras es buena, pero CPU no cumple el criterio de
menos de 2 s para transcribir 10 s de voz. Los pesos turbo (modelo
`large-v3-turbo`, licencia MIT) se descargaron de
`dropbox-dash/faster-whisper-large-v3-turbo` y ocupan aproximadamente 1,51 GiB.

### STT-02 — Faster-Whisper `large-v3`

Prueba CPU `int8`, 10 hilos, sobre la misma muestra española de 11,517 s. La
primera inicialización tardó 49,232 ms e incluye la descarga inicial de pesos;
el calentamiento tardó 14,374 ms.

| p50 | p95 | RTF p50 | Resultado |
| ---: | ---: | ---: | --- |
| 14,013 ms | 14,075 ms | 1,217 | Mismo contenido reconocido que `turbo`, sin mejora observable en esta muestra. |

La prueba de GPU queda pendiente. `llama-server` estaba usando unos 6,5 GiB de
los 11 GiB de VRAM; no se cargó Whisper en paralelo para evitar competir con el
LLM. El criterio de latencia STT sigue sin demostrarse hasta medir GPU con la
gráfica libre.
