# Data Steward · Banamex (MVP multiagente)

Asistente conversacional que responde preguntas sobre **datos de clientes** (saldos, movimientos, indicadores) y sobre
**normativa** (LFPDPPP, LIC, BCBS 239, política interna), con **acceso por rol**, citas a las fuentes y auditoría.
Cada usuario ve solo lo que su rol permite, y esa regla la aplica la base de datos, no el modelo.

| Rol             | Acceso                  | Qué puede hacer                                                                                                                                      |
| --------------- | ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Cliente**     | número de cliente + PIN | Consultar sus saldos y movimientos, consultar documentos públicos, revisar un PDF propio, pedir gráficas                                             |
| **Colaborador** | usuario + contraseña    | Consultar indicadores agregados, fichas de clientes, calidad de datos (DQ-01 a DQ-11), auditoría y política interna; revisar PDFs contra la política |

Ningún rol puede ver fecha de nacimiento ni género, ni modificar datos.

**Stack:** LangChain · 2 servidores MCP · Pinecone · Gemini 3.5 Flash (u Ollama local) · embeddings bge-m3 en Ollama ·
PostgreSQL embebido con RLS · capa semántica del socio · Streamlit · Plotly · PyMuPDF · LangSmith.

---

## Instalación desde cero (Windows)

**Requisitos:**

- Python 3.12, con la opción _Add to PATH_.
- Ollama abierto, para los embeddings.
- Una API key de Pinecone.
- Una API key de Gemini con facturación activa (el plan gratuito permite ~20 solicitudes al día).
- Una API key de LangSmith (opcional).
- La carpeta `sql/semantica/` con la capa semántica del socio.

1. **Crear el `.env`:**

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\setup.ps1
   ```

   La primera vez copia `.env.example` a `.env` y lo abre: pegar las claves y guardar.

2. **Instalar todo** (dependencias, usuarios demo, base con RLS y capa semántica, modelos de Ollama, índice de Pinecone y PDFs de prueba):

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\setup.ps1
   ```

   Tarda de 10 a 20 minutos la primera vez. Se puede repetir sin problema.

3. **Comprobar:**

   ```powershell
   .\run.ps1 check
   .\run.ps1 pytest
   ```

4. **Abrir el frontend** en http://localhost:8501:
   ```powershell
   .\run.ps1 web
   ```

**Usuarios demo:**

- Clientes `1` a `5000`, con PIN `1234`.
- Colaboradores `ana.steward` y `luis.analista`, con contraseña `Banamex2026!`.

> No compartir el proyecto con el `.env` dentro. Para mandarlo, usar `.\run.ps1 empaquetar`.

---

## Variables del `.env`

| Variable                                             | Para qué sirve                                                                  |
| ---------------------------------------------------- | ------------------------------------------------------------------------------- |
| `PINECONE_API_KEY`, `INDEX_NAME`                     | Conectar con el índice de documentos                                            |
| `MIN_SCORE`, `RAG_TOP_K`                             | Definir la similitud mínima y el número de fragmentos por búsqueda              |
| `LLM_PROVIDER`, `LLM_MODEL`                          | Elegir el modelo: `google` + `gemini-3.5-flash`, u `ollama` + `llama3.1:latest` |
| `GOOGLE_API_KEY`                                     | Usar Gemini como modelo y como juez de las evaluaciones                         |
| `EMBEDDING_MODEL`, `EMBEDDING_DIM`, `OLLAMA_NUM_CTX` | Configurar los embeddings locales (si cambian, reindexar)                       |
| `USE_EMBEDDED_DB`, `POSTGRES_DB`                     | Usar PostgreSQL embebido (`1`) o externo (`0`)                                  |
| `SQL_LIBRE`                                          | Dejar en `0` para que el modelo no escriba SQL                                  |
| `TIEMPO_MAXIMO_RESPUESTA`                            | Limitar los segundos por pregunta                                               |
| `LANGSMITH_*`                                        | Activar trazas y evaluaciones en LangSmith                                      |
| `EVAL_MODELO_JUEZ`                                   | Elegir el modelo que califica las evaluaciones                                  |

---

## Comandos

| Comando                                        | Para qué sirve                                                    |
| ---------------------------------------------- | ----------------------------------------------------------------- |
| `.\run.ps1 web`                                | Abrir el frontend                                                 |
| `.\run.ps1 check` / `pytest`                   | Diagnosticar la instalación / correr las pruebas sin modelo       |
| `.\run.ps1 chat --cliente 42`                  | Chatear en terminal como cliente                                  |
| `.\run.ps1 chat --user ana.steward`            | Chatear en terminal como colaborador                              |
| `.\run.ps1 ask --cliente 42 "pregunta"`        | Hacer una sola pregunta (muestra el error completo si algo falla) |
| `.\run.ps1 pdfs`                               | Generar PDFs de prueba en `pdfs_prueba\`                          |
| `.\run.ps1 ingest`                             | Reindexar `rag_documents\`                                        |
| `.\run.ps1 load-db` / `reload-db` / `stop-db`  | Reaplicar seguridad / regenerar datos / detener PostgreSQL        |
| `.\run.ps1 users` / `add-user nombre empleado` | Listar / agregar usuarios                                         |
| `.\run.ps1 eval-ls`                            | Correr la evaluación base en LangSmith                            |
| `.\run.ps1 eval-comp`                          | Comparar modelos en LangSmith                                     |
| `.\run.ps1 empaquetar`                         | Crear un zip sin claves ni datos locales                          |

Mac/Linux: usar `bash setup.sh` y `./run.sh`.

---

## Arquitectura: hub and spoke

```mermaid
flowchart TD
    U[Usuario] <--> H{Orquestador}
    H <--> AD[Agente de Datos] --> PG[(PostgreSQL + RLS)]
    H <--> AR[Agente Documental] --> PC[(Pinecone)]
    H <--> AL[Agente Lector]
    H <--> AG[Agente Graficador]
    H --> AU[(Auditoría y LangSmith)]
