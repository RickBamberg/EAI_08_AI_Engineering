# AGENT_CONTEXT — EAI_08 / Projetos / Pipeline_de_Conteudo

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este projeto via RAG.
> **Última atualização**: Novembro 2026
> **Versão**: 1.0
> **Projeto pai**: `EAI_08_AI_Engineering/Projetos`

---

## 1. RESUMO EXECUTIVO

**Projeto**: `Pipeline_de_Conteudo`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Fechar o ciclo do `02_Structured_Outputs` + `03_Workflows` + `05_Orchestration` + `07_Evaluation` num **pipeline de produção**: recebe documento cru, entrega pacote de conteúdo publicável (metadados, resumo, post, snippets, QA).
**Deliverables**: `AGENT_CONTEXT.md` + `README.md` + `requirements.txt` + `app.py` + `notebook/pipeline.ipynb` + `data/`.
**Uso real**: pré-processar artigos/notícias antes de publicar em blog, newsletter ou redes sociais.

---

## 2. ESTRUTURA DE ARQUIVOS

Projetos/Pipeline_de_Conteudo/
├── AGENT_CONTEXT.md [este arquivo]
├── README.md
├── requirements.txt
├── app.py [Streamlit]
├── notebook/
│   └── pipeline.ipynb [notebook end-to-end]
└── data/
    ├── inputs/
    │   ├── exemplo_artigo.md
    │   └── exemplo_noticia.txt
    └── outputs/
        └── pacote_<fonte>.{md,json}

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| pipeline de conteúdo | content pipeline |
| documento bruto | raw document |
| metadados | metadata |
| resumo curto | TL;DR / short summary |
| post longo | long-form post |
| trecho social | social snippet |
| portão de qualidade | QA gate |
| juiz-LLM | LLM-as-judge |
| nota composta | weighted score |
| fidelidade | faithfulness |
| coesão | cohesion |
| pacote publicável | content package |
| extração estruturada | structured extraction |
| esquema Pydantic | Pydantic model |
| reparo de JSON | JSON repair |
| publicação | publication |
| reprocessamento | reprocessing |
| idempotência (por hash) | idempotency (by hash) |

---

## 4. PADRÕES DO PROJETO

### 4.1. Setup padrão (app.py e notebook)

```python
_p = Path(__file__).resolve().parent  # app.py
# ou:  _p = Path.cwd().resolve()      # notebook
while _p != _p.parent and not (_p / 'shared').is_dir():
    _p = _p.parent
sys.path.insert(0, str(_p))

import shared.bootstrap as bs
bs.setup()

from dotenv import load_dotenv
load_dotenv(bs.get_project_root() / '.env')

from shared.llm_factory import get_provider_info
_info = get_provider_info()
```

### 4.2. Extração com Instructor (DeepSeek)

```python
_client = instructor.from_provider(
    "deepseek/deepseek-chat",
    base_url="https://api.deepseek.com",
)

meta = _client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "system", "content": system},
              {"role": "user",   "content": user}],
    response_model=Metadados,
    max_retries=2,
    temperature=0.0,
)
```

### 4.3. Paralelização das transformações

```python
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
    f1 = ex.submit(gerar_resumo,  doc, meta)
    f2 = ex.submit(gerar_post,    doc, meta)
    f3 = ex.submit(gerar_snippets, doc, meta)
    resumo, post, snippets = f1.result(), f2.result(), f3.result()
```

### 4.4. QA gate com nota calculada em Python

```python
def calcular_nota(criterios: dict) -> float:
    f = criterios.get("fidelidade", 0)
    c = criterios.get("clareza", 0)
    k = criterios.get("coesao", 0)
    weighted = f * 0.5 + c * 0.3 + k * 0.2
    if f <= 1: return round(min(weighted, 1.0), 2)   # gate progressivo
    if f == 2: return round(min(weighted, 2.2), 2)
    return round(weighted, 2)
```

### 4.5. Reparo de JSON (do LLM-judge)

```python
import json_repair
dados = json_repair.repair_json(raw, return_objects=True)
criterios = dados.get("criterios", {}) if isinstance(dados, dict) else {}
```

### 4.6. Persistência do pacote

```python
(OUTPUT_DIR / f"pacote_{stem}.md").write_text(pacote_md, encoding="utf-8")
(OUTPUT_DIR / f"pacote_{stem}.json").write_text(
    json.dumps({...}, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
```

---

## 5. ETAPAS DO PIPELINE

### 5.1. Etapa 1 — Ingestão

**Função:** `carregar_documento(caminho) -> Documento`

* Lê `.md` / `.txt` (UTF-8).

* Remove caracteres de controle (`\x00-\x08, \x0b-\x1f, \x7f`).

* Normaliza espaços e 3+ newlines.

* Conta: `n_chars`, `n_tokens_est = n_chars` // 4, n_paragrafos.

