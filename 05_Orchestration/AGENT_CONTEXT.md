# AGENT_CONTEXT — EAI_08 / 05_Orchestration

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este submódulo via RAG.
> **Última atualização**: Novembro 2026
> **Versão**: 1.0
> **Submódulo pai**: `EAI_08_AI_Engineering`

---

## 1. RESUMO EXECUTIVO

**Submódulo**: `05_Orchestration`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Ensina a **coordenar múltiplas chamadas LLM** com padrões
determinísticos, execução assíncrona e tratamento robusto de falhas parciais.
**Notebooks**: 3, todos novos.

---

## 2. ESTRUTURA DE ARQUIVOS

05_Orchestration/  
├── AGENT_CONTEXT.md [este arquivo]  
├── README.md [versão humana]  
├── 01_padroes_de_orquestracao.ipynb  
├── 02_orquestracao_assincrona.ipynb  
└── 03_tratamento_de_falhas_parciais.ipynb  

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| orquestração | orchestration |
| fluxo de trabalho | workflow |
| cadeia | chain |
| ramificação / leque | fan-out |
| junção | fan-in |
| roteamento | routing |
| roteador | router |
| supervisor | supervisor |
| padrão de orquestração | orchestration pattern |
| portão de validação | gate |
| programação assíncrona | async programming |
| corrotina | coroutine |
| semáforo | semaphore |
| cancelamento | cancellation |
| recuo exponencial | exponential backoff |
| tremulação (anti-manada) | jitter |
| disjuntor | circuit breaker |
| fila de mensagens mortas | dead-letter queue (DLQ) |
| taxa de sucesso | success rate |
| sucesso parcial | partial success |

---

## 4. PADRÕES DO SUBMÓDULO

### 4.1. Setup padrão (todos os notebooks)

```python
_p = Path.cwd().resolve()
while _p != _p.parent and not (_p / 'shared').is_dir():
    _p = _p.parent
sys.path.insert(0, str(_p))

import shared.bootstrap as bs
bs.setup()

from dotenv import load_dotenv
load_dotenv(bs.get_project_root() / '.env')
```

### 4.2. Pipeline sequencial

```python
class PipelineSequencial:
    def __init__(self, steps, verbose=True): ...
    def run(self, entrada) -> str: ...
```

### 4.3. Fan-out / fan-in

```python

def executar_paralelo(tarefas, max_workers=4, timeout=None) -> Dict[str, ResultadoParallel]:
    # ⚠️ Medir duração DENTRO do worker (não após as_completed)
```

### 4.4. Router com fallback

```python
class RouterOrquestrador:
    def _regras(self, texto) -> Optional[str]: ...   # rápido
    def _llm(self, texto) -> str: ...                # fallback
    def rotear(self, texto) -> str: ...
```

### 4.5. Supervisor

```python
class Supervisor:
    def __init__(self, especialistas, max_iter=4): ...
    def run(self, objetivo) -> Dict: ...
```

### 4.6. Gate + repair

```python
def pipeline_com_gate(entrada, max_repair=2) -> GateResult:
    # tenta N× reparar se `gate_json` falhar
```

### 4.7. chat_async (notebook 02)

```python
async def chat_async(prompt, system=None) -> str:
    r = await _client.chat.completions.create(...)
    return _strip_safety(r.choices[0].message.content or "")
```

### 4.8. Retry + backoff + jitter

```python
@retry_async(max_tentativas=4, base=0.5, cap=8.0, jitter="full")
async def chamada_instavel(): ...
```

### 4.9. Circuit Breaker

```python
class CircuitBreaker:
    # estados: CLOSED → OPEN → HALF_OPEN → CLOSED
    async def chamar(self, fn, *args, **kw): ...
```

### 4.10. DLQ

```python
class DLQ:
    def enviar(self, prompt, system, erro, tentativas, **meta): ...
    def listar(self, dia=None) -> List[Dict]: ...
```

---

## 5. NOTEBOOKS — CONTEXTO DETALHADO

