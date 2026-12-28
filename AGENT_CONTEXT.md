# AGENT_CONTEXT — EAI_08_AI_Engineering

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre o módulo `EAI_08` via RAG.
> **Última atualização**: Novembro 2026
> **Versão**: 1.0
> **Módulo**: `EAI_08_AI_Engineering`
> **Pré-requisito**: `EAI_07` (fundamentos, APIs, prompt engineering).

---

## 1. RESUMO EXECUTIVO

**Módulo**: `EAI_08_AI_Engineering`
**Papel no projetão**: Ensina a **construir aplicações com LLMs** como componentes de software — com contratos, workflows, guardrails, resiliência e observabilidade. É o módulo "de produção" — depois de `EAI_07` (fundamentos), antes de `EAI_09` (agentes avançados).
**Submódulos**: 7 (`01`–`07`).
**Projetos**: 3 (`Extrator_Estruturado`, `Pipeline_de_Conteudo`, `App_com_Guardrails`).
**Notebooks**: 30 (soma dos 7 submódulos).
**Providers**: DeepSeek (padrão), OpenAI, Ollama, Anthropic — via `shared.llm_factory`.
**Status**: Todos os notebooks e projetos validados com DeepSeek.

---

## 2. ESTRUTURA DE ARQUIVOS

EAI_08_AI_Engineering/
├── AGENT_CONTEXT.md [este arquivo]
├── README.md
├── requirements.txt
├── 01_LLM_Applications/        [6 notebooks]
├── 02_Structured_Outputs/      [4 notebooks + schemas/]
├── 03_Workflows/               [4 notebooks]
├── 04_State_e_Memory/          [4 notebooks]
├── 05_Orchestration/           [3 notebooks]
├── 06_Guardrails/              [4 notebooks + policies/]
├── 07_Evaluation_e_Observability/  [5 notebooks + app.py + data/]
└── Projetos/
    ├── Extrator_Estruturado/
    ├── Pipeline_de_Conteudo/
    └── App_com_Guardrails/

---

## 3. MAPA DOS 7 SUBMÓDULOS

| # | Nome | Foco | Notebooks | Pré-requisitos | Tags principais |
|---|---|---|---|---|---|
| 01 | `LLM_Applications` | APIs, function calling, context engineering, retry/CB | 6 | `EAI_07/01-03` | `#function-calling #context-engineering #circuit-breaker` |
| 02 | `Structured_Outputs` | JSON mode, Pydantic, Instructor, reparo, extração | 4 | `01` | `#structured-outputs #pydantic #instructor` |
| 03 | `Workflows` | Chains, roteamento, map-reduce, workflow vs agente | 4 | `01`, `02` | `#chains #routing #map-reduce` |
| 04 | `State_e_Memory` | Memória conversacional, episódica, semântica, persistência | 4 | `01` | `#memory #fernet #ttl #fact-preserving` |
| 05 | `Orchestration` | Padrões avançados, asyncio, retry+CB+DLQ | 3 | `03` | `#supervisor #asyncio #jitter #dlq` |
| 06 | `Guardrails` | Input, output, contratos, frameworks, policies | 4 | `02` | `#injection #pii #toxicidade #policies` |
| 07 | `Evaluation_e_Observability` | Métricas, LLM-judge, RAGAS, Langfuse | 5 | `03`, `05` | `#llm-as-judge #ragas #tracing #dashboards` |

### 3.1. `01_LLM_Applications`

**Conceitos-chave**: chamada de API com parâmetros (`temperature`, `max_tokens`), function calling, `ToolRunner` (com tratamento de DSML do DeepSeek), context engineering (window, "lost in the middle", compressão), resiliência (retry, circuit breaker, fallback, cache).

**Resultados validados**:
- "Sem contexto" → alucina e é 5× mais lento (10.27s vs 1.86s).
- Circuit breaker: abre após 2 falhas, para de tentar.
- Cache: 1s → 0s (100% de economia).

**Armadilhas**: retry em 4xx não resolve; `temperature=0` não garante determinismo 100%; DSML do DeepSeek precisa do `tool_runner`.

### 3.2. `02_Structured_Outputs`