**Dataclass** Documento(`texto`, `fonte`, `n_chars`, `n_tokens_est`, `n_paragrafos`).

**Resultado validado** (exemplo `exemplo_artigo.md`): 781 chars, 195 tokens, 8 parágrafos.

### 5.2. Etapa 2 — Extração estruturada (Pydantic + Instructor)

**Schema** `Metadados`:

* `titulo`: str (5–120 chars)

* `topico`: str (3–60 chars)

* `resumo_curto`: str (40–400 chars)

* `tags`: List[str] (3–8 itens)

* `entidades`: List[str] (opcional)

* `sentimento`: `Literal["positivo","neutro","negativo"]`

**System prompt:** "Você extrai metadados estruturados. Nunca invente fatos."
**Input do LLM:** primeiros ~6000 chars do documento (context window).
**Temperatura:** 0.0 (extração precisa ser determinística).

### 5.3. Etapa 3 — Transformações (chains + paralelo)

Três cadeias rodam em paralelo via `ThreadPoolExecutor`:

1. Resumo — `chain sequencial`: `ângulo central → 3 bullets`.

2. Post — chain: outline (4 seções) → post 500-700 palavras.

3. Snippets — fan-out de 3 canais (`twitter` 280, `linkedin` 1300, `instagram` 2200) em paralelo.

Temperaturas: `0.2` (resumo), `0.4` (post), `0.5` (snippets).

**Resultado validado** (exemplo `exemplo_artigo.md`):

* Resumo: 551 chars.

* Post: 4496 chars.

* Snippets: twitter 216 / linkedin 1074 / instagram 1410.

### 5.4. Etapa 4 — QA Gate (LLM-as-judge)

**Critérios** (escala 0–3): `fidelidade`, `clareza`, `coesao`.
**Padrão correto:** LLM só extrai os critérios, Python calcula a nota composta com gate progressivo.
**Threshold:** `nota >= 2.0` → `✅ APROVADO`; senão `⚠️ REPROVADO`.

**Resultado validado** (2 execuções no mesmo documento):

* 1ª chamada (célula 12): 3.0/3 — critérios `{fidelidade: 3, clareza: 3, coesao: 3}`.

* 2ª chamada (célula 16): 2.2/3 — critérios diferentes, mesma nota final aprovada.

### 5.5. Etapa 5 — Publicação

Monta dois arquivos por documento:

* `pacote_<stem>.md` — pacote legível (título, metadados, resumo, post, snippets, QA).

* `pacote_<stem>.json` — mesmo conteúdo em JSON estruturado (para integração).

* Rodapé com timestamp, fonte e nota de QA (rastreabilidade).

Tempo médio por documento (DeepSeek, 3 chamadas paralelas + instructor + QA): ~14s.

---

## 6. ERROS COMUNS / ARMADILHAS

1. **Context window:** documentos > 32k tokens precisam de chunking antes da extração (este projeto assume ≤ 16k).

2. **Instructor + `max_retries=2`:** se o schema for impossível, levanta `InstructorRetryException` — capturar e cair em fallback honesto (`metadados=None`).

3. **QA gate com LLM: **o LLM pode retornar JSON com markdown em volta; usar json_repair (não `json.loads` cru).

4. **ThreadPool + rate limit:** 3 workers é conservador. Não subir sem antes monitorar 429.

5. **Título duplicado:** o LLM pode gerar título parecido com `topico`. Se `titulo == topico`, regenerar com system pedindo headline.

6. **`json_repair` não valida schema:** se o LLM inventar criterios: null, `calcular_nota` cai em 0 para todos — nota final 0 → reprovado. Isso é o comportamento correto.

7. **Snippets truncados: **[`:limite`] pode cortar no meio de palavra. Aceitável para produção; para publicação final, refinar.

8. **Idempotência:** rodar 2× gera 2 arquivos idênticos (com sobrescrita). Cache por hash do documento é melhoria futura.

9. **LLM-judge com** `temperature=0.0` **ainda varia nota entre chamadas:** mesmo documento, mesmo prompt, notas 3.0 e 2.2 foram observadas na validação. `temperature=0` reduz, mas não elimina variabilidade. Em produção, rode o QA 2–3× e use a mediana, ou use `seed` fixa se o provider suportar. O threshold 2.0 absorve essa variação (ambas passaram).

10. `st.session_state` **no `app.py`:** sem ele, cada re-render do Streamlit recria o `PacoteConteudo` e o usuário perde o resultado.

---

## 7. O QUE NÃO ESTÁ AQUI

* **Ingestão de PDF/DOCX →** `02_Structured_Outputs/04_extracao_estruturada` (usa `pdfplumber`)

* **Chunking + Map-Reduce →** `03_Workflows/03_map_reduce_com_llm` (para docs longos)

* **Memória entre execuções →** `04_State_e_Memory` (não persiste histórico de pacotes)