### 5.1. `01_padroes_de_orquestracao.ipynb`

**Conceitos:**

* 6 padrões: Sequencial, Paralelo, Roteamento, Supervisor, Map-Reduce, Gate.

* Diferença fundamental: orquestração = **código decide**; agente = **LLM decide**.

* Trace estruturado (`step`, `duracao`, `chars`).

* Limite de iteração em qualquer padrão com loop.

**Resultados validados:**

* **Pipeline:** 15.37s total; extrair_topico dominou (13.59s).

* **Fan-out:** 2.31s para 3 análises paralelas.

* **Router:** 5/5 roteados — mas "`pagamento duplicado` + `estorno`" caiu em
`comercial` (regra pagamento checada antes de estorno) — não é bug,
é a vida real e a ordem das regras importa.

* **Supervisor:** 2 iterações, chamou só `seguranca`, consolidou correto.

* **Gate:** 3/3 passaram no 1º try; aceita {`"nome":null,"idade":null`} como válido.

* **Sequencial 5.66s × Paralelo 2.53s** → 55% de ganho.

**Armadilhas:**

1. `executar_paralelo` mede duração errada — `t = time.time()` capturado
após `as_completed` mostra 0.00s. Medir dentro do worker (ver Célula 7).

2. Ordem das regras do router — `pagamento` casa antes de estorno;
reordenar se quiser priorizar financeiro.

3. Supervisor pode não chamar todos os especialistas — é por design
(economia), mas pode surpreender quem espera revisão completa.

---

### 5.2. `02_orquestracao_assincrona.ipynb`

**Conceitos:**

* `asyncio.gather` — concorrência via coroutines (não threads).

* `Semaphore(N)` — throttle controlado (obrigatório em produção).

* `wait_for(coro, timeout)` — timeout sem travar.

* `Task.cancel()` — cancelamento cooperativo (re-raise `CancelledError`).

* `TaskGroup` (Python 3.11+) — cancelamento automático em falha.

* **Jupyter/Windows:** await direto nas células; nunca asyncio.run().

**Resultados validados:**

* `gather` (3 tarefas): 3.75s.

* `Semaphore(3`) (10 tarefas × 0.6s): exatos 2.43s ≈ 10×0.6/3 — throttle
funcionando perfeitamente (batches `0-1-2 → 3-4-5 → 6-7-8 → 9`).

* **Timeout:** caso 1 estourou (0.5s < 5s); caso 2 passou em 10s.

* **Cancelamento:** tarefa de 10s cancelada em 0.3s (limpo).

* `TaskGroup:` total 0.31s vs 2.0s sem cancelamento.

* **Benchmark** `ThreadPool` × `asyncio` (5 chamadas):

    * `ThreadPool`: **2.58s**

    * `asyncio`: **1.57s** (~39% mais rápido já com N=5, graças a AsyncOpenAI/httpx puro).

* Pipeline async (5 análises, `Semaphore(3)`): 2.81s.

**Armadilhas:**

1. Comentário errado no notebook original: dizia "para 5 chamadas ambos empatam" —
os dados provam o contrário (~39% de ganho). Ganho vem do `httpx` puro sem thread extra.

2. `gather` não cancela irmãs em falha — usar `TaskGroup` quando falha
parcial não faz sentido.

3. `CancelledError` nunca é transiente — sempre re-raise, nunca engula.

4. `AsyncOpenAI` é obrigatório — usar `OpenAI` (sync) em `async def`
bloqueia o event loop.

---

### 5.3. `03_tratamento_de_falhas_parciais.ipynb`

**Conceitos:**

* **Classificação de falhas** — transiente (429/5xx/timeout) × definitivo (401/400).

* **Retry + backoff exponencial + jitter (full/equal/none)**.

* **Circuit Breaker** — CLOSED/OPEN/HALF_OPEN.

* **Fallback em cadeia** — provider → modelo → cache → default.

