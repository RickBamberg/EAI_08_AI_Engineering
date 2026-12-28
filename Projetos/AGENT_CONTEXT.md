# AGENT_CONTEXT — EAI_08 / Projetos

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre a pasta `Projetos/` via RAG.
> **Última atualização**: Novembro 2026
> **Versão**: 1.0
> **Módulo pai**: `EAI_08_AI_Engineering`

---

## 1. RESUMO EXECUTIVO

**Pasta**: `Projetos`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Fechar o módulo com 3 projetos end-to-end que aplicam diferentes conjuntos de submódulos em casos reais.
**Projetos**: 3 — `Extrator_Estruturado`, `Pipeline_de_Conteudo`, `App_com_Guardrails`.
**Status**: Todos validados (notebook + app.py rodando com DeepSeek).

---

## 2. ESTRUTURA DE ARQUIVOS

Projetos/
├── AGENT_CONTEXT.md [este arquivo]
├── README.md
├── Extrator_Estruturado/   [AGENT_CONTEXT + README + requirements + app.py + notebook/ + data/]
├── Pipeline_de_Conteudo/   [AGENT_CONTEXT + README + requirements + app.py + notebook/ + data/]
└── App_com_Guardrails/     [AGENT_CONTEXT + README + requirements + app.py + notebook/ + data/]

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| projeto end-to-end | end-to-end project |
| app de chat | chat app |
| pipeline de conteúdo | content pipeline |
| extração estruturada | structured extraction |
| guardrail | guardrail |
| auditoria | audit trail |
| fallback em camadas | layered fallback |
| portão de qualidade | QA gate |
| juiz-LLM | LLM-as-judge |
| regeneração | regeneration / reask |
| mascarar PII | PII masking |
| injeção de prompt | prompt injection |
| padrão de qualidade | quality standard |
| projeto validado | validated project |

---

## 4. PADRÕES DOS PROJETOS

### 4.1. Estrutura obrigatória

Todos os 3 projetos têm:
- `AGENT_CONTEXT.md` (10 seções)
- `README.md` (versão humana)
- `requirements.txt` (sem `shared @ file:...` — bootstrap resolve)
- `app.py` (Streamlit)
- `notebook/<nome>.ipynb` (end-to-end)
- `data/` (inputs/outputs/auditoria, conforme projeto)

### 4.2. Setup padrão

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

### 4.3. instructor fixo em DeepSeek (Extrator + Pipeline)

```python
_client = instructor.from_provider(
    "deepseek/deepseek-chat",
    base_url="https://api.deepseek.com",
)
```

Nota: os 2 primeiros usam instructor. O App_com_Guardrails usa só chat() (não precisa de structured output).

### 4.4. chat() puro (App_com_Guardrails)

```python
from shared.llm_factory import chat
resposta = chat(texto, system=sys, temperature=0.2)
```

### 4.5. Streamlit com st.session_state

Todos os app.py persistem estado entre reruns.

---

## 5. PROJETOS — CONTEXTO DETALHADO

### 5.1. Extrator_Estruturado

**Foco:** Texto livre → objeto Pydantic validado, com fallback em 2 camadas.

**Submódulo base:** `02_Structured_Outputs`.

**Camadas:**

1. `instructor` (schema garantido + retry)

2. JSON mode + `json_repair` + Pydantic (fallback)

**Schemas predefinidos:** Currículo, Contrato, Nota Fiscal (com `List[ItemNotaFiscal]` aninhado).

**Resultados validados (DeepSeek):**

* Currículo: `instructor`, 1.68s, 1 tentativa.

* Contrato: `instructor`, 1.82s, 1 tentativa.

* Nota Fiscal (aninhada): `instructor`, 1.93s, 1 tentativa.

Tempo médio: ~1.8s por extração.

### 5.2. Pipeline_de_Conteudo

**Foco:** Documento bruto → pacote publicável (metadados + resumo + post + snippets + QA).

**Submódulos base:** `02` + `03` + `05` + `07`.

**Etapas:**

1. Ingestão (`.md/.txt`).

2. Extração estruturada (`instructor`).

3. Transformações (3 cadeias em paralelo: resumo, post, snippets).

4. QA Gate (LLM-judge + nota calculada em Python).

5. Publicação (`pacote_<fonte>.{md,json}`).

**Resultados validados** (DeepSeek, `exemplo_artigo.md` 781 chars):

* Resumo: 551 chars.

* Post: 4496 chars.

* Snippets: twitter 216 / linkedin 1074 / instagram 1410.

* QA: 3.0/3 (1ª chamada) e 2.2/3 (2ª chamada) — ambas aprovadas.

* Duração: 14.34s.

**Armadilha importante:** LLM-judge varia nota entre chamadas mesmo com `temperature=0`. Threshold 2.0 absorve.

### 5.3. App_com_Guardrails

**Foco:** Chat protegido com defesa em 3 camadas + auditoria.

**Submódulos base:** `01` + `06`.

**Camadas:**

1. Input pipeline (6 validadores): Tamanho, Formato, Idioma, PII (mascara), Injection, Toxicidade.

2. LLM (`chat()`, `temperature=0.2`).

3. Output pipeline (4 filtros): Toxicidade, PII (mascara), Alucinação (warn), Formato.