**Conceitos-chave**: JSON mode nativo (`response_format={"type": "json_object"}`), Pydantic (v2), Instructor (`response_model` + retry), `json_repair`, extração estruturada (currículo, contrato, nota fiscal).

**Resultados validados**:
- JSON mode **não garante schema** (resumo > 100 chars violou).
- `json_repair` conserta 7/7 casos de JSON quebrado.
- Instructor retorna objeto Pydantic, não dict.

**Armadilhas**: JSON mode exige palavra "json" no prompt (senão 400); `finish_reason='length'` trunca; schema impossível falha mesmo com retry.

### 3.3. `03_Workflows`

**Conceitos-chave**: chain sequencial, chain paralela (`ThreadPoolExecutor`), roteamento (regras / LLM / embeddings), map-reduce (chunking + resumo), workflow vs agente.

**Resultados validados**:
- Paralelo 54% mais rápido que sequencial (2.48s vs 5.40s).
- Roteamento por embeddings: 7/7 acurácia, 24ms (vs 1648ms do LLM).
- Agente foi mais rápido que workflow no teste (tools determinísticas).

**Armadilhas**: agente entra em loop se tools não resolvem; workflow é frágil a variações de input; map-reduce quebra coesão.

### 3.4. `04_State_e_Memory`

**Conceitos-chave**: memória conversacional (buffer, sliding, summary, hybrid), 4 tipos (working, episodic, semantic, procedural), `MemoryHub`, persistência (JSON/SQLite, Fernet, TTL, backup), compressão (resumo único, hierárquico, map-reduce, fact-preserving).

**Resultados validados**:
- Sliding window "esquece" o nome (correto).
- `MemoryHub` citou episódio anterior em resposta.
- Fact-preserving: cobertura 0.69 (vs 0.46 do resumo único).

**Armadilhas**: PII em `meta` não é cifrada (só o campo `texto`); sliding window "não esquece" porque bot repete fatos; hierárquico perde fatos em conversas curtas.

### 3.5. `05_Orchestration`

**Conceitos-chave**: 6 padrões (seq, paralelo, router, supervisor, map-reduce, gate), `asyncio` (`gather`, `Semaphore`, `wait_for`, `TaskGroup`), retry + backoff + jitter, circuit breaker, fallback, DLQ.

**Resultados validados**:
- `AsyncOpenAI` ~39% mais rápido que `ThreadPool` (1.57s vs 2.58s) em N=5.
- Circuit breaker: 2 falhas → OPEN → HALF_OPEN → CLOSED.
- DLQ: append-only, acumula por dia.

**Armadilhas**: `await` no top-level do Jupyter só funciona direto (encapsular em `async def`); `gather` não cancela irmãs em falha; backoff sem jitter gera manada.

### 3.6. `06_Guardrails`

**Conceitos-chave**: `ValidationResult` (contrato universal), 6 validadores de input (tamanho, formato, idioma, PII, injection, toxicidade), 4 filtros de output (toxicidade, PII, alucinação heurística, formato), `chat_blindado()` (regeneração), frameworks (Guardrails AI, NeMo, LLM Guard), `policies/` (YAML versionado).

**Resultados validados**:
- CPF `111.111.111-11` (inválido) **não** mascara (dígito verificador).
- Injection: 5/5 ataques detectados.
- Toxicidade: falso positivo "Você é racista?" (documentado).

**Armadilhas**: Pydantic coerge `"27" → 27`; Pydantic ignora extra por default (`extra="forbid"` obrigatório); fallback desonesto engana.

### 3.7. `07_Evaluation_e_Observability`

**Conceitos-chave**: métricas (classificação, geração, retrieval, sistema), LLM-as-judge (Python calcula nota, não LLM), RAGAS (4 métricas manuais), tracing (`Tracer`), dashboards (`AlertEngine`, `DashboardASCII`), SLI/SLO/SLA, golden signals.

**Resultados validados**:
- Dataset desbalanceado: accuracy 90%, recall 0% (argumento de ouro).
- LLM-judge com gate progressivo (fidelidade ≤ 1 trava nota).
- RAGAS: 4 métricas implementadas manualmente.

