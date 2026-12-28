# 06 — Guardrails

**Submódulo de** `EAI_08_AI_Engineering`  
**Ambiente:** `esp_ai` (Python 3.11)

---

## 🎯 Objetivo de aprendizado

Este submódulo ensina a construir a **camada de defesa** de aplicações LLM —
antes, durante e depois da chamada ao modelo.

Ao final, você será capaz de:

- ✅ Validar **input** (tamanho, formato, idioma, PII, injection, toxicidade).
- ✅ Filtrar **output** (toxicidade, PII leak, alucinação, formatação).
- ✅ **Repair** — corrigir JSON inválido com reask via LLM.
- ✅ **Contratos** — JSON Schema, Pydantic v2, Instructor.
- ✅ **Frameworks** — quando usar `detoxify`, `presidio`, Guardrails AI,
  NeMo, LLM Guard vs DIY.
- ✅ **Políticas declarativas** (YAML) versionadas.

---

## 📚 Notebooks

| # | Notebook | Foco |
|---|---|---|
| 01 | `01_validacao_de_input.ipynb` | 6 validadores de entrada + pipeline + `chat_protegido()` |
| 02 | `02_filtros_de_conteudo.ipynb` | Toxicidade, PII leak, alucinação, formatação + `chat_blindado()` |
| 03 | `03_guardrails_frameworks.ipynb` | `detoxify`, `presidio`, Guardrails AI, NeMo, LLM Guard |
| 04 | `04_validacao_de_output.ipynb` | JSON Schema, Pydantic v2, Instructor, Repair, `PipelineContrato` |
| — | `policies/` | YAMLs versionados consumidos pelos notebooks |

---

## 📂 Estrutura

06_Guardrails/  
├── AGENT_CONTEXT.md  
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

## ⚙️ Pré-requisitos

- Ambiente `esp_ai` ativo
- `.env` configurado na raiz do projetão:

```env
LLM_PROVIDER=deepseek
LLM_MODEL=deepseek-chat
DEEPSEEK_API_KEY=sk-...
```

* **Obrigatórias:** pydantic>=2, jsonschema, pyyaml

* **Opcionais (notebook 03):** detoxify, presidio-analyzer, guardrails-ai,
nemoguardrails, llm-guard, instructor

* **Jupyter:** os validadores rodam em qualquer kernel; estado entre notebooks
é frágil — cada notebook é autocontido.

---

## 💡 Conceitos-chave

**Input guardrail** — Defesa antes do LLM (tamanho, PII, injection, toxicidade).

**Output guardrail** — Defesa depois do LLM (toxicidade, PII leak, alucinação, formato).

**`ValidationResult`** — Contrato de todo validador: {`ok, motivo, severidade, meta`}.

**Severidade** — `info / warn / block` — nem tudo é binário.

**PII — CPF, CNPJ, email, telefone, cartão** — regex + dígito verificador.

**Prompt injection** — Tentativa de sobrescrever instruções do sistema (OWASP LLM01).

**Repair (reask)** — Se output é inválido, pedir ao LLM para corrigir (máx 2–3×).

**Pipeline** — Validadores encadeados, short-circuit em `block`, propagação de mascaramento.

**JSON Schema** — Contrato universal, `additionalProperties: false`.

**Pydantic v2** — Contrato tipado, coerção (aceita "27" como 27), mensagens detalhadas.

**Instructor** — Function calling → Pydantic automaticamente.

**Fallback** — Degradação graciosa quando repair esgota (default, DLQ, erro explícito).

---

## 📌 Regra de Ouro — DIY × Framework

| Situação	| Use   | 
|---|---|
| 1–3 regras simples	| DIY   | 
| Muitos falsos positivos em toxicidade	| `detoxify` (ML) | 
| PII não-estruturada (nomes, endereços)	| `presidio` (NER)    | 
| 5+ guardrails, reask + JSON validation	| **Guardrails AI** | 
| Política legível por não-técnicos	NeMo | **Guardrails (Colang)**  | 
| Scanners prontos de segurança	| **LLM Guard** | 

> **Comece DIY**. Migre quando manutenção ou cobertura doer.

---

## 🔐 Armadilhas conhecidas (deste módulo)

1. **Pydantic coerge `"27"` → `27`** — bom para LLM, perigoso em contratos entre sistemas.
Use `ConfigDict(strict=True)` se quiser rigor.

2. **Pydantic ignora campos extras** — sempre `ConfigDict(extra="forbid")`.

3. **Regex de toxicidade** gera falso positivo ("`Você é racista?`" é bloqueado).
Combine com detoxify/LLM classifier em produção.

4. **`<ds_safety>` do DeepSeek** — vaza na saída; `shared/llm_factory.py` filtra.

5. **Estado entre notebooks** — kernel pode reiniciar; cada notebook é autocontido.

6. **Presidio exige `spaCy pt_core_news_sm`** — sem ele, detecta só EN.

---

## 📖 Recursos recomendados

* **OWASP Top 10 for LLM Applications** — LLM01 (injection), LLM06 (PII)

* **Pydantic v2 docs** — `model_validate`, `ConfigDict`, `field_validator`

* **Instructor docs** — `from_openai`, `response_model`

* **Presidio docs** — NER + anonymizer

* **detoxify (unitaryai)** — modelo Jigsaw

* **NeMo Guardrails** — Colang

* **LLM Guard (Protect AI)** — scanners de runtime

---