* **Dead-Letter Queue** — JSONL append-only, por dia.

* **Fan-out resiliente** — sucesso parcial com taxa + DLQ.

* **Pipeline completo** — CB → retry → fallback → DLQ, com métrica `fonte`.

**Resultados validados:**

* **Classificação:** 429/503/Timeout → transiente; 401/400 → definitivo.
⚠️ `_FakeAuth` caiu em transiente por bug de nomenclatura (ver armadilha 1).

* **Retry: 2 falhas → sucesso na 3ª (espera 0.13s, 0.04s)**.

* **Circuit Breaker:** 2 falhas → OPEN; após timeout → HALF_OPEN → teste → CLOSED.
3 chamadas reais ao serviço em 3 tentativas (a 3ª foi cortada pelo CB).

* **Fallback:** primário (503) → secundário (timeout) → terciário (sucesso em 2.97s).

* **DLQ:** 1 item persistido por execução; arquivo acumula no dia (2 itens após 2 execuções).

* Fan-out resiliente: 5/6 sucessos (83%); `fail_1` foi para DLQ.

* **Pipeline resiliente:** cenário 1 = `fonte: primario`, cenário 2 = `fonte: fallback`.

**Armadilhas:* 

1. **Classificador falha para nomes parciais** — `_FakeAuth` (sem "Authentication")
cai no fallback `transiente`. Fix: `checar` por "`Auth`" (cobre `Auth`,
`Authentication`, `AuthenticationError`).

2. **Log do CB confuso** — `print` dentro de `_registrar_falha` aparece antes
do `[N]` ❌ do loop, dando a impressão de que abriu após 1 falha. Fix:
mover info para o print do loop com `estado` e `falhas` visíveis.

3. **DLQ acumula entre execuções** — `dlq_YYYYMMDD.jsonl` é append-only.
Rodar o notebook 2× → 2 itens na base. Não é bug, é histórico do dia.

4. **Retry em 401 é desperdício** — classificar corretamente antes de retentar
(não usar retry cego).

5. **Circuit Breaker não é global** — deve ser por (provider + endpoint),
senão um serviço caído derruba os outros.

---

## 6. ERROS COMUNS / ARMADILHAS

1. `asyncio.run()` **dentro do Jupyter** — `RuntimeError: Event loop is already running`.
Usar `await` direto nas células.

2. `await` **dentro de** `for/try/if` **no top-level do Jupyter** — `SyntaxError`: '`await`' outside function. Só `await expr()` **direto** funciona no topo.
Se precisar de controle de fluxo, encapsule em async def `demo_x(): ...` e
chame `await demo_x()`.

3. `CancelledError` **engolido** — quebra propagação de cancelamento. Sempre `raise`.

4. `gather` **sem** `return_exceptions=True` — uma falha cancela tudo (usar
TaskGroup se for intencional; `return_exceptions=True` se não for).

5. **Sem** `Semaphore` — 100 chamadas simultâneas = 429 e custo alto.

6. **Sem** `wait_for` — uma chamada travada bloqueia o pipeline inteiro.

7. **Backoff sem jitter** — efeito manada (1000 clientes retentam juntos → 429 de novo).

8. **Circuit Breaker sem timeout** — fica OPEN para sempre.

9. **DLQ sem contexto** — sem `meta` você não sabe de onde veio a falha.

10. **Fallback infinito** — mais de 2 níveis vira labirinto de debug.

11. **Medir duração no lugar errado** — `time.time()` após `as_completed` mede
leitura do resultado, não execução.

---

## 7. O QUE NÃO ESTÁ AQUI

* **Padrões individuais básicos (chains, routing, map-reduce) →** `03_Workflows`

* **Memória e estado persistente →** `04_State_e_Memory`

* **Guardrails de conteúdo →** `06_Guardrails`

* **Observabilidade e avaliação →** `07_Evaluation_e_Observability`

* **Agentes autônomos (ReAct, MCP) →** `EAI_09_Agentes_e_MCP`