**Armadilhas**: LLM-judge aprova o que gera (self-check não confiável); heurísticas de alucinação dão falso positivo; RAGAS manual ≠ pacote oficial (simplificações).

---

## 4. MAPA DOS 3 PROJETOS

| Projeto | Combina | Saída | Tempo |
|---|---|---|---|
| `Extrator_Estruturado` | `02` | Objeto Pydantic validado, fallback 2 camadas | ~1.8s/extração |
| `Pipeline_de_Conteudo` | `02` + `03` + `05` + `07` | Pacote publicável (md + json) | ~14s/documento |
| `App_com_Guardrails` | `01` + `06` | Chat + auditoria JSONL | ~2s/mensagem |

**Status**: todos validados com DeepSeek.

### 4.1. `Extrator_Estruturado`

**Camadas**: `instructor` → JSON mode + `json_repair` + Pydantic.
**Schemas**: Currículo, Contrato, Nota Fiscal (aninhada).
**Validado**: 3/3 via `instructor`, ~1.8s cada.

### 4.2. `Pipeline_de_Conteudo`

**Etapas**: Ingestão → Extração (`instructor`) → Transformações (3 chains paralelas) → QA Gate (LLM-judge) → Publicação.
**Validado** (781 chars): resumo 551, post 4496, snippets (216/1074/1410), QA **3.0** e **2.2** em duas chamadas, 14.34s.
**Armadilha**: LLM-judge varia com `temperature=0`.

### 4.3. `App_com_Guardrails`

**Camadas**: input (6 validadores) → LLM → output (4 filtros) → regeneração → fallback → auditoria.
**Validado**: "Oi" 2.56s; injection `0.0s` (sem LLM); CPF mascarado 3.85s; RAG 3.19s.
**Armadilha**: PII no `AuditLogger` (salva original para debug — em LGPD, hash).

---

## 5. COMO OS SUBMÓDULOS SE CONECTAM

EAI_07 (fundamentos)
│
▼
┌──────┐
│ 01 │ ─── base: chat(), tools, context, retry
└──┬───┘
│
┌───┼───────────┐
▼ ▼ ▼
┌────┐ ┌────┐ ┌──────────┐
│ 02 │ │ 04 │ │ 03 │
│Strc│ │Mem │ │Workflows │
└─┬──┘ └─┬──┘ └────┬─────┘
│ │ │
└──────┼─────────┘
▼
┌──────────┐
│ 05_Orch │ ─── padrões avançados, async, DLQ
└────┬─────┘
│
┌───┴────┬────────────┐
▼ ▼ ▼
┌──────┐ ┌──────┐ ┌──────────────┐
│ 06 │ │ 07 │ │ Projetos │
│Guard │ │Eval │ │ Extrator │
└──────┘ └──────┘ │ Pipeline │
│ App │
└──────────────┘

**Leitura**: `01` é a base (API, tools, retry). `02`–`04` são paralelos. `05` consolida workflows + async. `06` protege. `07` mede. `Projetos` combinam.

---

## 6. TRILHAS DE APRENDIZADO

### 6.1. Sequencial (completa)

01 → 02 → 03 → 04 → 05 → 06 → 07 → Projetos

Tempo: ~40h. Cobertura: 100%.

### 6.2. RAG-focused

01 → 02 → 03 → 06 → 07 → Projetos/App (guardrails)

Foco: pipelines de RAG seguros e mensuráveis. Pula `04` (memória) e `05` (orquestração) se single-turn.

### 6.3. Agent-focused

01 → 02 → 03 (workflow vs agente) → 04 (memória) → 05 (orquestração) → 06 (guardrails) → EAI_09

Foco: agentes robustos. `04` e `05` essenciais. `07` ajuda a avaliar.

---

## 7. GLOSSÁRIO CONSOLIDADO PT/EN

