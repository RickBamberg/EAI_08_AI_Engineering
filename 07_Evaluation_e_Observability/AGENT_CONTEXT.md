# AGENT_CONTEXT — EAI_08 / 07_Evaluation_e_Observability

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este submódulo via RAG.
> **Última atualização**: Novembro 2026
> **Versão**: 1.0
> **Submódulo pai**: `EAI_08_AI_Engineering`

---

## 1. RESUMO EXECUTIVO

**Submódulo**: `07_Evaluation_e_Observability`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Ensina a **medir** apps LLM com honestidade — do eval set
até o dashboard de produção. Fecha o módulo `EAI_08` com a pergunta central
"como saber se está funcionando?".
**Notebooks**: 5 + `app.py` + `data/eval_v1.json`.

---

## 2. ESTRUTURA DE ARQUIVOS

07_Evaluation_e_Observability/  
├── AGENT_CONTEXT.md [este arquivo]  
├── README.md  
├── 01_metricas_de_avaliacao.ipynb  
├── 02_llm_as_judge.ipynb  
├── 03_ragas_e_deepeval.ipynb  
├── 04_tracing_com_langfuse.ipynb  
├── 05_dashboards_de_observabilidade.ipynb  
├── app.py  
└── data/  
    ├── eval_v1.json  
    └── traces/  

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| métrica de avaliação | evaluation metric |
| conjunto de avaliação | eval set |
| conjunto de referência | golden set |
| juiz-LLM | LLM-as-judge |
| rubric | rubric / grading criteria |
| concordância | agreement |
| kappa de Cohen | Cohen's kappa |
| fundamentação | faithfulness |
| relevância da resposta | answer relevancy |
| precisão do contexto | context precision |
| cobertura do contexto | context recall |
| rastreamento | tracing |
| árvore de spans | span tree |
| amostragem | sampling |
| indicador de nível de serviço | service level indicator (SLI) |
| objetivo de nível de serviço | service level objective (SLO) |
| acordo de nível de serviço | service level agreement (SLA) |
| sinais de ouro | golden signals |
| orçamento de erro | error budget |
| alerta | alert |
| manual de operação | runbook |

---

## 4. PADRÕES DO SUBMÓDULO

### 4.1. Setup padrão

```python
_p = Path.cwd().resolve()
while _p != _p.parent and not (_p / 'shared').is_dir():
    _p = _p.parent
sys.path.insert(0, str(_p))

import shared.bootstrap as bs
bs.setup()
load_dotenv(bs.get_project_root() / '.env')

EVAL_PATH  = bs.get_data_root() / 'evaluation'
TRACE_PATH = EVAL_PATH / 'traces'
```

### 4.2. Métricas de classificação

```python
def precision_recall_f1(y_true, y_pred, positive) -> dict:
    # TP, FP, FN, TN → precision, recall, f1, accuracy
```

### 4.3. Métricas de geração (com fallback)

```python
def bleu_simples(ref, cand, max_n=4) -> float:
def rouge_l_simples(ref, cand) -> float:
def bertscore(ref, cand) -> dict | None:   # se bert_score instalado
```

### 4.4. Métricas de retrieval

```python
def precision_at_k(relevantes, k) -> float:
def recall_at_k(relevantes, k) -> float:
def mrr(relevantes) -> float:
def ndcg_at_k(relevantes, k) -> float:
```

### 4.5. LLM-judge (padrão correto)

```python
def calcular_nota(criterios: dict) -> float:
    """Python calcula nota final, NÃO o LLM."""
    p = criterios.get("precisao", 0)
    c = criterios.get("clareza", 0)
    k = criterios.get("concisao", 0)
    weighted = (3*p + c + k) / 5
    if p <= 1: return min(weighted, 1.0)   # gate progressivo
    if p == 2: return min(weighted, 2.0)
    if p == 3: return min(weighted, 3.5)
    return round(weighted, 2)

def judge_pointwise(pergunta, resposta, esperado=None) -> JudgeResult:
    # LLM extrai só critérios (não calcula nota)
```

### 4.6. Métricas RAGAS (4 implementações manuais)

```python
def faithfulness(sample: RAGSample) -> dict:        # claims suportadas
def answer_relevancy(sample: RAGSample) -> dict:    # responde à pergunta?
def context_precision(sample: RAGSample) -> dict:   # chunks relevantes
def context_recall(sample: RAGSample) -> dict:      # ground_truth presente?
```