* **Deploy em produção (containers, MLOps) →** `EAI_10_MLOps_LLMOps_AgentOps`

* **Reranking, hybrid search em RAG →** `EAI_07/04_RAG`

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `03_Workflows`:

* Padrões básicos (seq, par, route, map-reduce) foram introduzidos lá.
Este módulo adiciona Supervisor e Gate, além de formalizar os demais.

→ `04_State_e_Memory`:

* `PersistentMemoryStore` pode guardar traces de execução e métricas.

* DLQ pode usar `JSONStore/SQLiteStore` como backend.

→ `06_Guardrails`:

* Gates de qualidade (JSON válido, classificação) complementam guardrails
de conteúdo (toxicidade, PII).

→ `07_Evaluation_e_Observability`:

* Métricas de fonte (primario/fallback/dlq), taxa de retry e circuit
state viram dashboards e alertas.

→ `EAI_09_Agentes_e_MCP`:

* Supervisor é o precursor de orquestração multi-agente; `TaskGroup +
Semaphore` escalam para `MCP` servers.

→ `EAI_10/AgentOps`:

* Retry, CB, DLQ e tracing de orquestração viram runtime de produção.

---

## 9. FAQ

**Q: O que é orquestração de LLM?**
A: Coordenar múltiplas chamadas LLM (e ferramentas) para resolver uma tarefa que uma chamada só não resolve bem. O código decide o fluxo (diferente de agente, onde o LLM decide).

**Q: Qual a diferença entre workflow e agente?**
A: Workflow é determinístico (sempre o mesmo caminho, definido em código). Agente é autônomo (LLM decide próximo passo). Orquestração é o degrau intermediário: pipelines complexos, mas determinísticos.

**Q: Quando usar Sequencial?**
A: Quando etapas são dependentes (B precisa do output de A). Simples, debugável, latência = soma de todas.

**Q: Quando usar Paralelo?**
A: Quando etapas são independentes. Latência = a da tarefa mais lenta. `ThreadPoolExecutor` (sync) ou `asyncio.gather` (async).

**Q: Quando usar Supervisor?**
A: Quando a ordem das sub-tarefas não é conhecida a priori. O supervisor (LLM) decide quem chamar e quando parar. Mais flexível, mas com custo do supervisor + risco de loop (limitar iterações).

**Q: O que é um Gate?**
A: Portão de qualidade entre etapas. Se a saída é JSON, o gate valida com `json.loads`. Se falhar, aciona "repair" (tenta corrigir) até N vezes. Contém falhas — evita propagação.

**Q: `ThreadPoolExecutor` × `asyncio` — quando cada um?**
A: Poucas chamadas (<20) → ThreadPool é suficiente. Muitas ou streaming → `asyncio` escala (coroutines usam KB, threads usam ~8 MB). Na prática, `AsyncOpenAI` já ganha ~39% mesmo com N=5.

**Q: Por que o benchmark mostrou 39% de ganho com apenas 5 chamadas?**
A: `AsyncOpenAI` usa `httpx` puro (sem thread extra); `OpenAI` sync precisa de thread + overhead SSL. O ganho é de overhead, não de escala (a escala aparece em N=50+).

**Q: O que é `Semaphore`?**
A: Limita N coroutines simultâneas. O resto espera (sem gastar CPU). Fundamental para respeitar rate limit de API.

**Q: Por que `TaskGroup` em vez de `gather`?**
A: `TaskGroup` cancela as irmãs quando uma falha (falha total). `gather` não cancela (as outras continuam rodando). Se falha parcial não faz sentido → `TaskGroup`. Se sim → `gather(return_exceptions=True)`.

**Q: Como cancelar uma tarefa?**
A: `task.cancel()` pede cancelamento; a coroutine recebe CancelledError no próximo await. Sempre `re-raise` (`try/except`: `raise`), nunca engula.

