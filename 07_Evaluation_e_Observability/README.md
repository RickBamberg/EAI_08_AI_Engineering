# 07 — Evaluation e Observability

**Submódulo de** `EAI_08_AI_Engineering`  
**Ambiente:** `esp_ai` (Python 3.11)

---

## 🎯 Objetivo de aprendizado

Este submódulo ensina a **medir** aplicações LLM com honestidade — do
eval set até o dashboard de produção.

Ao final, você será capaz de:

- ✅ Escolher as **métricas** certas (classificação, geração, retrieval, sistema).
- ✅ Construir um **eval set versionado** honesto (50–200 exemplos).
- ✅ Usar **LLM-as-judge** com rubric + controle de viés + calibração.
- ✅ Implementar as 4 **métricas RAGAS** (faithfulness, answer relevancy,
  context precision/recall) com e sem framework.
- ✅ **Tracing** de pipelines com árvore de spans + PII mascarada.
- ✅ **Dashboards** com SLI/SLO/SLA + Golden Signals + métricas LLM.

---

## 📚 Notebooks

| # | Notebook | Foco |
|---|---|---|
| 01 | `01_metricas_de_avaliacao.ipynb` | F1, BLEU/ROUGE, MRR/NDCG, p95, custo, QualityScore |
| 02 | `02_llm_as_judge.ipynb` | Pointwise, pairwise, listwise, viés, Cohen's κ |
| 03 | `03_ragas_e_deepeval.ipynb` | 4 métricas RAG, RAGAS, DeepEval, CI |
| 04 | `04_tracing_com_langfuse.ipynb` | `Tracer` local, `Span`, Langfuse, sampling, PII |
| 05 | `05_dashboards_de_observabilidade.ipynb` | SLI/SLO/SLA, Golden Signals, alertas, Prometheus |
| — | `app.py` | Demo end-to-end (eval → judge → trace → dash) |
| — | `data/eval_v1.json` | Eval set versionado (10 exemplos) |

---

## 📂 Estrutura

07_Evaluation_e_Observability/  
├── AGENT_CONTEXT.md  
├── README.md  
├── 01_metricas_de_avaliacao.ipynb  
├── 02_llm_as_judge.ipynb  
├── 03_ragas_e_deepeval.ipynb  
├── 04_tracing_com_langfuse.ipynb  
├── 05_dashboards_de_observabilidade.ipynb  
├── app.py  
└── data/  
    ├── eval_v1.json  
    └── traces/            (gerado em runtime)

---

## ⚙️ Pré-requisitos

- Ambiente `esp_ai` ativo
- `.env` configurado na raiz do projetão
- **Obrigatórias:** `pydantic>=2`
- **Opcionais:** `sklearn`, `rouge_score`, `bert_score`, `ragas`, `deepeval`,
  `langfuse`, `prometheus_client`
- As ausentes degradam graciosamente (modo conceito)

---

## 💡 Conceitos-chave

**SLI / SLO / SLA** — Indicador (medição) → Objetivo (meta) → Contrato (legal).

**Golden Signals** — Latência, Traffic, Errors, Saturation (Google SRE).

**RED** — Rate, Errors, Duration (para serviços).

**USE** — Utilization, Saturation, Errors (para recursos).

**QualityScore composto** — 1 número no topo do dash = `w_qual·qualidade + w_cust·(1-custo) + w_lat·(1-lat)`.

**Eval set** — 50–200 exemplos versionados, com `ground_truth` quando possível.

**LLM-as-judge** — LLM avalia saída de LLM com rubric explícita. Cuidado com
`position bias`, `verbosity bias`, `self-preference`.

**Cohen's κ** — Concordância entre anotadores além do acaso. **≥ 0.6** para produção.

**Faithfulness** — Fração de claims da resposta **suportadas** pelo contexto.

**Answer Relevancy** — Se a resposta **responde à pergunta** (não só "sobre o tema").

**Context Precision / Recall** — Qualidade/cobertura dos chunks recuperados.

**Trace** — Árvore de spans de uma requisição. Métricas dizem **SE**, traces dizem **POR QUÊ**.

**Sampling tail-based** — 100% para erro/lento/feedback negativo, 5% para o resto.

---

## 📌 Regras de ouro

| Situação | Escolha |
|----------|---------|
| Classe discreta | **F1** (não accuracy se desbalanceado) |
| Texto livre | **BERTScore** + **LLM-judge** |
| RAG | **4 métricas RAGAS** (não colapse em "nota") |
| Métrica de produção | **p95** (não média) |
| Dashboard executivo | **QualityScore composto** |
| Alertas | **Sintoma** + runbook + multi-window |
| Judge | **Rubric explícita** + **κ ≥ 0.6** |

> **Toda métrica é proxy.** Combine 2–3 famílias — nunca uma só.

---

## 🔐 Armadilhas conhecidas (deste módulo)

1. **`p50` mente** — use `p95`/`p99`.
2. **BLEU/ROUGE erram em paráfrase** — combine com BERTScore.
3. **Accuracy em dataset desbalanceado** — 90% com `recall=0%`.
4. **LLM não faz aritmética** — extraia critérios, calcule nota em **Python**.
5. **Position bias** — sempre dupla ordem no pairwise.
6. **Verbosity bias** — par idêntico 3× maior deve dar empate.
7. **Self-preference** — multi-judge com modelos diferentes.
8. **`<ds_safety>` do DeepSeek** — filtrado em `shared/llm_factory.py`.
9. **PII em trace** — mascarar antes de gravar (`SafeTracer`).
10. **Sem eval set** — toda métrica mente. 50+ exemplos é o mínimo.
11. **`top_span_lento` mal formatado** — `(nome, float)`, não `(nome, list)`.
12. **Judge score ⚠️ invertido** — para "maior é melhor", use `op=">="`.

---

## 📖 Recursos recomendados

- `Google SRE Book` — cap. 4 (SLO), cap. 6 (Monitoring)
- `AWS — Exponential Backoff and Jitter`
- `RAGAS docs` — métricas RAG
- `DeepEval docs` — CI para LLM
- `Langfuse docs` — self-host
- `OpenTelemetry` — padrão aberto para os 3 pilares
- `Martin Fowler — Circuit Breaker`

---

## 🚀 Como rodar a demo

```bash
cd EAI_08_AI_Engineering/07_Evaluation_e_Observability
python app.py --quick          # 3 exemplos
python app.py                  # 10 exemplos
python app.py --no-llm         # stub (sem API)
```

Saída: print de cada exemplo + dashboard ASCII + arquivos em data/.

---