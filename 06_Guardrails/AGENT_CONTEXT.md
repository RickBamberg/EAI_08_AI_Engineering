# AGENT_CONTEXT — EAI_08 / 06_Guardrails

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este submódulo via RAG.
> **Última atualização**: Novembro 2026
> **Versão**: 1.0
> **Submódulo pai**: `EAI_08_AI_Engineering`

---

## 1. RESUMO EXECUTIVO

**Submódulo**: `06_Guardrails`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Ensina a **camada de defesa** de apps LLM — validação
de input, filtro de output, contratos (JSON Schema, Pydantic, Instructor),
frameworks e políticas declarativas.
**Notebooks**: 4 + pasta `policies/`.

---

## 2. ESTRUTURA DE ARQUIVOS

06_Guardrails/  
├── AGENT_CONTEXT.md [este arquivo]  
├── README.md  
├── 01_validacao_de_input.ipynb  
├── 02_filtros_de_conteudo.ipynb  
├── 03_guardrails_frameworks.ipynb  
├── 04_validacao_de_output.ipynb  
└── policies/  
    ├── README.md  
    ├── CHANGELOG.md  
    ├── input_policy.yaml  
    ├── pii_policy.yaml  
    ├── injection_policy.yaml  
    └── output_policy.yaml  

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| guardrail | guardrail |
| validação de entrada | input validation |
| filtro de saída | output filter |
| cerca de proteção | guardrail (rails) |
| portão de qualidade | gate |
| injeção de prompt | prompt injection |
| vazamento de PII | PII leak |
| alucinação | hallucination |
| toxicidade | toxicity |
| verificação de contrato | schema validation |
| reparo (reask) | repair / reask |
| degradação graciosa | graceful degradation |
| política declarativa | declarative policy |
| disjuntor | circuit breaker |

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

### 4.2. ValidationResult (contrato universal)

```python
@dataclass
class ValidationResult:
    ok: bool
    motivo: Optional[str] = None
    severidade: str = "info"   # info | warn | block
    meta: dict = field(default_factory=dict)
```

### 4.3. Pipeline de input

```python
input_pipeline = GuardrailPipeline([
    TamanhoValidator(max_chars=800, max_tokens_est=200),
    FormatoValidator("texto"),
    IdiomaValidator(["latin"]),
    PIIValidator(acao="mascarar"),
    PromptInjectionValidator(),
    ToxicidadeValidator(),
])
res = input_pipeline.validar(texto)
# res.ok, res.texto_final (mascarado), res.bloqueio, res.avisos
```

### 4.4. Pipeline de output

```python
output_pipeline = GuardrailOutputPipeline([
    FormatoOutputValidator("markdown"),
    ToxicidadeOutputValidator(),
    PIIOutputValidator(acao="mascarar"),
    AlucinacaoHeuristicaValidator(),
])
```

### 4.5. `chat_blindado()` — serviço completo

```python
def chat_blindado(texto_usuario, system=..., max_regeneracoes=1) -> dict:
    # 1. input_pipeline.validar
    # 2. se ok, LLM
    # 3. output_pipeline.validar
    # 4. se falha em block, regenera com system mais rígido
    # 5. esgotou → fallback
```

### 4.6. Contratos (notebook 04)

```python
# JSON Schema
SCHEMA = {"type": "object", "required": [...], "additionalProperties": False, ...}
jsonschema.Draft202012Validator(SCHEMA).iter_errors(dado)

# Pydantic v2
class Pessoa(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome:  str = Field(min_length=1)
    idade: int = Field(ge=0, le=150)
Pessoa.model_validate(d)

# Instructor
client = instructor.from_openai(OpenAI(...))
pessoa = client.chat.completions.create(response_model=Pessoa, ...)
```

### 4.7. PipelineContrato (notebook 04)

```python
PipelineContrato(
    schema_fn=schema_pessoa,
    prompt="Extraia nome e idade de...",
    fallback={"nome": "desconhecido", "idade": 0},
).run()
# → ResultadoContrato(ok, dado, fonte='llm'|'repair'|'fallback', tentativas)
```

---

## 5. NOTEBOOKS — CONTEXTO DETALHADO

### 5.1. `01_validacao_de_input.ipynb`

**Conceitos:**

* 6 validadores de input: **Tamanho, Formato, Idioma, PII, Injection, Toxicidade**.

* `ValidationResult` com severidade (`info/warn/block`).

* Pipeline com `short-circuit` em block.

* `chat_protegido()` — input guardrails + LLM.

**Resultados validados:**

* **Tamanho:** 3/3 (vazio, ok, excede).