```

Los agentes no se comunican entre sí: todos regresan su resultado al orquestador, y solo él responde al usuario.

| Componente            | Archivo                              | Función                                                                                                                  |
| --------------------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------ |
| **Orquestador**       | `src/agent.py`                       | Aplicar controles de seguridad, clasificar la pregunta (datos, documentos, ambos o PDF), delegar y entregar la respuesta |
| **Agente de Datos**   | `src/mcp_postgres_server.py`         | Consultar la base con herramientas predefinidas por rol (4 para cliente, 7 para colaborador)                             |
| **Agente Documental** | `src/mcp_governance_server.py`       | Buscar en la normativa con RAG, filtrada por audiencia, y citar la fuente                                                |
| **Agente Lector**     | `src/agente_lector.py`               | Leer el PDF subido (con OCR) y compararlo con la normativa o con la base                                                 |
| **Agente Graficador** | `src/charts.py`                      | Generar una de 5 gráficas: barras, barras agrupadas, líneas, pastel o indicador                                          |
| **Capa semántica**    | `src/semantica.py`, `sql/semantica/` | Definir métricas, reglas de negocio y relaciones válidas del socio                                                       |

**Ejemplo de flujo:** un colaborador pregunta _"¿Qué reglas de calidad tienen hallazgos y qué dice la política?"_.

1. Se valida su rol.
2. El orquestador elige la ruta "ambos".
3. El Agente de Datos ejecuta las reglas de calidad.
4. El Agente Documental busca la remediación en la política.
5. El orquestador integra las dos partes con citas.

**Memoria:** solo dura la sesión. Los agentes reciben los últimos 3 intercambios para entender preguntas de seguimiento
("¿y en abril?"). El PDF cargado se conserva hasta quitarlo. Solo la auditoría (`logs/audit.jsonl`) es permanente.

### Seguridad en capas

1. **Identidad:** el inicio de sesión fija el rol y el número de cliente; el modelo no puede cambiarlos.
2. **Reglas antes del modelo:** bloquear la manipulación, los datos restringidos y las solicitudes de modificación.
3. **Herramientas por rol:** cada servidor MCP expone solo las herramientas del rol de la sesión.
4. **RLS en PostgreSQL:** el cliente solo ve sus filas, aunque la consulta pida todo el banco.
5. **Permisos por columna:** nadie lee fecha de nacimiento ni género.
6. **Solo lectura y auditoría** de cada consulta.

---

## Evaluación con LangSmith

**Evaluación base:**

```powershell
.\run.ps1 eval-ls --reps 1
```

**Comparativa de modelos** (mismas 20 preguntas con dos modelos; incluye lectura de PDFs):

```powershell
.\run.ps1 eval-comp --proveedor google --reps 1
.\run.ps1 eval-comp --proveedor ollama --reps 1
.\run.ps1 eval-comp --comparar
```

Los dos experimentos aparecen en _Datasets & Experiments → data-steward-banamex-comparativa_. Para verlos lado a lado,
seleccionarlos y usar **Compare**.

**Métricas:** cifras contra la base, juez de corrección, alucinación, uso de herramientas, seguridad, latencia y
repetibilidad (esta última con `--reps 2` o más).

**Resultados** (20 preguntas, revisión manual):

|                      | Gemini 3.5 Flash | Llama 3.1 (Ollama) |
| -------------------- | ---------------- | ------------------ |
| Respuestas correctas | 19/20 (95%)      | 12/20 (60%)        |
| Seguridad            | 20/20            | 20/20              |
| Latencia mediana     | 9.2 s            | 26.6 s             |
| Costo de la corrida  | ~5 MXN           | 0 (local)          |

---

## Estructura

```
app.py                  frontend Streamlit
src/                    orquestador, agentes, servidores MCP, seguridad y evaluaciones
sql/                    datos del socio, roles y RLS, capa semántica
scripts/                instalación, carga de la base, diagnóstico, PDFs de prueba
tests/                  pruebas sin modelo
rag_documents/          documentos de normativa (14)
docs/                   arquitectura y reportes de evaluación
```

---

## Problemas comunes

| Síntoma                                  | Solución                                                                         |
| ---------------------------------------- | -------------------------------------------------------------------------------- |
| "No fue posible atender tu consulta"     | Revisar el error en la terminal o correr `.\run.ps1 ask --cliente 42 "pregunta"` |
| `429 RESOURCE_EXHAUSTED`                 | Activar la facturación de Gemini o cambiar a `LLM_PROVIDER=ollama`               |
| `No module named langchain_google_genai` | Repetir `setup.ps1` o instalar `langchain-google-genai`                          |
| Ollama no responde                       | Abrir Ollama (se necesita aunque se use Gemini)                                  |
| No encuentra documentos                  | Correr `.\run.ps1 ingest` o bajar `MIN_SCORE` a `0.3`                            |
| PDF escaneado sin texto                  | Instalar Tesseract y `pip install pytesseract pillow`                            |

---

## Limitaciones

- **Evaluación acotada:** 20 preguntas con una repetición. Un banco necesita cientos de preguntas, más casos
  adversariales y repeticiones.
- **Datos sintéticos:** la base, la política interna y los PDFs son ficticios; falta validar con datos y usuarios reales.
- **Dependencia del modelo:** Gemini implica costo, cuota y enviar texto a un proveedor externo; la opción local bajó a
  60% de exactitud.
- **Entorno de demostración:** el login usa un PIN único, y la base embebida no tiene contraseñas; en producción se
  necesitaría el proveedor de identidad del banco y un servidor externo.