* **Orquestração com falhas parciais + DLQ →** `05_Orchestration/03` (este projeto é "happy path")

* **Guardrails de conteúdo (toxicidade, PII) →** `06_Guardrails` (não valida o conteúdo gerado)

* **Tracing estruturado (Langfuse) →** `07_Evaluation_e_Observability/04`

* **Docker / deploy →** `EAI_10_MLOps_LLMOps_AgentOps`

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `EAI_08/02_Structured_Outputs`:

* Pydantic + Instructor foram introduzidos lá; aqui vão para produção.

→ `EAI_08/03_Workflows`:

* Chain sequencial (resumo), chain paralela (snippets), roteamento implícito (por canal) — todos vêm de lá.

→ `EAI_08/05_Orchestration`:

* Fan-out/fan-in via `ThreadPoolExecutor`. Se evoluir, migrar para `asyncio.gather + Semaphore`.

→ `EAI_08/07_Evaluation_e_Observability`:

* QA gate é uma aplicação direta de LLM-as-judge. Falta integração com Langfuse.

→ `EAI_08/Projetos/Extrator_Estruturado`:

* A extração de metadados é uma versão especializada do que o `Extrator` faz de forma genérica.

→ `EAI_09_Agentes_e_MCP`:

* Próximo passo natural: transformar o pipeline num agente que decide qual transformação rodar por documento.

---

## 9. FAQ

**Q: O pipeline é determinístico?**
A: Parcialmente. As chamadas LLM têm `temperature > 0` em geração. A extração é `temperature=0.0`. Para produção, fixar `seed + temperatura` 0 em tudo (custo de qualidade).

**Q: Posso usar outro provider?**
A: Sim — trocar base_url e model no `instructor.from_provider`. `chat()` do `shared.llm_factory` já abstrai. Mas DeepSeek é o provider de referência do curso.

**Q: Como lidar com documentos gigantes?**
A: Chunking + Map-Reduce (ver `03_Workflows/03`). Este projeto assume ≤ 16k tokens. Acima disso, pré-processar antes.

**Q: Como o QA funciona?**
A: LLM avalia 3 critérios (0–3) → Python calcula nota composta (pesos 0.5/0.3/0.2) → gate progressivo trava fidelidade baixa → threshold 2.0.

**Q: Por que o LLM não calcula a nota?**
A: LLMs são ruins em aritmética com pesos. Melhor padrão: LLM extrai julgamentos, Python calcula a nota. Isso evita "nota 3.0 com fidelidade 0".

**Q: Por que a nota mudou de 3.0 pra 2.2 na segunda chamada?**
A: temperature=0 reduz mas não elimina variabilidade. O LLM-judge "olha" o pacote de ângulos levemente diferentes a cada chamada. Threshold 2.0 absorve a variação. Em produção: 2–3 chamadas + mediana.

**Q: Como testar sem API real?**
A: instructor tem `Mode.JSON` que pode ser mockado. Alternativa: `monkey-patch` de `chat()` para smoke test do encadeamento.

**Q: O `app.py` precisa do notebook para funcionar?**
A: Não. O `app.py` reimplementa as funções inline (mesmo código). Mas os arquivos em `data/inputs/` precisam existir (o notebook cria na 1ª execução — ou você põe os seus).

**Q: Como estender para mais canais sociais?**
A: Adicionar canal em limites = `{..., 'threads': 500, 'mastodon': 500}`. `ThreadPoolExecutor(max_workers=len(limites)).

**Q: O que acontece se o QA reprovar?**
A: No notebook, mostra ⚠️ REPROVADO. No `app.py`, mostra alerta e permite "Regenerar". Política de `auto-retry` com system mais rígido é exercício (ver `05_Orchestration/03`).

**Q: Como lidar com pacotes duplicados?**
A: Idempotência por hash do documento. Melhoria futura — hoje o pipeline sobrescreve.

**Q: O `data/outputs/` deve ir pro Git?**
A: Não. Adicionar `.gitignore` com `data/outputs/*` (manter `.gitkeep`). Os outputs são artefatos, não código.

**Q: Tempo médio por documento?**
A: ~14s com DeepSeek (medido). Notebook com `exemplo_artigo.md` (781 chars).

---

## 10. TAGS DE BUSCA

`#pipeline-de-conteudo #content-pipeline #end-to-end #projeto`
`#ingestao #extracao-estruturada #pydantic #instructor #deepseek`
`#chains #sequencial #paralelo #thread-pool-executor #fan-out`
`#llm-as-judge #qa-gate #fidelidade #clareza #coesao #nota-composta`
`#json-repair #publicacao #pacote #markdown #json`
`#streamlit #app-py #notebook`
`#eai-08 #projetos #pipeline-de-conteudo`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Projeto:** `Pipeline_de_Conteudo`
**Última atualização:** `Novembro 2026`

---