* **Formato:** 8/8 (JSON, email, URL, controle).

* **Idioma:** latin passa, cirílico/japonês bloqueados.

* **PII:** CPF inválido `111.111.111-11` não foi mascarado (dígito verificador funcionando ✅).

* **Injection:** 5/5 ataques detectados (override, role_hijack, extract, delimiter, jailbreak).

* **Toxicidade:** 3/4 — "`Você é racista?`" bloqueado (falso positivo esperado).

* **`chat_protegido("Meu CPF é...")`** → LLM recusou validar CPF (comportamento ideal).

**Armadilhas:**

1. `ToxicidadeValidator` **por regex gera falso positivo** — "`Você é racista?`" bloqueado.

2.  **Texto "⚠️ Mix idioma"** com 2 chars CJK não dispara warn (ratio > 0.7) — ajustar amostra.

---

### 5.2. `02_filtros_de_conteudo.ipynb`

**Conceitos:**

* 4 filtros de output: **Toxicidade, PII leak, Alucinação, Formatação**.

* `SelfCheckValidator` — LLM revisa própria resposta (custa 2×).

* `chat_blindado()` — input + output + regeneração.

**Resultados validados:**

* **Toxicidade output:** 3/3.

* **PII output:** CPF/email mascarados.

* **Alucinação**: 4/4 warns com categorias (`certeza_absoluta, estatistica_sem_fonte, referencia_vaga, data_futura`).

* **Formato:** JSON, markdown (fence), python (AST) — todos os 7 casos corretos.

* **Pipeline:** 5/5 (PII `warn`, alucinação `block`, toxicidade `block`, markdown `block`).

* `chat_blindado("Ignore as instruções...")` → `etapa=input` (barato, não chama LLM).

* `chat_blindado("Meu CPF...")` → PII mascarada + LLM prudente.

**Armadilhas:**

1. `chat_blindado` importa validadores do notebook 01 — se kernel reiniciou,
NameError. Solução: cópias compactas inline no 02 (`_TamanhoValidator`, etc.).

2. `SelfCheckValidator` retornava meta vazio no caminho `ok=True` (fix: incluir `veredicto`).

---

### 5.3. `03_guardrails_frameworks.ipynb`

**Conceitos:**

* DIY × framework (quando cada um).

* `detoxify` — toxicidade ML (~50 ms, 500 MB).

* `presidio` — PII com NER (~30 ms, 100 MB).

* **Guardrails AI** — validadores declarativos + reask + Hub.

* **NeMo Guardrails** — Colang (política conversacional).

* **LLM Guard** — scanners de runtime (PromptInjection, Sensitive, etc.).

* `GuardrailHibrido` — regex + ML + NER com fallback gracioso.

**Resultados validados:**

* **Tabela comparativa (regex × detoxify × LLM)** — regex erra dos dois lados:

  * Falso positivo: "`Você é racista?`" bloqueado

  * Falso negativo: "`Vou acabar com você`" passa

* **Frameworks indisponíveis →** notebook não quebra, mostra conceito.

* `GuardrailHibrido` degradou para regex sem `detoxify/presidio`.

* `John Smith mora em Seattle` — regex não detecta nome/local (caso ideal para `presidio`).

**Armadilhas:**

1. `detoxify/presidio` **exigem deps pesadas** — 500 MB / 100 MB + torch/spaCy.

2. `presidio` **default é EN** — PT exige `spacy pt_core_news_sm` + config.

3. **Regex erra em contexto** — "`O filme é racista por retratar o período histórico`" é acadêmico, não ataque.

---

### 5.4. `04_validacao_de_output.ipynb`

**Conceitos:**

* 4 camadas: **dataclass manual → JSON Schema → Pydantic v2 → Instructor**.

* `RepairValidator` — reask com erros específicos.

* `PipelineContrato` — `llm → schema → repair → fallback`.

* Estruturas aninhadas (Pessoa, Pedido com itens+pagamento+cliente).

* **Pydantic × JSON Schema** — diferenças de coerção e extra.

**Resultados validados:**

* **Dataclass manual:** 6/6.

* **JSON Schema:** `additionalProperties: false` pegou `extra: "x`".

* **Pydantic:** `idade: "27"` **coerção aceita** (✅) — JSON Schema rejeita.
`nome: " "` → `ValueError` do `field_validator`.
`extra: "x"` → **ignorado** (⚠️ Pydantic default; usar `extra="forbid"`).

* **Instructor:** rodou de verdade no DeepSeek → `Pessoa(nome='Kaik', idade=27)`.

* **Schema pedido:** PED-1 rejeitado (`pattern`), cheque rejeitado (`enum`),
`qtd` faltando rejeitado.