### 4.7. Tracing

```python
class Tracer:
    @contextmanager
    def span(self, name, tipo="generic", **metadata): ...
    def llm(self, name, prompt, system=None, **metadata) -> str: ...
    def fechar(self) -> Trace: ...
```

### 4.8. Dashboard + alertas

```python
class AlertEngine:
    def avaliar(self, metrica, valor, ts=None) -> List[AlertaDisparado]: ...

class DashboardASCII:
    def render(self, dados: dict) -> str: ...
```

---

## 5. NOTEBOOKS — CONTEXTO DETALHADO

### 5.1. `01_metricas_de_avaliacao.ipynb`

**Conceitos:**

* 4 famílias: classificação (F1), geração (BLEU/ROUGE/BERTScore),
retrieval (MRR/NDCG), sistema (p95, custo).

* `QualityScore` composto com pesos por tipo de app.

* Eval set versionado com round-trip test.

**Resultados validados:**

* **Classificação:** `duvida` P=0.80/R=0.67, `feature` P=R=1.0.

* **Dataset desbalanceado:** `accuracy=90%` mas `recall=0%` — o argumento de ouro.

* **BLEU vs ROUGE:** paráfrase "felino escalou o teto" → BLEU 0.05 (falha esperada).

* **Retrieval:** `consulta_3` P@3=0, NDCG@3=0 (relevantes no top-5).

* **Sistema:** `p50=0.6s`, `p95=15.0s` — média esconde o outlier.

* **QualityScore:** RAG compliance=0.80 vence (qualidade alta compensa custo).

* **A/B prompts:** B ganhou em tudo (BLEU 0.123 vs 0.045, ROUGE 0.347 vs 0.162, p95 2.33 vs 10.45).

**Armadilhas:**

1. Comentário errado (`NDCG@3>0` para consulta_3) — fix: `NDCG@3=0`.

2. A/B com viés de warmup — primeira chamada = cold start; adicionar `_chat("Diga OK")` antes.

3. `salvar_eval_dataset` perde `output` — `Prediction` exige `output`; incluir no JSON + default no dataclass.

---

### 5.2. `02_llm_as_judge.ipynb`

**Conceitos:**

* 3 modos: pointwise (nota), pairwise (A vs B), listwise (ranking N).

* 3 vieses: position, verbosity, self-preference.

* Cohen's κ para calibração com humano.

* Multi-judge para reduzir viés.

**Resultados validados:**

* **Pointwise:** A (boa) 4.4, B (vaga) 2.0, C (alucinada) 1.0 — gate progressivo funcionando.

* **Pairwise dupla ordem:** consistente (A venceu nas 2 ordens).

* **Listwise:** `D > A > B > C` — correto.

* **Verbosity bias:** `curta` venceu — sem viés.

* **Cohen's κ:** 0.677 = substancial ✅ (produção).

* **Multi-judge:** 3/3 A, confiança 1.0.

**Armadilhas:**

1. LLM não calcula nota — `calcular_nota()` em Python + gate progressivo.

   * Antes do fix: A=5.0, B=2.0, C=2.0 (empate errado).

   * Depois do fix: A=4.4, B=2.0, C=1.0 (ordem correta).

2. `resposta` truncada — "`...`" + "`...`" = duas strings separadas; usar (`... + ...`).

3. Gate binário é grosseiro — `precisao≤2 → cap 2.0` faz alucinação empatar com vaga;
usar gate progressivo (1→1.0, 2→2.0, 3→3.5, ≥4→weighted).

---

### 5.3. `03_ragas_e_deepeval.ipynb`

**Conceitos:**

* 4 métricas RAGAS implementadas manualmente (educacional).

* RAGAS framework (avaliar quando instalado).

* DeepEval para CI (`pytest`).

* Diagnóstico por combinação: `CP baixo → retrieval`, `F baixo → grounding`, `AR baixo → prompt`.

**Resultados validados:**

* **Amostra 1 (RAG perfeito):** 4 métricas altas.

* **Amostra 2 (alucinação):** `faithfulness` baixa.

* **Amostra 3 (relevância baixa):** `answer_relevancy` baixa.

* **`context_precision` misto:** identifica chunks irrelevantes.

* **Diagnóstico:** cada amostra → label diferente.

**Armadilhas:**

1. `ground_truth` é obrigatório para recall — sem ele, `context_recall=null`.

2. RAGAS requer LangChain wrapper — providers não-OpenAI podem bugar.

