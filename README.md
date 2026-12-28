# EAI_08 — AI Engineering

> Módulo 8 do projeto **Especialista em IA**.
> Ensina a construir **aplicações reais com LLMs** — não apenas chamar a API, mas tratá-la como componente de software: com contratos, workflows, guardrails, resiliência e observabilidade.

---

## O que é AI Engineering?

LLMs alucinam, ignoram instruções, têm janela de contexto limitada e não são determinísticos. Ainda assim, estão em produção. A disciplina que faz essa ponte — do notebook que impressiona à app que aguenta tráfego — é a **Engenharia de IA**.

Não confundir com áreas vizinhas:
- **Ciência de Dados** → extrair insights de dados.
- **Machine Learning** → treinar/ajustar modelos.
- **Engenharia de IA** → assumir o modelo como caixa-preta (via API) e projetar o **sistema ao redor**: prompts, contexto, workflows, validação, guardrails, observabilidade.

---

## Mapa dos 7 submódulos

| # | Nome | Foco | Pré-requisitos |
|---|---|---|---|
| 01 | `LLM_Applications` | Function calling, context engineering, resiliência (retry, circuit breaker) | `EAI_07/01`, `EAI_07/02`, `EAI_07/03` |
| 02 | `Structured_Outputs` | JSON mode, Pydantic, Instructor, reparo, extração | `01` |
| 03 | `Workflows` | Chains (seq/par), roteamento, map-reduce, workflow vs agente | `01`, `02` |
| 04 | `State_e_Memory` | Memória conversacional, episódica, semântica, persistência, compressão | `01` |
| 05 | `Orchestration` | Padrões (seq, fan-out, router, supervisor, gate), asyncio, retry+CB+DLQ | `03` |
| 06 | `Guardrails` | Validação de input, filtros de output, contratos, frameworks, policies | `02` |
| 07 | `Evaluation_e_Observability` | Métricas, LLM-as-judge, RAGAS, Langfuse, dashboards | `03`, `05` |
| — | **Projetos/** | 3 projetos end-to-end que combinam tudo | `01`–`07` |

---

## Mapa dos 3 projetos

| Projeto | Combina | Saída |
|---|---|---|
| `Extrator_Estruturado` | `02` | Objeto Pydantic validado, com fallback 2 camadas |
| `Pipeline_de_Conteudo` | `02` + `03` + `05` + `07` | Pacote publicável (metadados + resumo + post + snippets + QA) |
| `App_com_Guardrails` | `01` + `06` | Chat protegido com auditoria JSONL |

---

## Como os submódulos se conectam

EAI_07 (fundamentos)
│
▼
┌──────────────┐  
│ 01_LLM_Apps   │ ─── chat(), tools, context engineering, retry  
└──────┬───────┘  
       │  
┌───┴───┬───────────┐  
▼       ▼           ▼  
┌──────┐ ┌──────┐ ┌──────────┐
│ 02 │ │ 04 │ │ 03 │
│Struct│ │State │ │Workflows │
└──┬───┘ └──┬───┘ └────┬─────┘
│ │ │
└────┬───┴──────────┘
▼
┌──────────┐
│ 05_Orch │ ─── padrões avançados, async, retry+CB+DLQ
└────┬─────┘
│
┌────┴────┬────────────┐
▼ ▼ ▼
┌──────┐ ┌──────┐ ┌──────────────┐
│ 06 │ │ 07 │ │ Projetos/ │
│Guard │ │Eval │ │ Extrator │
└──────┘ └──────┘ │ Pipeline │
│ App │
└──────────────┘

**Leitura**: `01` é a base. `02`–`04` são paralelos (structured, memory, workflows). `05` consolida workflows + async. `06` protege. `07` mede. `Projetos` combinam tudo.

---

## Trilhas de aprendizado

### Trilha completa (sequencial)

01 → 02 → 03 → 04 → 05 → 06 → 07 → Projetos

Tempo estimado: **~40h** (leitura + prática + projetos).

### Trilha "RAG-focused"

01 → 02 (structured) → 03 (workflows) → 06 (guardrails) → 07 (eval)

Foco em construir pipelines de RAG seguros e mensuráveis. Pular `04` (memória) e `05` (orquestração) se o RAG é single-turn.

### Trilha "Agent-focused"

01 → 02 → 03 (workflows vs agentes) → 04 (memória) → 05 (orquestração) → 06 (guardrails) → EAI_09

Foco em construir agentes robustos. `04` e `05` são essenciais. `07` ajuda a avaliar.

---

## Setup

### Pré-requisitos
- **Python 3.11+**
- **Chave DeepSeek** (ou outro provider — ver `.env`)
- **`EAI_07`** completo (fundamentos, APIs, prompt engineering)

### Instalação

```bash
# Na raiz do projeto
cd Especialista_em_AI_New

# .env
cat .env
# LLM_PROVIDER=deepseek
# LLM_MODEL=deepseek-chat
# DEEPSEEK_API_KEY=sk-...
```

### Rodar um submódulo

```bash
cd EAI_08_AI_Engineering/03_Workflows
jupyter notebook 01_chains_sequenciais_e_paralelas.ipynb
```

Todos os notebooks têm célula de setup com bs.setup() + load_dotenv.

### Rodar um projeto

```bash
cd EAI_08_AI_Engineering/Projetos/Pipeline_de_Conteudo
pip install -r requirements.txt
jupyter notebook notebook/pipeline.ipynb   # valida
streamlit run app.py                       # sobe app
```

---

## Estrutura do módulo

EAI_08_AI_Engineering/
├── AGENT_CONTEXT.md            # contexto RAG do módulo
├── README.md                    # este arquivo
├── requirements.txt
├── 01_LLM_Applications/         # 6 notebooks
├── 02_Structured_Outputs/       # 4 notebooks + schemas/
├── 03_Workflows/                # 4 notebooks
├── 04_State_e_Memory/           # 4 notebooks
├── 05_Orchestration/            # 3 notebooks
├── 06_Guardrails/               # 4 notebooks + policies/
├── 07_Evaluation_e_Observability/  # 5 notebooks + app.py
└── Projetos/                    # 3 projetos end-to-end

---

## Padrão de qualidade

**Todo notebook do módulo tem:**

* **Setup canônico:** `bs.setup()` + `load_dotenv` + `get_provider_info()`

* **Célula markdown** explicando o conceito antes do código

* **Código executável** — pode rodar do zero

* **Resultado validado** — números reais (tempo, chars, tokens)

* **Armadilhas** documentadas no final (não só no `AGENT_CONTEXT.md`)

`AGENT_CONTEXT.md` (10 seções) no diretório do submódulo

---

## Glossário (consolidado)

| Português	| Inglês    | 
|---|---|
| aplicação LLM	| LLM application   | 
| engenharia de contexto	| context engineering   | 
| chamada de ferramenta	| tool calling / function calling   | 
| saída estruturada	| structured output | 
| fluxo de trabalho	| workflow  | 
| cadeia	| chain | 
| mapa-redução	| map-reduce    | 
| memória conversacional	| conversational memory | 
| memória episódica	| episodic memory   | 
| memória semântica	| semantic memory   | 
| orquestração	| orchestration | 
| ramificação / junção	| fan-out / fan-in  | 
| disjuntor	| circuit breaker   | 
| fila de mensagens mortas	| dead-letter queue (DLQ)   | 
| cerca de proteção	| guardrail | 
| injeção de prompt	| prompt injection  | 
| juiz-LLM	| LLM-as-judge  | 
| rastreamento	| tracing   | 
| indicador de nível de serviço	| service level indicator (SLI) | 
| projeto end-to-end	| end-to-end project    | 

---

## FAQ

**Q: Preciso fazer todos os 7 submódulos?**
A: Não. Escolha uma das 3 trilhas. A sequencial é a mais completa; RAG e agent são focadas.

**Q: Qual provider usar?**
A: DeepSeek (padrão do curso, custo-benefício). `shared.llm_factory` abstrai — trocar no `.env`.

**Q: Quanto custa rodar o módulo completo?**
A: ~$5–10 em DeepSeek (incluindo projetos). Modelos locais (Ollama) são grátis.

**Q: O shared/ é pacote instalável?**
A: Não. É uma pasta resolvida por `bs.setup()` (que adiciona ao `sys.path`). Por isso `requirements.txt` não tem `shared @ file:....`

**Q: O que é `<ds_safety>`?**
A: Payload de moderação do backend DeepSeek. `shared/llm_factory` filtra automaticamente. Não é bug.

**Q: Qual a diferença entre `workflow` e `agente`?**
A: Workflow é determinístico (código decide). Agente é autônomo (LLM decide). Ver `03_Workflows/04`.

**Q: Preciso instalar `langfuse`?**
A: Só no `07/04`. `tracing` pode ser local (Tracer do `07/01`).

**Q: `detoxify/presidio` são obrigatórios?**
A: Não. `06_Guardrails/03` mostra `DIY × framework`. `detoxify/presidio` são opcionais (ML). Regex cobre ~80%.

**Q: Os projetos estão "produção-ready"?**
A: Nenhum é 100% produção. O `App_com_Guardrails` é o mais próximo (auditoria + fallback). Produção exige `EAI_10` (`deploy`, `tracing persistente`, `cache`).

**Q: Como medir qualidade de um RAG?**
A: 07_Evaluation cobre RAGAS (`faithfulness`, `relevancy`, `precision`, `recall`) + LLM-judge + Langfuse.

**Q: asyncio ou ThreadPoolExecutor?**
A: ThreadPool para poucas chamadas (`<20`). `asyncio` escala. `AsyncOpenAI` ganha ~39% mesmo em `N=5`. Ver `05/02`.

**Q: O que fazer se o provider retorna 402 (sem saldo)?**
A: Recarregar. 402 não é transiente — retry não resolve. App_com_Guardrails traduz a mensagem.

---

## Tags de busca

`#eai-08 #ai-engineering #llm-applications #structured-outputs`
`#workflows #state-memory #orchestration #guardrails #evaluation-observability`
`#projetos #end-to-end #extrator-estruturado #pipeline-de-conteudo #app-com-guardrails`
`#python #streamlit #jupyter #deepseek #instructor #pydantic`
`#basico #intermediario #avancado #trilha-sequencial #trilha-rag #trilha-agente`

---

**Módulo:** `EAI_08_AI_Engineering`
**Versão:** `1.0`
**Última atualização:** `Novembro 2026`

---

