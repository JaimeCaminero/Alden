# ALDEN V1 — Protocolo de benchmark de modelo local

**Estado:** Ejecutado; configuración aceptada para M1  
**Fecha:** 2026-10-04

## Propósito

Seleccionar un runtime, modelo y cuantización locales para Milestone 1 mediante
mediciones reproducibles, no por impresiones o comparativas de terceros.

## Entorno que se debe registrar

- Windows 11, versión y compilación.
- CPU Intel i5-13400F; RAM 32 GB.
- NVIDIA GTX 1080 Ti, VRAM detectada, versión de driver y versión CUDA.
- Versión y binario de `llama.cpp`/runtime.
- Modelo, origen verificable, licencia, cuantización, tamaño de archivo,
  contexto, capas offloaded a GPU y parámetros de generación.

## Conjunto mínimo de prompts

- 5 conversaciones cotidianas cortas en español de España.
- 5 conversaciones cotidianas cortas en inglés británico.
- 5 preguntas de razonamiento o explicación multietapa, repartidas entre ambos
  idiomas.
- 5 peticiones largas: resumen, redacción, análisis o planificación sencilla.

No incluir datos personales, credenciales ni documentos privados en el conjunto
versionado.

## Medidas por ejecución

| Medida | Definición |
| --- | --- |
| TTFT | Milisegundos entre el envío de la petición y el primer token recibido. |
| Velocidad | Tokens generados por segundo tras el primer token. |
| Latencia total | Milisegundos hasta el último token. |
| VRAM/RAM | Pico observado durante generación. |
| Estabilidad | Errores, timeouts, respuestas truncadas o cambio de idioma no pedido. |
| Calidad | Valoración humana de 1–5 para utilidad, coherencia y lengua. |

## Criterio inicial de selección

Seleccionar la configuración que cumpla los objetivos de la especificación y
ofrezca la mejor calidad media en español e inglés. Si ninguna alcanza los
objetivos, registrar los resultados y revisar la cuantización, tamaño de modelo
o el objetivo antes de implementar el proveedor definitivo.

## Ejecución registrada

- Fecha: 2026-10-04.
- Equipo: Windows 11, Intel i5-13400F, 32 GB RAM, NVIDIA GTX 1080 Ti (11.264
  MiB VRAM), driver 581.63.
- Runtime: `llama.cpp` 0.5.0-dev, build 11382, commit `11fe02151`, binario
  Windows x64 CUDA 12.4.
- Modelo: `Qwen/Qwen3-8B-GGUF:Q4_K_M`; GGUF de 5.021.827.072 bytes, licencia
  Apache-2.0, contexto 4.096, `-ngl 99`.
- Generación: `enable_thinking=false`, temperatura 0,2 y máximo 256 tokens.
- VRAM observada tras la carga: 6.191 MiB.

| Muestra | TTFT p50 | Velocidad p50 | Latencia total p50 |
| --- | ---: | ---: | ---: |
| 20 prompts versionados | 137 ms | 41,75 tokens/s | 1.988 ms |

No se produjeron timeouts, errores, agotamiento del límite de salida ni cambio
de idioma en la ejecución final. La evaluación manual técnica considera la
calidad útil para conversación cotidiana en ambos idiomas. Se observó un error
factual en una pregunta sobre zona horaria Madrid–Reino Unido; por tanto el
modelo queda aceptado para conversación local, no para decisiones sensibles ni
automatizaciones sin una evaluación específica adicional.

El ejecutor reproducible y los 20 prompts están en
`scripts/benchmark_local_model.py`.