3. DeepEval `assert_test` precisa do `pytest` + `--deepeval flag`.

---

### 5.4. `04_tracing_com_langfuse.ipynb`

**Conceitos:**

* `Trace` = árvore de spans (input, output, duracao, tokens, custo, erro).

* `Tracer` local (zero deps).

* Langfuse (cloud/self-host).

* Sampling tail-based (erro/lento/feedback 100%, resto 5%).

* PII mascarada (`SafeTracer`).

**Resultados validados:**

* **Tracer local:** 3 spans, `duracao=0.15s`, `custo=$0.0002`.

* **Pipeline RAG:** 4 spans (input_guardrail, retrieval, llm, output_guardrail).

* **analisar_trace:** gargalo = `llm_generate` (85%), overhead=0.

* **SamplingTracer:** erros 100% persistidos, resto ~5%.

* **SafeTracer:** CPF/email mascarados antes de gravar.

**Armadilhas:**

1. Instrumentar tudo = ruído. 1 span por chamada externa.

2. PII em trace — `SafeTracer` ou mascarar manualmente.

3. `__t0` no `Span` — `datetime inicio` + `_t0` para calcular duração
(não usar `time.time()` - `inicio`).

4. Langfuse cai → `Tracer` local deve ser fonte da verdade.

---

### 5.5. `05_dashboards_de_observabilidade.ipynb`

**Conceitos:**

* 3 pilares: métricas (agregado), logs (evento), traces (árvore).

* SLI → SLO → SLA + error budget.

* Golden Signals (Google SRE) + RED + USE.

* Métricas LLM-específicas (tokens, custo, fallback, judge).

* `AlertEngine` com multi-window.

* `DashboardASCII` + Prometheus/Grafana.

**Resultados validados:** 

`ColetorMetricas`: `p50=0.8` vs `p95=15.0` — outlier.

`AlertEngine`: 1 critical (`lat_p95` subiu após min 40), sem falso positivo.

**Dashboard manual**: SLOs + Golden + LLM + Top Ofensores.

`dashboard_de_traces`: 2 SLOs red (coerente com 7.5% de erro).

`MetricasPrometheus`: `modo=prometheus` (biblioteca instalada).

**Armadilhas:**

1. `top_span_lento` mal formatado — (`nome, float`), não (`nome, list`).

2. Origem: `agregar_traces` devolvia `kv[1]` (lista) em vez de `perc(kv[1]`, 95).

3. Fix: `[(nome, perc(lats, 95)) for nome, lats in sorted(...)]`.

4. Print consumidor desatualizado — ao mudar shape, atualizar o próprio print.

5. ⚠️ invertido — `Judge score 4.2` mostra ⚠️ porque `4.2 > 4.0`;
para "maior é melhor", usar `op=">="`.

6. `snapshot: {}` no **Prometheus** — correto, métricas vão para `/metrics`,
não para `_buffers`.

---

## 6. ERROS COMUNS / ARMADILHAS

1. **Avaliar no mesmo set do prompt** — vaza, métrica mente.

2. **Accuracy em desbalanceado** — 90% com `recall=0%`.

3. `p50` mente — use `p95`/`p99`.

4. **BLEU/ROUGE em paráfrase** — score ~0 para texto semanticamente igual.

5. **LLM calcula nota final** — não faz aritmética confiável; calcular em Python.

6. **Rubric vaga** — "nota de 1 a 5" ≠ critérios explícitos com âncoras.

7. **Position bias** — sem dupla ordem, judge prefere a 1ª.

8. **Verbosity bias** — judge prefere resposta longa mesmo com mesmo conteúdo.

9. **Self-preference** — modelo prefere o que ele mesmo gera.

10. **κ < 0.6** — judge não confiável para produção.

11. `ground_truth` ausente — recall fica cego.

12. **PII em trace** — vaza por 30 dias em disco.

13. **Trace de tudo** — storage explode; use sampling tail-based.

14. **Alerta sem runbook** — ninguém sabe o que fazer.

15. `top_span_lento` mal formatado — `(nome, float)`, não `(nome, list)`.

16. **⚠️ invertido** — "maior é melhor" precisa de `op=">="`.

---

## 7. O QUE NÃO ESTÁ AQUI

* **Guardrails (input/output/frameworks) →** `06_Guardrails`

* **State e Memory →** `04_State_e_Memory`

* **Orchestration →** `05_Orchestration`

