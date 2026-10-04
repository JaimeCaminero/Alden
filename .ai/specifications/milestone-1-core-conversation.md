# ALDEN V1 — Milestone 1: Conversación local por texto

**Estado:** Implementada y validada localmente; pendiente de CI remoto  
**Fecha:** 2026-10-04
**Depende de:** Milestone 0 completado

## 1. Objetivo

Entregar la primera interacción útil de ALDEN: conversación textual continua,
local y offline, mediante una API HTTP con respuestas en streaming y sesiones
persistentes. El diseño debe desacoplar el backend de ALDEN del runtime y del
modelo LLM concretos.

## 2. Contexto confirmado

- Sistema objetivo: Windows 11, Intel i5-13400F, 32 GB RAM y NVIDIA GTX 1080
  Ti con 11 GB de VRAM.
- ALDEN funciona localmente y sin depender de un servicio cloud en este hito.
- Idiomas iniciales: español de España e inglés británico.
- El backend de ALDEN utiliza Python 3.14, FastAPI y PostgreSQL.

## 3. Alcance

### Incluido

- Crear y recuperar sesiones de conversación persistentes.
- Enviar un mensaje de texto a una sesión.
- Generar una respuesta con un LLM local.
- Transmitir la respuesta mediante Server-Sent Events (SSE), sin esperar a que
  termine la generación completa.
- Persistir mensajes de usuario y asistente, incluido el resultado final de una
  respuesta interrumpida o fallida cuando sea posible.
- Interfaz de proveedor LLM independiente de un runtime concreto.
- Una primera implementación local del proveedor, seleccionada por benchmark.
- Metadatos por generación: identificador de sesión, modelo, proveedor,
  duración total, tiempo hasta el primer token y tokens si el runtime los
  proporciona.
- Pruebas automatizadas de contratos HTTP, persistencia, streaming y errores.
- Evaluación reproducible del runtime/modelo local elegido.

### Excluido explícitamente

- Voz, STT, TTS, interrupción por voz o interfaz gráfica.
- Herramientas, MCP, búsqueda web, agentes, planificación, memoria semántica y
  RAG.
- Cuentas de usuario, autenticación o acceso remoto a ALDEN.
- Proveedores cloud y fallback a cloud.
- Almacenamiento de datos personales como memoria a largo plazo; los mensajes
  de conversación no equivalen a memoria de usuario.

## 4. Requisitos funcionales

| ID | Requisito |
| --- | --- |
| M1-FR-01 | La API debe crear una sesión de conversación con un identificador opaco. |
| M1-FR-02 | La API debe aceptar un mensaje de usuario no vacío asociado a una sesión existente. |
| M1-FR-03 | La API debe devolver la respuesta mediante SSE en el orden generado. |
| M1-FR-04 | La API debe emitir eventos de inicio, delta de texto, finalización y error con un contrato documentado. |
| M1-FR-05 | El historial persistente de la sesión debe alimentar la siguiente generación dentro de un límite de contexto configurado. |
| M1-FR-06 | Los mensajes y metadatos de generación deben persistirse en PostgreSQL. |
| M1-FR-07 | El orquestador de conversación debe depender de un puerto de proveedor LLM, no de una librería o proveedor concreto. |
| M1-FR-08 | Cuando el runtime/modelo local no esté disponible, la API debe devolver un error seguro y accionable; no debe simular una respuesta. |
| M1-FR-09 | La API debe ofrecer la consulta de una sesión y sus mensajes persistidos. |

## 5. Contrato HTTP propuesto

| Método y ruta | Propósito |
| --- | --- |
| `POST /api/v1/conversations` | Crear una sesión. |
| `GET /api/v1/conversations/{conversation_id}` | Obtener sesión y mensajes paginados. |
| `POST /api/v1/conversations/{conversation_id}/messages` | Añadir mensaje de usuario e iniciar respuesta SSE. |

El último endpoint responderá a un `POST` con `Content-Type: text/event-stream`
y utilizará
estos eventos:

```text
event: response.started
data: {"generation_id":"...","model":"..."}

event: response.delta
data: {"text":"fragmento"}

event: response.completed
data: {"message_id":"...","time_to_first_token_ms":0,"total_latency_ms":0}

event: response.error
data: {"type":"...","title":"...","detail":"..."}
```

Los mensajes de usuario se enviarán como JSON; no se aceptarán instrucciones de
sistema o parámetros del modelo desde clientes en este hito.

El cliente web futuro consumirá el cuerpo de la respuesta con `fetch()` y un
`ReadableStream`; no se usará `EventSource`, que no permite enviar el cuerpo
JSON de un `POST`.

## 6. Arquitectura propuesta

```text
Cliente HTTP
     |
FastAPI: conversaciones + SSE
     |
Servicio de conversación
     |-------------------|
Repositorio PostgreSQL   Puerto LLM (stream_chat)
                                  |
                         Adaptador de runtime local
                                  |
                         Proceso de inferencia local
                                  |
                            Modelo cuantizado
```

El proceso de inferencia se ejecutará separado de la API de ALDEN. La API debe
configurarse con su URL local, modelo y límites, pero no gestionar directamente
CUDA, pesos del modelo ni procesos del runtime.