**Q: Como classificar falhas antes de retentar?**
A: HTTP status: 429/5xx = transiente; 401/403/400 = definitivo. Por nome: `Timeout/Connection/RateLimit` = `transiente`; `Auth/Permission/BadRequest` = definitivo. Nunca retentar 401 (só gasta cota).

**Q: O que é backoff exponencial?**
A: Espera `base × 2^n` entre tentativas (`0.5s, 1s, 2s, 4s...`), com cap (máx 5-10s) e jitter (ruído aleatório) para evitar manada.

**Q: Por que jitter é obrigatório?**
A: Sem jitter, 1000 clientes que falharam ao mesmo tempo retentam no mesmo instante → 429 de novo. Full jitter (`random(0, base×2^n)`) é o padrão AWS.

**Q: O que é Circuit Breaker?**
A: Disjuntor com 3 estados: `CLOSED` (normal), `OPEN` (falha rápido sem chamar), `HALF_OPEN` (1 chamada de teste). Corta custo de chamar um serviço morto (µs em vez de timeout de 30s).

**Q: Quanto tempo um CB fica OPEN?**
A: Configurável (`timeout_recuperacao`). Depois, vai para `HALF_OPEN` e testa 1 chamada. Sucesso → `CLOSED`; falha → `OPEN` de novo.

**Q: Quantos CBs preciso ter?**
A: Um por (provider + endpoint). Global derruba tudo por causa de um serviço. Ex: `cb_deepseek`, `cb_openai`, `cb_anthropic` — separados.

**Q: O que é fallback?**
A: Plano B quando a rota principal falha. Pode ser: provider (`DeepSeek → OpenAI`), modelo (`chat → coder`), cache (resposta anterior), `default ("indisponível")`, degradação (resumo extrativo).

**Q: Quantos níveis de fallback?**
A: 1–2. Mais que isso vira labirinto de debug — e o fallback tem que ser melhor que morrer.

**Q: O que é DLQ?**
A: Dead-Letter Queue. Fila persistente (JSONL) para itens que esgotaram retries e fallbacks. Cada item tem `prompt`, `system`, `erro`, `tentativas`, `meta`.

**Q: DLQ é cemitério?**
A: Não — é fila de retry manual. Um job noturno relê, retenta, e remove os que recuperaram. Alertar em `taxa_dlq > 5%`.

**Q: O que é sucesso parcial?**
A: Em fan-out com 10 tarefas, 7 podem falhar e 3 ir bem — o pipeline não é tudo-ou-nada. Retornar {`sucesso, falhas, taxa`} + DLQ das falhas.

**Q: Como o notebook 03 combina tudo?**
A: Pipeline de produção em camadas: Circuit Breaker (µs) → Retry (s) → Fallback (s) → DLQ (permanente). Cada chamada retorna fonte (`primario/fallback/dlq`) para observabilidade.

**Q: Como medir se o sistema está degradado?**
A: Métricas: taxa de retry, taxa de fallback, taxa de DLQ, estado do CB (OPEN/CLOSED), latência p50/p95. Alerta em `taxa_dlq > 5%`.

**Q: `await` dentro de for no Jupyter dá erro?**
A: Sim — `SyntaxError`: '`await`' outside function. Jupyter só aceita `await` direto no topo da célula. Encapsule em `async def demo()`: ... e chame `await demo()`.

---

## 10. TAGS DE BUSCA

`#orchestration #orquestracao #workflow #chain #pipeline`
`#sequencial #paralelo #fan-out #fan-in #thread-pool-executor`
`#router #roteamento #supervisor #gate #map-reduce`
`#asyncio #async #coroutine #semaphore #wait-for #taskgroup #cancelamento`
`#retry #backoff-exponencial #jitter #circuit-breaker #fallback #dlq`
`#tratamento-de-falhas #sucesso-parcial #resiliencia #producao`
`#benchmark #latencia #openai-async #httpx`
`#eai-08 #05-orchestration #submodulo-orquestracao`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Submódulo:** `05_Orchestration`
**Última atualização:** `Novembro 2026`

---