| Português | Inglês | Submódulo |
|---|---|---|
| aplicação LLM | LLM application | 01 |
| chamada de ferramenta | tool calling / function calling | 01 |
| janela de contexto | context window | 01 |
| engenharia de contexto | context engineering | 01 |
| disjuntor | circuit breaker | 01, 05 |
| backoff exponencial | exponential backoff | 01, 05 |
| saída estruturada | structured output | 02 |
| validação de schema | schema validation | 02, 06 |
| reparo de JSON | JSON repair | 02 |
| fluxo de trabalho | workflow | 03, 05 |
| cadeia | chain | 03, 05 |
| mapa-redução | map-reduce | 03, 05 |
| roteamento | routing | 03, 05 |
| supervisor | supervisor | 05 |
| ramificação / junção | fan-out / fan-in | 03, 05 |
| memória conversacional | conversational memory | 04 |
| memória episódica | episodic memory | 04 |
| memória semântica | semantic memory | 04 |
| memória procedural | procedural memory | 04 |
| tempo de vida | time-to-live (TTL) | 04 |
| compressão com perda | lossy compression | 04 |
| cerca de proteção | guardrail | 06 |
| injeção de prompt | prompt injection | 06 |
| vazamento de PII | PII leak | 06 |
| alucinação | hallucination | 06 |
| toxicidade | toxicity | 06 |
| regeneração | regeneration / reask | 06 |
| juiz-LLM | LLM-as-judge | 07 |
| fundamentação | faithfulness | 07 |
| rastreamento | tracing | 07 |
| indicador de nível de serviço | SLI | 07 |
| projeto end-to-end | end-to-end project | Projetos |

---

## 8. PADRÃO DE QUALIDADE (todo notebook do módulo)

### 8.1. Estrutura obrigatória

- **Célula 1**: título + objetivo (markdown)
- **Célula de Setup**: `bs.setup()` + `load_dotenv` + `get_provider_info()`
- **Células markdown**: conceito **antes** do código
- **Código executável**: roda do zero, com imports inline
- **Resultado esperado**: número real (tempo, chars, tokens)
- **Armadilhas no final**: seção "Erros comuns"

### 8.2. Checklist

| Item | Obrigatório |
|---|---|
| `bs.setup()` + `load_dotenv` | ✓ |
| `get_provider_info()` no setup | ✓ (01, 04, 05, 06, 07) |
| `shared.llm_factory.chat()` para LLM | ✓ |
| Resultado validado (números reais) | ✓ |
| Armadilhas documentadas | ✓ |
| `AGENT_CONTEXT.md` (10 seções) | ✓ no diretório do submódulo |
| Sem `asyncio.run()` no Jupyter | ✓ |
| `json_repair` antes de `json.loads` | ✓ (quando aplicável) |
| Sem `shared @ file:...` no `requirements.txt` | ✓ |

---

## 9. FAQ UNIFICADO

**Q: O que é AI Engineering?**
A: A disciplina de construir aplicações com LLMs como componentes de software. Foca em: structured outputs, workflows, guardrails, observabilidade, resiliência. Ver `README.md`.

**Q: Preciso fazer os 7 submódulos?**
A: Não. Escolha uma trilha (sequencial, RAG, agent). A sequencial é a mais completa.

**Q: Qual a diferença entre `03_Workflows` e `05_Orchestration`?**
A: `03` introduz padrões básicos (seq, paralelo, router, map-reduce). `05` formaliza e adiciona Supervisor + Gate + `asyncio` + retry+CB+DLQ.

**Q: Qual a diferença entre workflow e agente?**
A: Workflow = código decide (determinístico). Agente = LLM decide (autônomo). `03_Workflows/04` é o notebook de transição.

**Q: Por que `04_State_e_Memory` tem memória episódica + semântica + procedural?**
A: Cada tipo cobre um aspecto: eventos (episódica), fatos (semântica), procedimentos (procedural). `MemoryHub` orquestra.

**Q: Por que `06_Guardrails` usa regex em vez de ML?**
A: Regex é a base didática. `03_guardrails_frameworks` mostra quando migrar (detoxify, presidio, LLM Guard). Regex cobre ~80%.

**Q: Por que `07` usa LLM-judge em vez de métricas puras?**
A: RAG e geração livre não têm "resposta certa" (como classificação). LLM-judge é a alternativa. `01_metricas_de_avaliacao` cobre tradicionais (BLEU, ROUGE, F1).

**Q: Qual provider usar?**
A: DeepSeek (padrão). `shared.llm_factory` abstrai — trocar no `.env` (OpenAI, Ollama, Anthropic).

