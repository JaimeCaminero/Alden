# ADR 0014: Estilo conversacional y prosodia TTS

**Estado:** Aceptada<br>
**Fecha:** 2026-10-04

## Contexto

ALDEN debe sonar cortés, sereno y competente, con el aire de un asistente
personal refinado. El usuario también quiere una entonación menos monótona. Son
problemas relacionados, pero distintos: el LLM decide cómo redactar; el TTS
convierte ese texto en voz y determina su prosodia acústica.

## Decisión

- El prompt base define una personalidad cálida, educada, serena, pulida y
  discreta. Evita servilismo, halagos repetitivos, familiaridad forzada y el uso
  constante de tratamientos como “señor” o “sir”. Puede usar humor seco y sutil
  solo cuando encaje.
- ALDEN no imita la voz, las frases distintivas ni afirma ser un personaje de
  ficción. Debe hablar con honestidad sobre sus capacidades, incertidumbre y
  acciones realizadas.
- Las respuestas ordinarias se redactan para que resulten naturales tanto
  leídas como escuchadas: frases conectadas, puntuación con pausas naturales y
  poco marcado innecesario.
- Se mantiene Piper Alan como voz provisional inglesa. La configuración
  ordinaria de Piper permite variar velocidad y aleatoriedad global, pero no
  dirigir de forma semántica el tono o el énfasis de cada palabra. No se
  cambiarán parámetros acústicos a ciegas: se compararán muestras controladas
  antes de adoptarlos.

## Alternativas consideradas

- Copiar directamente la personalidad de Jarvis — se rechaza; se describen
  cualidades generales sin imitar frases ni voz de un personaje.
- Subir los parámetros de variabilidad de Piper sin evaluación auditiva — se
  rechaza porque puede alterar la calidad sin proporcionar control fiable de
  énfasis o emoción.
- Sustituir inmediatamente Piper por un TTS expresivo más pesado — se aplaza
  hasta comparar calidad, latencia y requisitos de hardware.

## Consecuencias

- El prompt predeterminado y `.env.example` reflejan este estilo. Una variable
  `ALDEN_SYSTEM_PROMPT` definida en el `.env` local sigue teniendo prioridad y
  debe actualizarse o eliminarse para usar el nuevo predeterminado.
- Las instrucciones pueden mejorar la redacción y las pausas sugeridas, pero no
  garantizan una curva de entonación concreta en el audio de Piper.
- La voz española `es-ES` continúa pendiente de selección.

## Validación

Las siguientes pruebas de voz compararán las mismas frases con la configuración
por defecto y las variantes de Piper, evaluando naturalidad, inteligibilidad,
latencia y percepción de entonación antes de fijar parámetros. El 2026-10-05
se generaron tres muestras de la frase de referencia con `noise_w_scale=0.8`
(valor del modelo), `0.9` y `1.0`. El usuario no notó una diferencia
perceptible, por lo que se conserva el valor predeterminado; cualquier ajuste
posterior requerirá una mejora audible y validada.
