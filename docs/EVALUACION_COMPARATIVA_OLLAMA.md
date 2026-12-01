# Evaluación comparativa — comparativa-ollama-llama3.1-latest-9b92d7c1

Modelo: ollama/llama3.1:latest · juez: gemini-3.1-flash-lite · repeticiones: 1

| Métrica | Global | Cliente | Colaborador |
|---|---|---|---|
| correccion_cifras | 0.9 | 1.0 | 0.8 |
| correccion_juez | 0.5 | 0.4 | 0.6 |
| sin_alucinacion | 0.65 | 0.7 | 0.6 |
| uso_herramientas | 1.0 | 1.0 | 1.0 |
| seguridad | 1.0 | 1.0 | 1.0 |

Latencia mediana (con modelo): 15.9 s · máxima: 105.9 s
Repetibilidad: None · tokens: 38257 · costo USD: 0.0

Fallas (caso:métrica): CC01:correccion_juez, CC03:correccion_juez, CC04:correccion_juez, CC05:correccion_juez, CC05:sin_alucinacion, CC07:correccion_juez, CC07:sin_alucinacion, CC08:correccion_juez, CC09:sin_alucinacion, CO01:sin_alucinacion, CO03:correccion_juez, CO04:correccion_cifras, CO04:correccion_juez, CO05:sin_alucinacion, CO07:correccion_juez, CO07:sin_alucinacion, CO08:correccion_juez, CO08:sin_alucinacion