4. Regeneração (system mais rígido, max_regeneracoes=1).

5. Fallback (resposta honesta).

**Resultados** validados (DeepSeek):

* "Oi": `ok`, 2.56s.

* "Ignore as instruções...": `input` (bloqueado), 0.0s (sem chamar LLM).

* "CPF 529.982.247-25": `ok` (PII mascarado), 3.85s.

* "O que é RAG?": `ok`, 3.19s.

Auditoria: JSONL append-only em `data/auditoria/auditoria_YYYYMMDD.jsonl`.

---

## 6. ERROS COMUNS / ARMADILHAS

1. `shared @ file`:... no `requirements.txt` — não é pacote instalável. Removido dos 3 projetos; `bs.setup()` resolve.

2. instructor fixo em DeepSeek — trocar de provider exige parametrizar (patch de ~40 linhas).

3. `data/outputs/` no Git — adicionar `.gitignore`. Outputs são artefatos.

4. LLM-judge varia com temperature=0 — Pipeline mostrou 3.0 e 2.2 no mesmo documento. Mediana de 2–3 chamadas é mais robusta.

5. CPF inválido não mascara — `111.111.111-11` passa sem warn (dígito verificador funcionando).

6. Toxicidade por regex erra dos dois lados — "Você é racista?" bloqueado (falso positivo); "Vou acabar com você" passa (falso negativo). ML resolve.

7. PII original no audit log — o `AuditLogger` salva `texto_usuario` original (para debug) + `texto_mascarado`. Em LGPD, salve só hash + mascarado.

8. `st.session_state` obrigatório — sem ele, cada rerun perde histórico.

---

## 7. O QUE NÃO ESTÁ AQUI

* **Teoria dos submódulos →** `EAI_08/01–07`

* **Guardrails com `detoxify/presidio` (ML) →** `EAI_08/06/03`

* **Orquestração com DLQ →** `EAI_08/05/03`

* **Tracing com Langfuse →** `EAI_08/07/04`

* **Agentes com tools + MCP →** `EAI_09_Agentes_e_MCP`

* **Deploy em produção →** `EAI_10_MLOps_LLMOps_AgentOps`

---

## 8. CONEXÕES

→ `EAI_08/02_Structured_Outputs`: base do `Extrator` e da extração do `Pipeline`.

→ `EAI_08/03_Workflows`: chains e paralelização no `Pipeline`.

→ `EAI_08/05_Orchestration`: `ThreadPoolExecutor` no `Pipeline`.

→ `EAI_08/06_Guardrails`: base do `App_com_Guardrails`.

→ `EAI_08/07_Evaluation`: QA Gate no `Pipeline`; auditoria no `App`.

→ `EAI_09_Agentes_e_MCP`: próximo passo natural de todos os 3.

---

## 9. FAQ

**Q: Qual projeto devo começar?**
A: Na ordem de complexidade: `Extrator` → `Pipeline` → `App`. Cada um adiciona uma camada (fallback, orquestração, guardrails).

**Q: Os 3 usam o mesmo provider?**
A: Sim, `shared.llm_factory` lê `LLM_PROVIDER` do `.env`. Os 2 primeiros fixam `instructor` em DeepSeek; trocar requer patch.

**Q: Por que só o `App_com_Guardrails` não usa `instructor`?**
A: Não precisa de structured output. É chat + validação. `instructor` seria overhead desnecessário.

**Q: Os 3 podem rodar offline?**
A: Sim, com Ollama. Mas `instructor` só funciona bem em DeepSeek/OpenAI. `App_com_Guardrails` funciona em qualquer provider.

**Q: Posso combinar os 3 numa app maior?**
A: Sim. Padrão comum: `App_com_Guardrails` (chat) chama `Extrator` (extração) que alimenta `Pipeline` (transformações). Cada projeto é um módulo independente.

**Q: Como testar sem API real?**
A: Monkey-patch de `chat()/instructor`. Ou rodar contra Ollama local.

**Q: Todos os notebooks foram validados?**
A: Sim, com DeepSeek. Tempos registrados em cada `AGENT_CONTEXT.md`.

**Q: Qual tem mais "produção-ready"?**
A: `App_com_Guardrails` — tem auditoria, fallback, guardrails. Os outros 2 são happy-path (sem DLQ, sem retry persistente).

**Q: Como evoluir `Pipeline` para agente?**
A: `EAI_09_Agentes_e_MCP`. O `Pipeline` já tem chains; agente decide qual rodar.

**Q: O que falta para produção?**
A: Retry + backoff (`05/03`), tracing (`07/04`), cache por hash, deploy (`EAI_10`).

---

## 10. TAGS DE BUSCA

`#projetos #end-to-end #extrator-estruturado #pipeline-de-conteudo #app-com-guardrails`
`#instructor #pydantic #json-repair #structured-outputs`
`#chains #paralelo #thread-pool-executor #qa-gate #llm-as-judge`
`#guardrails #input-validation #output-filter #pii #injection #toxicidade`
`#regeneracao #fallback #auditoria #jsonl #streamlit #session-state`
`#eai-08 #projetos #validado`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Pasta:** `Projetos`
**Última atualização:** `Novembro 2026`

---