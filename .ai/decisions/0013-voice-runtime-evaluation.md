# ADR 0013: Evaluación aislada de runtimes de voz

**Estado:** Aceptada para evaluación<br>
**Fecha:** 2026-10-04

## Contexto

ALDEN necesita TTS natural y STT de micrófono para español de España e inglés
británico, con ejecución local en una GTX 1080 Ti de 11 GB. La calidad de voz,
los requisitos de VRAM y las licencias difieren significativamente entre
modelos; elegir uno solo por popularidad sería una decisión difícil de revertir.

## Decisión propuesta

Evaluar de forma controlada Kokoro-82M, Qwen3-TTS 0.6B, Piper y Parler-TTS,
además de filtrar Chatterbox Multilingual V3 y sanoTTS. Para la alternativa
inglesa también se incorpora Piper `en_GB-alan-medium`; eSpeak NG RP se conserva
como referencia de síntesis robótica extrema, no como voz objetivo. Se probarán
efectos DSP ligeros y reversibles sobre Alan antes de añadir otro modelo. MeloTTS
queda como candidato documentado pendiente de ejecución. Faster-Whisper `turbo`
y `large-v3` se evalúan para STT. Cada runtime se instala y ejecuta en
aislamiento, con un manifiesto de descarga y un benchmark común.

Kokoro será el primer candidato que se pruebe, no el seleccionado de forma
anticipada. La elección final requerirá resultados medidos y escucha explícita
del usuario.

## Consecuencias

- Se consumirá espacio temporal de disco y tiempo de descarga, acotados por un
  presupuesto máximo de caché de evaluación de 12 GiB.
- Se evita contaminar el entorno de producción de ALDEN con dependencias de
  evaluación incompatibles.
- TTS se evaluará primero en CPU; STT y Qwen se serializarán en GPU hasta
  demostrar que la coexistencia es estable.
- No se habilitará clonación de voz ni se almacenarán grabaciones de usuario.
- sanoTTS se mantiene como candidato de evaluación GPL-3.0 y de inglés
  estadounidense; no se adoptará como voz `en_GB` sin una decisión explícita.

## Validación

El protocolo, criterios y corpus se definen en
`../evaluations/milestone-2-voice-benchmark.md`. Esta ADR solo pasará a
aceptada cuando se seleccione un TTS, una voz por idioma y una configuración STT
con resultados reproducibles.

## Observaciones de escucha

- El usuario prefiere Piper Alan provisionalmente para inglés.
- El usuario encuentra eSpeak NG demasiado artificial para el matiz de IA
  buscado; se retira como voz candidata.
- Se generaron dos procesados sutiles de Alan, pendientes de escucha, para
  conservar una voz normal y añadirle una textura tecnológica ligera.
