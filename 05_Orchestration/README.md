# 05 — Orchestration

**Submódulo de** `EAI_08_AI_Engineering`  
**Ambiente:** `esp_ai` (Python 3.11)

---

## 🎯 Objetivo de aprendizado

Este submódulo ensina a **coordenar múltiplas chamadas LLM** — desde padrões
determinísticos (pipeline, fan-out, router) até execução assíncrona de verdade
e tratamento de falhas em produção.

Ao final, você será capaz de:

- ✅ Escolher entre **Sequencial, Paralelo, Roteamento, Supervisor, Map-Reduce e Gate**.
- ✅ Implementar **`asyncio` com `Semaphore`, `wait_for`, cancelamento e `TaskGroup`**.
- ✅ Comparar **ThreadPool × asyncio** com benchmark real.
- ✅ **Classificar falhas** (transiente × definitivo) e **retry com backoff + jitter**.
- ✅ Implementar **Circuit Breaker**, **fallback em cadeia** e **Dead-Letter Queue**.
- ✅ Montar **fan-out resiliente** com sucesso parcial.

---

## 📚 Notebooks

| # | Notebook | Foco |
|---|---|---|
| 01 | `01_padroes_de_orquestracao.ipynb` | 6 padrões de orquestração (seq, par, route, sup, map-reduce, gate) |
| 02 | `02_orquestracao_assincrona.ipynb` | `asyncio`, `Semaphore`, `wait_for`, cancelamento, `TaskGroup`, benchmark |
| 03 | `03_tratamento_de_falhas_parciais.ipynb` | Retry, backoff + jitter, Circuit Breaker, fallback, DLQ, sucesso parcial |

---

## 📂 Estrutura

05_Orchestration/  
├── AGENT_CONTEXT.md  
├── README.md  
├── 01_padroes_de_orquestracao.ipynb  
├── 02_orquestracao_assincrona.ipynb  
└── 03_tratamento_de_falhas_parciais.ipynb  

---

## ⚙️ Pré-requisitos

- Ambiente `esp_ai` ativo
- `.env` configurado na raiz do projetão:

```env
LLM_PROVIDER=deepseek
LLM_MODEL=deepseek-chat
DEEPSEEK_API_KEY=sk-...
```

* **Dependências:** openai (com AsyncOpenAI), python-dotenv

* **Python 3.11+** (para asyncio.TaskGroup e except*)

* **Jupyter/Windows:** use await direto nas células (nunca asyncio.run())

---

## 💡 Conceitos-chave

**Orquestração** — O código decide o fluxo (diferente de agente, onde o LLM decide).

**Pipeline Sequencial** — Output de A vira input de B (dependentes, ordem fixa).

**Fan-out / Fan-in** — Ramifica em tarefas independentes e junta os resultados.

**Roteamento (Dispatch)** — A entrada decide qual ramo executar (regras / LLM / embeddings).

**Supervisor** — Um LLM coordena os especialistas, decidindo quem chamar e quando parar.

**Map-Reduce** — Divide documento, processa em paralelo, junta (para > context window).

**Gate** — Portão de qualidade entre etapas (JSON válido, classificação, código).

`asyncio` — Concorrência baseada em coroutines (poucos KB cada) — escala para 1000+ chamadas.

`Semaphore` — Freio de rate limit: limita N coroutines simultâneas.

`TaskGroup` — `gather` com cancelamento automático em falha (Python 3.11+).

**Retry + Backoff** — Repetir com espera crescente (`base × 2^n`), + jitter para evitar manada.

**Circuit Breaker** — 3 estados (CLOSED/OPEN/HALF_OPEN) para cortar chamadas a serviço caído.

**DLQ (Dead-Letter Queue)** — Fila persistente para itens que esgotaram retries e fallbacks.

---

## 📌 Padrões × Situação — Regra de Ouro

| Situação	| Padrão    | 
|---|---|
| Etapas dependentes	| Sequencial    | 
| Etapas independentes	| Paralelo  | 
| Entradas heterogêneas	| Roteamento    | 
| Coordenação dinâmica	| Supervisor    | 
| Documento > janela	| Map-Reduce    | 
| Output crítico	| Gate  | 
| Muitas chamadas concorrentes	| `asyncio` + Semaphore   | 
| Serviço instável	| Circuit Breaker + Fallback + DLQ  | 

> Na dúvida: comece sequencial. Paralelize o que for independente.
Só use supervisor quando a ordem realmente não é conhecida.

---

## 📖 Recursos recomendados

* `Building Effective Agents (Anthropic)` — workflow vs agente

* `AWS — Exponential Backoff and Jitter` — backoff com jitter

* `Martin Fowler — Circuit Breaker` — padrão canônico

* `Python asyncio docs` — TaskGroup, timeout, Semaphore

---