**Q: O `shared/` é pacote instalável?**
A: Não. É pasta resolvida por `bs.setup()`. `requirements.txt` **não** tem `shared @ file:...`.

**Q: O que é `<ds_safety>`?**
A: Payload de moderação do DeepSeek. `shared/llm_factory._strip_safety` remove. Não é bug.

**Q: Por que dois notebooks usam `json_repair` e outros não?**
A: Só notebooks que lidam com output JSON de LLM sem garantia de schema (JSON mode, QA judge). Com `instructor`, é desnecessário.

**Q: Os 3 projetos são "produção-ready"?**
A: Nenhum é 100%. O `App_com_Guardrails` é o mais próximo (auditoria + fallback + guardrails). Produção exige `EAI_10`.

**Q: Como testar sem API real?**
A: Monkey-patch de `chat()`/`instructor` ou usar Ollama local.

**Q: O que é `ToolRunner`?**
A: Abstração de function calling. Trata DSML do DeepSeek automaticamente. `shared/tool_runner.py`.

**Q: Como escolher entre `instructor` e `json_repair`?**
A: `instructor` (schema garantido, retry) é padrão. `json_repair` (consertar) é fallback.

**Q: `ThreadPoolExecutor` ou `asyncio`?**
A: ThreadPool para <20 chamadas. `asyncio` escala. `AsyncOpenAI` ganha ~39% mesmo em N=5.

**Q: O que é DLQ?**
A: Dead-Letter Queue. Fila persistente para itens que falharam após retries. `05/03`.

**Q: Como medir qualidade de RAG?**
A: `07`: RAGAS (faithfulness, relevancy, precision, recall) + LLM-judge + Langfuse.

**Q: O que fazer se o provider retorna 402 (sem saldo)?**
A: Recarregar. 402 **não** é transiente.

**Q: Preciso instalar `detoxify`/`presidio`/`langfuse`?**
A: Opcionais. `06/03` e `07/04` mostram conceito mesmo sem as libs.

**Q: Qual a diferença entre `ValidationResult` e `Resultado`?**
A: `ValidationResult` (`06`, `Projetos/App`) é input/output de validação. `Resultado` (`Projetos/Extrator`) é extração. Contratos diferentes.

**Q: Por que `04/01` usa fachada `chat()` custom?**
A: `shared.llm_factory.chat()` é `str`-only. Memória precisa mandar lista de mensagens. A fachada converte lista → prompt formatado.

**Q: Como estender `Projetos`?**
A: Cada projeto é independente. Para adicionar, seguir estrutura (AGENT_CONTEXT + README + requirements + app + notebook + data).

**Q: Como o `Projetos/Pipeline_de_Conteudo` lida com documentos longos?**
A: Não lida (assume ≤ 16k tokens). Chunking é `03_Workflows/03` (map-reduce).

---

## 10. TAGS DE BUSCA

**Módulo**:
`#eai-08 #ai-engineering #llm-applications #structured-outputs`
`#workflows #state-memory #orchestration #guardrails #evaluation-observability`

**Por submódulo**:
`#function-calling #tool-runner #context-engineering #retry #circuit-breaker #fallback`
`#json-mode #pydantic #instructor #json-repair #extracao-estruturada`
`#chains #routing #map-reduce #workflow-vs-agente #thread-pool`
`#memory #buffer #sliding-window #hybrid #episodic #semantic #procedural #fernet #ttl`
`#asyncio #semaphore #taskgroup #supervisor #gate #jitter #dlq`
`#injection #jailbreak #pii #toxicidade #presidio #detoxify #policies`
`#llm-as-judge #ragas #tracing #langfuse #dashboards #sli #slo`

**Por projeto**:
`#extrator-estruturado #pipeline-de-conteudo #app-com-guardrails #end-to-end`

**Por nível**:
`#basico #intermediario #avancado #trilha-sequencial #trilha-rag #trilha-agente`

**Por tecnologia**:
`#python #streamlit #jupyter #deepseek #openai #ollama`

---

**Versão**: `1.0`
**Módulo**: `EAI_08_AI_Engineering`
**Última atualização**: `Novembro 2026`

---