### Runtime candidato

`llama.cpp` con el binario oficial Windows x64/CUDA y
`Qwen/Qwen3-8B-GGUF:Q4_K_M` son la configuración seleccionada tras superar la
evaluación de la sección 9. El runtime sirve el modelo mediante `llama-server`.

`vLLM` queda fuera de esta primera evaluación: no tiene soporte nativo de
Windows y su ruta CUDA publicada requiere capacidad de cómputo 7.5 o superior;
la GTX 1080 Ti es Pascal (6.1).

## 7. Requisitos no funcionales

| Área | Requisito |
| --- | --- |
| Privacidad | Todo contenido conversacional y la inferencia permanecen locales en M1. |
| Streaming | La API no debe almacenar en búfer la respuesta completa antes de enviar el primer delta. |
| Fiabilidad | Un fallo de runtime, timeout o cancelación debe cerrar el stream con un evento de error y dejar un registro auditable. |
| Persistencia | Migraciones versionadas deben definir el esquema de conversaciones y mensajes. |
| Observabilidad | Cada generación registra IDs, modelo, runtime, TTFT, latencia y error si existe. Nunca registra prompts o respuestas completas en logs por defecto. |
| Mantenibilidad | La lógica de conversación no importa bibliotecas específicas de inferencia local. |
| Seguridad | La API queda limitada al uso local en este hito; no acepta URLs, llamadas a herramientas ni parámetros arbitrarios del modelo. |

## 8. Modelo de datos propuesto

| Entidad | Campos mínimos |
| --- | --- |
| `conversations` | `id`, `created_at`, `updated_at`, `title` opcional |
| `messages` | `id`, `conversation_id`, `role`, `content`, `created_at`, `generation_id` opcional |
| `generations` | `id`, `conversation_id`, `model`, `provider`, `status`, `time_to_first_token_ms`, `total_latency_ms`, `input_tokens` opcional, `output_tokens` opcional, `created_at`, `completed_at` |

Los roles admitidos en M1 son `user` y `assistant`. El prompt de sistema será
una configuración del servidor, no una fila editable por cliente.

## 9. Evaluación del runtime y modelo

Antes de adoptar un modelo, ejecutar una evaluación local reproducible que:

1. Compruebe que el modelo cabe en la VRAM disponible con el contexto objetivo.
2. Mida TTFT, tokens por segundo y latencia total en al menos 20 prompts de
   referencia: conversación corta, preguntas complejas y tareas en español e
   inglés.
3. Evalúe manualmente la utilidad, coherencia lingüística y tendencia a cambiar
   de idioma sin que se solicite.
4. Registre versión del runtime, modelo, cuantización, tamaño de contexto,
   capas GPU y versión del driver NVIDIA.

El candidato pasa si opera de forma estable durante el conjunto de evaluación,
transmite tokens, mantiene ambos idiomas de forma útil y alcanza los objetivos
acordados de la siguiente sección. Si no los alcanza, se prueba otro modelo o
cuantización sin cambiar el contrato `LLMProvider`.

## 10. Objetivos de rendimiento propuestos

Se medirán después de una generación de calentamiento, con el equipo objetivo:

- TTFT p50: menor de 2 segundos para prompts de conversación corta.
- Velocidad de generación p50: al menos 10 tokens por segundo.
- Latencia de persistencia y emisión SSE: no debe añadir más de 100 ms al primer
  token producido por el runtime, excluyendo la red local.

Estos son objetivos iniciales sujetos a validación; la especificación final debe
confirmarlos o revisarlos con los resultados del benchmark.

## 11. Criterios de aceptación

1. Un cliente puede crear una sesión, enviar dos mensajes y recuperar el
   historial en orden correcto tras reiniciar la API.
2. Una respuesta de proveedor local llega como una secuencia SSE con al menos
   `response.started`, uno o más `response.delta` y `response.completed`.
3. El primer delta se entrega antes de finalizar la generación completa.
4. La base de datos contiene mensajes y metadatos de generación coherentes con
   la sesión.
5. Runtime indisponible, sesión desconocida, entrada inválida y timeout devuelven
   contratos de error documentados sin stack traces ni mensajes inventados.
6. Las pruebas unitarias cubren el servicio de conversación y proveedor falso;
   las de integración cubren PostgreSQL y un runtime local de prueba.
7. La evaluación de modelo documenta su configuración y resultados, y satisface
   los objetivos aceptados o justifica su revisión.
8. Ruff, mypy, pytest, migraciones, build Docker y GitHub Actions pasan.

## 12. Decisiones aceptadas

- M1 es exclusivamente una API local; la interfaz web queda diferida.
- Se utiliza SSE sobre la respuesta a `POST` para el streaming inicial.
- `llama.cpp` CUDA con `Qwen/Qwen3-8B-GGUF:Q4_K_M` es la configuración local
  aceptada para M1.
- El historial inicial se limita a 4.096 tokens aproximados. Cuando se exceda,
  se conservan los mensajes más recientes; el resumen de contexto queda
  diferido.
- El modelo y la cuantización se seleccionan solo tras el benchmark.