* **Workflows básicos →** `03_Workflows`

* **Structured Outputs →** `02_Structured_Outputs`

* **Agentes com MCP →** `EAI_09_Agentes_e_MCP`

* **Deploy e monitoramento de produção →** `EAI_10_MLOps_LLMOps_AgentOps`

* **Fine-tuning →** `EAI_07/05_Fine_Tuning`

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `01_LLM_Applications`:

* `shared/llm_factory.chat` é o backend de todo judge.

→ `02_Structured_Outputs`:

* JSON schemas do Pydantic viram contrato de avaliação.

→ `03_Workflows`:

* Trace de pipeline sequencial/paralelo vem direto dos padrões.

→ `04_State_e_Memory`:

* `PersistentMemoryStore` guarda eval sets e traces (backend SQLite).

→ `05_Orchestration`:

* Circuit Breaker + DLQ geram métricas de `fallback` e `dlq_count`.

→ `06_Guardrails`:

* `chat_blindado` gera métricas de bloqueio/regeneração.

→ `EAI_09/Agentes_e_MCP`:

* Métricas de trajetória (passos, tools chamadas) complementam métricas de resposta.

→ `EAI_10/Observability`:

* Traces + dashboards viram runtime de produção.

---

## 9. FAQ

**Q: O que é eval set?**
A: Conjunto de 50–200 exemplos `{input, esperado, contexto}` para avaliar o modelo. Nunca avalie no que o prompt viu. Versione (`eval_v1.json, eval_v2.json`).

**Q: Quantos exemplos preciso?**
A: Mínimo 50. Ideal 100–200. Menos que 30 = sorte, não avaliação.

**Q: Por que a média mente?**
A: `p50=0.6s` esconde o `p95=15s`. A experiência real do usuário está na cauda, não na média.

**Q: BLEU/ROUGE servem para quê?**
A: Tradução automática, sumarização extrativa, comparação A/B rápida. Nunca para texto livre — paráfrase dá score ~0.

**Q: Quando usar BERTScore?**
A: Sempre que BLEU/ROUGE mentem (paráfrase). Requer `pip install bert_score` (~500 MB).

**Q: O que é MRR?**
A: Mean Reciprocal Rank — `1/posição do 1º relevant`e. Bom para "`top 1`" (usuário clica no 1º).

**Q: O que é NDCG?**
A: Normalized Discounted Cumulative Gain — relevância com desconto por posição. Bom para ranking geral.

**Q: Por que `accuracy` mente?**
A: Com dataset desbalanceado (90% normal, 10% fraude), "chutar tudo normal" dá 90% accuracy mas `recall=0%`. Use F1 ou balanced `accuracy`.

**Q: O que é LLM-as-judge?**
A: Usar um LLM para avaliar a saída de outro LLM. Resolve paráfrase e semântica onde BLEU/ROUGE falham.

**Q: O judge precisa ser o mesmo modelo?**
A: Não — prefira modelo diferente (evita self-preference).

**Q: Como controlar o bias do judge?**
A: 3 técnicas: (1) rubric explícita com critérios separados; (2) dupla ordem no pairwise; (3) multi-judge com modelos diferentes.

**Q: Por que o LLM não pode calcular a nota final?**
A: LLMs não são confiáveis com aritmética determinística. Padrão: LLM extrai critérios, Python calcula nota (com gate progressivo).

**Q: O que é gate progressivo?**
A: `precisao≤1 → cap 1.0, =2 → cap 2.0, =3 → cap 3.5, ≥4 → weighted normal`. Impede que alucinação seja compensada por clareza/concisão.

**Q: O que é Cohen's κ?**
A: Concordância entre anotadores além do acaso. `κ < 0.4 = fraca`; `0.4–0.6 = moderada`; `0.6–0.8 = substancial`; > 0.8 = quase perfeita. ≥ 0.6 para produção.

**Q: Como calibrar o judge?**
A: (1) rotule 30–50 exemplos manualmente; (2) rode judge nos mesmos; (3) calcule κ; (4) se κ < 0.6, ajuste a rubric; (5) documente o κ.

**Q: O que é faithfulness?**
A: Fração de claims da resposta que são suportadas pelo contexto. `1.0` = totalmente fiel; 0 = alucinação total.

**Q: O que é answer relevancy?**
A: Se a resposta responde à pergunta (não só "sobre o tema"). RAGAS original: gera N perguntas a partir da resposta, compara com a original.

