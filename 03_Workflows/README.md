# 03 — Workflows

**Submódulo de** `EAI_08_AI_Engineering`  
**Ambiente:** `esp_ai` (Python 3.11)

---

## 🎯 Objetivo de aprendizado

Este submódulo ensina a estruturar fluxos de trabalho com LLMs — os **Workflows**.
Você vai aprender a encadear chamadas (sequencial e paralelo), rotear prompts
para categorias específicas, processar documentos longos com **Map-Reduce** e,
por fim, entender a diferença crucial entre **Workflows** (determinísticos) e
**Agentes** (autônomos).

Ao final, você será capaz de:

- ✅ Construir **chains sequenciais** (output de A vira input de B).
- ✅ Construir **chains paralelas** (economizando tempo com `ThreadPoolExecutor`).
- ✅ Implementar **roteamento de prompts** (regras, LLM e embeddings).
- ✅ Aplicar o padrão **Map-Reduce** em documentos longos.
- ✅ Escolher entre **Workflow** e **Agente** com base no problema.

---

## 📚 Notebooks

| # | Notebook | Foco |
|---|---|---|
| 01 | `01_chains_sequenciais_e_paralelas.ipynb` | Pipeline sequencial vs paralelo, benchmark de tempo |
| 02 | `02_roteamento_de_prompts.ipynb` | Roteamento por regras, LLM e embeddings (com benchmark) |
| 03 | `03_map_reduce_com_llm.ipynb` | Divisão de documentos, processamento paralelo (Map) e agregação (Reduce) |
| 04 | `04_workflows_vs_agentes.ipynb` | Comparação prática entre fluxo fixo e agente com tools |

---

## 📂 Estrutura

03_Workflows/  
├── AGENT_CONTEXT.md  
├── README.md  
├── 01_chains_sequenciais_e_paralelas.ipynb  
├── 02_roteamento_de_prompts.ipynb  
├── 03_map_reduce_com_llm.ipynb  
└── 04_workflows_vs_agentes.ipynb 

---

## ⚙️ Pré-requisitos

- Ambiente `esp_ai` ativo
- `.env` configurado na raiz do projetão:

```env
LLM_PROVIDER=deepseek
LLM_MODEL=deepseek-chat
DEEPSEEK_API_KEY=sk-...
```

* Dependências: `sentence-transformers` (para o notebook 02), pandas (benchmarks).

---

## 💡 Conceitos-chave

**Workflow (Chain)** — Fluxo de execução pré-definido no código. O LLM não decide os próximos passos; o desenvolvedor sim.

**Chain Sequencial** — Output de uma chamada é o input da próxima (A → B → C).

**Chain Paralela** — Tarefas independentes rodam ao mesmo tempo (`ThreadPoolExecutor`), reduzindo a latência total.

**Map-Reduce** — Divide um documento longo em chunks, processa cada um em paralelo (Map) e junta os resultados (Reduce). Resolve o limite do context window.

**Prompt Routing** — Escolher dinamicamente qual prompt usar com base na pergunta. Pode ser feito por regras, LLM ou embeddings.

**Agente** — O LLM decide o que fazer e quais ferramentas (tools) usar. Fluxo imprevisível, mas flexível.

---

## 📌 Workflow vs Agente (Regra de Ouro)

| Situação	| Use   | 
|---|---|
| O caminho é conhecido e fixo	| Workflow  | 
| Tarefa aberta (ex: pesquisa, diagnóstico)	| Agente    | 
| Latência/custo é crítico	| Workflow  | 
| Precisa de tools e decisão autônoma	| Agente    | 

> Na dúvida, use workflow. É mais fácil de debugar e manter.

---

## 📖 Recursos recomendados

* `Building Effective Agents (Anthropic)`

* `Patterns for Building LLM-based Systems`

* `LangChain Expression Language (LCEL)`

---