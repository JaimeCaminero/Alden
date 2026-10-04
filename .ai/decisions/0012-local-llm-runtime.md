# ADR 0012: Runtime LLM local de Milestone 1

**Estado:** Aceptada  
**Fecha:** 2026-10-04

## Contexto

ALDEN debe ejecutar conversación textual offline en Windows 11 sobre una NVIDIA
GTX 1080 Ti con 11 GB de VRAM, sin acoplar FastAPI al runtime ni al modelo.

## Decisión

Para Milestone 1 se adopta `llama.cpp` con su binario oficial Windows x64/CUDA
y `llama-server` ejecutado como proceso local independiente de ALDEN. El modelo
seleccionado es `Qwen/Qwen3-8B-GGUF:Q4_K_M`, con 4.096 tokens de contexto y
`-ngl 99` para descargar las capas posibles en la GPU. La API de ALDEN se
conecta únicamente a su endpoint HTTP configurable mediante un adaptador de
proveedor.

## Consecuencias

La API puede probarse con un proveedor falso y seguir siendo independiente del
modelo. `vLLM` no se adopta en M1 por no tener soporte nativo de Windows y por
su requisito CUDA publicado de una GPU con capacidad de cómputo 7.5 o superior.

La configuración medida ofrece una respuesta local muy fluida, pero no elimina
errores factuales. Las funciones que impliquen decisiones sensibles, calendario
o acciones externas seguirán requiriendo validación específica antes de su
incorporación.