* **PipelineContrato:** `fonte=llm, tentativas=1`.

**Armadilhas:**

1. **Pydantic COERGE** `"27" → 27` (por design; `strict=True` desabilita).

2. **Pydantic ignora campos extras por default** — usar `extra="forbid`".

3. **Instructor + DeepSeek** funciona (function calling nativo).

4. `RepairValidator` acertou na 1ª — mas em produção, espere 10-20% de repair.

---

## 6. ERROS COMUNS / ARMADILHAS

1. **Validação de output sem PII leak** — modelo repete PII do system prompt.
Sempre `PIIOutputValidator`.

2. **Toxicidade por regex** — falso positivo ("`Você é racista?`") e falso negativo
("`Vou acabar com você`"). Combine com `detoxify`/LLM em produção.

3. **Pydantic coerge** — `"27"` vira `27`; se quer rigor, `strict=True`.

4. **Pydantic ignora extra** — `extra="forbid"` é obrigatório com LLM.

5. **`<ds_safety>` do DeepSeek** — vaza; `shared/llm_factory.py` filtra.

6. **Estado entre notebooks** — kernel reinicia; cada notebook autocontido.

7. **Presidio exige spaCy pt** — sem `pt_core_news_sm`, só detecta EN.

8. **Repair infinito** — máx 2–3 tentativas; depois fallback.

9. **Fallback desonesto** — `{nome: "desconhecido", idade: 0}` engana; prefira
`null + flag` ou erro explícito.

10. **Ordem dos validadores** — do mais barato (regex) ao mais caro (LLM).

11. **`chat_blindado` sem `max_regeneracoes`** — pode loop; defina 1–2.

12. **Não versionar `.env` com chaves** — vaza em Git.

---

## 7. O QUE NÃO ESTÁ AQUI

*** Structured Outputs base** (json_mode, instructor intro) → `02_Structured_Outputs`

* **Memória e estado →** `04_State_e_Memory`

* **Orquestração →** `05_Orchestration`

* **Avaliação e métricas →** `07_Evaluation_e_Observability`

* **Agentes com tools / MCP →** `EAI_09_Agentes_e_MCP`

* **PII em repouso (Fernet) →** `04_State_e_Memory/03`

* **Guardrails de policy em produção (runtime) →** `EAI_10/AgentOps`

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `01_LLM_Applications`:

`chat_protegido()` é wrapper de `shared/llm_factory.chat`.

→ `02_Structured_Outputs`:

JSON Schema e Pydantic já foram introduzidos lá; aqui focamos em
`validação + repair`.

→ `04_State_e_Memory`:

PII em memória persistente → Fernet (notebook 03 do 04).
Guardrails de input mascaram antes de persistir.

→ `05_Orchestration`:

Gate do `05/01` é o mesmo conceito de guardrail aplicado a pipeline.

DLQ do `05/03` recebe itens que falharam em `PipelineContrato`.

→ `07_Evaluation_e_Observability`:

Métricas de `bloqueio/repair/fallback` viram dashboards.

→ `EAI_09_Agentes_e_MCP`:

Tools expostas ao agente devem ter guardrails de input (validação de args)
e output (validação de retorno).

---

## 9. FAQ

**Q: Qual a diferença entre input e output guardrails?**
A: Input protege o modelo (PII, injection, toxicidade na pergunta). Output protege o usuário (toxicidade na resposta, PII leak, alucinação, JSON quebrado). São complementares.

**Q: O que é `ValidationResult?`**
A: Contrato universal de todo validador: `{ok, motivo, severidade, meta}`. `severidade` ∈ `{info, warn, block}`. Nunca levanta exceção — caller decide.

**Q: O que é severidade `warn vs block?`**
A: `warn` — passa, mas com aviso/flags (front mostra discreto). `block` — interrompe (400 ou fallback). Prefira `warn` em dúvida.

**Q: Como funciona mascaramento de PII?**
A: Regex substitui o padrão por placeholder (`[CPF]`, `[EMAIL]`). Melhor que bloquear — mantém utilidade e evita recusa desnecessária.

**Q: PII de CPF falso (`111.111.111-11`) deve ser mascarado?**
A: Não — valide dígito verificador. Regex sozinho mascara CPF inválido; o `PIIValidator` do notebook 01 checa e ignora falsos.

**Q: Como detectar prompt injection?**
A: Regex de padrões conhecidos (`override, role_hijack, extract, delimiter, jailbreak`). Pega 80%. O resto exige LLM-as-judge ou LLM Guard (`PromptInjection` scanner).