**Q: O que é context precision?**
A: Dos K chunks recuperados, quantos são relevantes? Baixo = retrieval inútil.

**Q: O que é context recall?**
A: Dos fatos do `ground_truth`, quantos estão presentes nos chunks? Baixo = retrieval incompleto.

**Q: Como diagnosticar por combinação RAGAS?**
A: CP baixo → refazer indexação; `CP alto + CR baixo → aumentar top-k; CP+CR alto + F baixo → reforçar grounding`; `F alto + AR baixo → refinar prompt`.

**Q: O que é tracing?**
A: Registro de uma execução completa como árvore de spans. Métricas dizem SE, tracing diz POR QUÊ.

**Q: O que é span?**
A: Unidade atômica — `{name, tipo, duracao, input, output, tokens, custo, erro}`.

**Q: O que instrumentar?**
A: 1 span por chamada externa (LLM, HTTP, DB) + 1 span por etapa lógica do pipeline. Nada < 1 ms.

**Q: O que é sampling tail-based?**
A: 100% para traces com erro/lento/feedback negativo; 5% aleatório para o resto. Você não sabe que é erro até terminar.

**Q: PII em trace — o que fazer?**
A: Sempre mascarar antes de gravar (`SafeTracer` do notebook 04). Trace persiste por 30 dias.

**Q: O que é SLI?**
A: Service Level Indicator — a medição real ("p95 de latência = 2.1s").

**Q: O que é SLO?**
A: Service Level Objective — a meta ("p95 < 3s em 99% do tempo").

**Q: O que é SLA?**
A: Service Level Agreement — o contrato legal ("reembolso se > 1h fora do ar/mês").

**Q: O que é error budget?**
A: `SLO 99.5% → 0.5%` de erro/mês. Se queimou, congelar feature e focar em reliability.

**Q: O que é Golden Signals?**
A: Latency, Traffic, Errors, Saturation (Google SRE). 4 sinais universais.

**Q: RED × USE?**
A: RED (Rate, Errors, Duration) para serviços. USE (Utilization, Saturation, Errors) para recursos (CPU, disco).

**Q: Como montar dashboard?**
A: SLO no topo (executivo), Golden Signals no meio (SRE), drill-down por dimensão embaixo.

**Q: Quando alertar?**
A: Sintoma (usuário com erro), não causa (CPU alta). Com SLO, não em 1 ponto isolado.

**Q: Multi-window alert?**
A: 1h e 6h queimando = critical. 1h só = warning. Evita falso positivo por spike.

**Q: Alerta sem runbook?**
A: Pior que não ter alerta. Todo `critical` precisa de runbook (sintoma, diagnóstico, mitigação).

**Q: Prometheus × Langfuse?**
A: Prometheus = métricas (RED/USE). Langfuse = traces (LLM-específico). Complementares.

**Q: O que é OpenTelemetry?**
A: Padrão aberto para métricas + logs + traces em um SDK só. Exporta para Prometheus/Jaeger/Loki.

**Q: `top_span_lento` mal formatado — como corrigir?**
A: `(nome, float)` em vez de `(nome, list)`. `[(nome, perc(lats, 95)) for nome, lats in sorted(...)]`.

**Q: Por que Judge score 4.2 mostra ⚠️?**
A: Render assumiu "lower is better" para todo mundo. Para "maior é melhor", adicionar `op=">="` no dict.

---

## 10. TAGS DE BUSCA

`#evaluation #avaliacao #metricas #f1 #precision #recall #accuracy #bleu #rouge #bertscore`
`#retrieval #mrr #ndcg #precision-at-k #recall-at-k #rag #ragas`
`#llm-as-judge #judge #rubric #pairwise #listwise #pointwise`
`#position-bias #verbosity-bias #self-preference #cohens-kappa #calibracao`
`#tracing #trace #span #langfuse #sampling #tail-based #pii`
`#observabilidade #sli #slo #sla #error-budget #golden-signals #red #use`
`#dashboard #alerta #alertmanager #prometheus #grafana #opentelemetry`
`#faithfulness #answer-relevancy #context-precision #context-recall`
`#deepeval #ragas #eval-set #golden-set #judge-medio`
`#eai-08 #07-evaluation #submodulo-evaluation-observability`

---

**Versão: 1.0**
**Módulo pai:** `EAI_08_AI_Engineering`
**Submódulo:** `07_Evaluation_e_Observability`
**Última atualização:** `Novembro 2026`

---