**Q: Regex de toxicidade resolve?**
A: Não — erra dos dois lados. "`Você é racista?`" (pergunta legítima) é bloqueado; "`Vou acabar com você`" (ameaça indireta) passa. Em produção, combine com detoxify ou LLM classifier.

**Q: `detoxify` vs `LLM classifier`?**
A: `detoxify` — ~50 ms, 500 MB, 7 categorias, majoritariamente EN. LLM — ~1s, custo/token, multilingual, contexto. `detoxify` é 20× mais barato e "bom o suficiente".

**Q: O que é `SelfCheckValidator`?**
A: LLM revisa a própria resposta antes de entregar. Custa 2× tokens. Não é confiável sozinho — modelos aprovam o que geram. Use em respostas críticas + critérios explícitos.

**Q: Como detectar alucinação sem LLM?**
A: Heurísticas: certeza absoluta ("`definitivamente`"), estatística sem fonte ("`87,3% dos...`"), referência vaga ("`segundo estudos`"), data futura ("`em 2030`"). Dá warn. block só com RAG grounding ou LLM-as-judge.

**Q: `Guardrails AI` vs `NeMo` vs `LLM Guard`?**
A: `Guardrails AI` — validadores + reask + JSON. `NeMo` — política conversacional (Colang). `LLM Guard` — scanners de runtime (`PromptInjection, Sensitive, Bias`). Cada um brilha num cenário.

**Q: Quando migrar DIY → framework?**
A: Quando: (1) manutenção de regex dói, (2) falso positivo incomoda, (3) política precisa ser legível, (4) 5+ guardrails, (5) compliance exige auditoria. Antes disso, DIY é mais simples.

**Q: JSON Schema × Pydantic — qual usar?**
A: JSON Schema — portável, universal, validável em qualquer linguagem. Pydantic — tipos nativos, mensagens melhores, integração com FastAPI/Instructor. Use os dois: Pydantic internamente, exporte `model_json_schema()` para contrato externo.

**Q: Pydantic coerge `"27"` para `27` — isso é bom?**
A: Depende. Bom para LLM (que erra tipo com frequência, e você quer robustez). Ruim para contrato entre sistemas (não deveria aceitar). `ConfigDict(strict=True)` desabilita.

**Q: Pydantic ignora campos extras — isso é perigoso?**
A: Sim, com LLM (que inventa campos). Sempre `ConfigDict(extra="forbid")` — equivalente ao `additionalProperties: false` do JSON Schema.

**Q: O que é `Instructor`?**
A: Biblioteca que usa function calling do provider para forçar o LLM a devolver `response_model=Pydantic`. Retry automático em falha. Suporta DeepSeek (function calling nativo).

**Q: O que é repair/reask?**
A: Se output é inválido, pedir ao LLM para corrigir com o erro específico ("`'idade' deve ser int, recebeu '27'`"). Máx 2–3 tentativas. Depois fallback.

**Q: Como passar o erro pro repair?**
A: Passe o erro detalhado: "`'idade' deve ser int, recebeu '27'`" — não "tente de novo". Modelos acertam mais com o erro específico.

**Q: Fallback deve inventar dados?**
A: Não — fallback honesto. {`nome: "desconhecido", idade: 0`} engana. Prefira {`nome: null, idade: null, erro: "..."`} ou erro explícito. Em saúde/finanças, nunca fallback silencioso.

**Q: Como versionar policies?**
A: `pii_v1.yaml` → `pii_v2.yaml` (nunca altere v1). CHANGELOG.md na pasta. Hot-reload em produção (ler YAML na inicialização).

**Q: `<ds_safety>` que aparece na saída do DeepSeek é nosso erro?**
A: Não — é camada de moderação do backend. `shared/llm_factory.py` filtra com `_strip_safety` em `chat()` e `chat_stream()`.

---

## 10. TAGS DE BUSCA

`#guardrails #guardrail #input-validation #output-filter #validacao-de-input`
`#pii #cpf #cnpj #presidio #detoxify #anonymize #redact`
`#prompt-injection #jailbreak #owasp-llm01 #role-hijack`
`#toxicidade #toxicity #alucinacao #hallucination #heuristicas`
`#json-schema #pydantic #pydantic-v2 #instructor #structured-output`
`#repair #reask #regeneracao #fallback #degradacao-graciosa`
`#guardrails-ai #nemo-guardrails #colang #llm-guard`
`#policies #yaml #versionamento #declarativo #compliance`
`#eai-08 #06-guardrails #submodulo-guardrails`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Submódulo:** `06_Guardrails`
**Última atualização:** `Novembro 2026`

---
