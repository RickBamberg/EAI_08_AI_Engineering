# AGENT_CONTEXT — EAI_08 / 02_Structured_Outputs

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este submódulo via RAG.
> **Última atualização**: Outubro 2026
> **Versão**: 1.0
> **Submódulo pai**: `EAI_08_AI_Engineering`

---

## 1. RESUMO EXECUTIVO

**Submódulo**: `02_Structured_Outputs`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Ensina a **forçar o LLM a retornar dados estruturados** (JSON, Pydantic), garantindo que a saída obedeça a um schema.
**Notebooks**: 4, todos novos.
**Pasta auxiliar**: `schemas/` com 3 schemas Pydantic (currículo, contrato, nota fiscal).

---

## 2. ESTRUTURA DE ARQUIVOS

02_Structured_Outputs/  
├── AGENT_CONTEXT.md [este arquivo]  
├── README.md [versão humana]  
├── 01_json_mode.ipynb [JSON mode nativo do DeepSeek]  
├── 02_pydantic_e_instructor.ipynb [Pydantic + Instructor]  
├── 03_validacao_e_reparo.ipynb [json_repair + Pydantic + retry]  
├── 04_extracao_estruturada.ipynb [extração de textos e PDFs]  
└── schemas/  
    ├── curriculo.py  
    ├── contrato.py  
    └── nota_fiscal.py  

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| saída estruturada | structured output |
| modo JSON | JSON mode |
| esquema | schema |
| validação | validation |
| reparo | repair |
| nova tentativa | retry |
| extração estruturada | structured extraction |
| campo obrigatório | required field |
| tipo de dado | data type |
| intervalo | range |
| enumeração | enum |
| currículo | resume |
| contrato | contract |
| nota fiscal | invoice |

---

## 4. PADRÕES DO SUBMÓDULO

### 4.1. JSON mode (nativo)

```python
resposta = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "Retorne JSON válido."},   # ← "json" obrigatório
        {"role": "user", "content": prompt},
    ],
    response_format={"type": "json_object"},
    temperature=0.0,
)
```

### 4.2. Pydantic na mão

```python
from pydantic import BaseModel, Field

class Schema(BaseModel):
    campo: str = Field(min_length=1)
    numero: int = Field(ge=0)
```

### 4.3. Instructor (schema garantido)

```python
import instructor

client = instructor.from_provider(
    "deepseek/deepseek-chat",
    base_url="https://api.deepseek.com",
)

resultado = client.chat.completions.create(
    model="deepseek-chat",
    messages=[...],
    response_model=Schema,
    max_retries=3,
)
```

### 4.4. Pipeline completo (json_repair + Pydantic + retry)

```python
dados = json_repair.repair_json(raw, return_objects=True)
obj = Schema(**dados)   # valida
# se falhar, retry com mensagem de erro
```

---

## 5. NOTEBOOKS — CONTEXTO DETALHADO

### 5.1. `01_json_mode.ipynb`

**Conceitos:**

* `response_format={'type': 'json_object'}` garante JSON sintaticamente válido

* Palavra "json" é obrigatória no prompt (senão erro 400)

* Não garante schema (o modelo pode inventar campos, violar regras)

**Armadilhas:**

* `finish_reason='length'` → JSON truncado

* Conteúdo vazio (bug do DeepSeek)

* Schema não garantido

**Resultado validado:** o teste mostrou que JSON mode **não garantiu o schema** (resumo > 100 chars).

---

### 5.2. `02_pydantic_e_instructor.ipynb`

**Conceitos:**

* **Pydantic** — validação de dados com type hints

* **Instructor** — schema garantido + retry automático

* `Mode.JSON` com DeepSeek (usa JSON mode nativo)

**Resultado validado:**

* Instructor retorna **objeto Pydantic** (não dict)

* Retry automático falhou corretamente em **schema impossível** (`max_length=10`)

* `Mode.JSON` foi mais rápido (1.69s vs 1.80s do `Mode.TOOLS`)

**Armadilha:** instructor precisa ser instalado (`pip install instructor`).

---

### 5.3. `03_validacao_e_reparo.ipynb`

**Conceitos:**

* `json_repair` — conserta JSON quebrado

* Pipeline: LLM → reparo → validação → retry

* **Reparo não é mágica** (schema impossível falha)

**Casos de reparo validados** (7/7):

| Caso	| Status    | 
|---|---|
| Vírgula sobrando	| ✅    | 
| Aspas simples	| ✅    | 
| Markdown em volta	| ✅    | 
| Texto antes	| ✅    | 
| Chaves sem aspas	| ✅    | 
| Truncado	| ✅    | 
| Literais Python (`True`, `None`)	| ✅    | 

**Armadilha:** `json_repair` conserta sintaxe, não schema (o LLM precisa ser instruído).

---

### 5.4. `04_extracao_estruturada.ipynb`

**Conceitos:**

* Extração de dados estruturados de textos não estruturados

* PDFs via `pdfplumber`

* Schemas reutilizáveis (`schemas/`)

* Casos de uso: currículos, contratos, notas fiscais

**Resultados validados:**

* **Currículo:** extraiu nome, data (formatada), experiências, contato

* **Contrato:** extraiu partes, objeto, valor, prazo, 3 cláusulas

* **Nota fiscal:** extraiu emitente, CNPJ, 3 itens, total

* **PDF:** demo pulada (reportlab não instalado), mas função definida

---

## 6. SCHEMAS

Pasta schemas/ com 3 schemas Pydantic:

| Schema	| Uso   | 
|---|---|
| `curriculo.py`	| Extração de currículos (nome, formação, experiências, contato)    | 
| `contrato.py`	| Extração de contratos (partes, objeto, valor, prazo, cláusulas)   | 
| `nota_fiscal.py`	| Extração de notas fiscais (emitente, CNPJ, itens, total)  | 

**Como usar:**

```python
import importlib.util

def carregar_schema(nome):
    caminho = SCHEMAS_DIR / f"{nome}.py"
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

curriculo_mod = carregar_schema("curriculo")
```

---

## 7. ERROS COMUNS / ARMADILHAS

1. **JSON mode exige "json" no prompt** — sem a palavra, retorna erro 400.

2. **JSON mode não garante schema** — o modelo pode violar `max_length`, `enum`, etc.

3. `finish_reason='length'` — JSON truncado por `max_tokens` insuficiente.

4. **Conteúdo vazio** — bug conhecido do DeepSeek (retorna `content=""` mesmo com JSON mode).

5. **Retry não é mágica** — schema impossível falha mesmo com retry.

6. `json_repair` conserta sintaxe, não schema — o LLM precisa ser instruído.

7. **`reportlab` não instalado** — demo de PDF pulada (mas função `extrair_de_pdf` funciona).

8. **PDFs escaneados** não funcionam (só texto).

---

## 8. O QUE NÃO ESTÁ AQUI

Para evitar alucinação do agente RAG:

* **Function calling e tools →** `01_LLM_Applications`

* **Context engineering →** `01_LLM_Applications/04_context_engineering`

* **Workflows (chains, roteamento) →** `03_Workflows`

* **Memória e estado →** `04_State_e_Memory`

* **Orquestração →** `05_Orchestration`

* **Guardrails →** `06_Guardrails`

* **Observabilidade →** `07_Evaluation_e_Observability`

* **RAG completo →** `EAI_07/04_RAG`

* **Fine-tuning →** `EAI_07/05_Fine_Tuning`

---

## 9. CONEXÕES COM OUTROS MÓDULOS

→ `01_LLM_Applications`:

* O `05_aplicacao_llm_completa` usa conceitos de contexto e tools.

* O `06_tratamento_de_erros` define padrões de retry que se aplicam aqui.

→ `03_Workflows`:

* Os workflows vão usar structured outputs para passar dados entre etapas.

→ `04_State_e_Memory`:

* Memória persistente pode ser armazenada como JSON validado por Pydantic.

→ `06_Guardrails`:

* Validação de `input/output` se conecta com Pydantic.

---

## 10. FAQ

**Q: O que é structured output?**
A: Forçar o LLM a retornar dados em formato estruturado (JSON, schema Pydantic),
em vez de texto livre.

**Q: JSON mode garante schema?**
A: Não. Garante JSON sintaticamente válido, mas não garante que os campos
e valores obedecem ao schema.

**Q: Qual a diferença entre JSON mode e Instructor?**
A: JSON mode é nativo (só garante sintaxe). Instructor usa Pydantic para
garantir schema e faz retry automático se o LLM errar.

**Q: O que é Pydantic?**
A: Biblioteca de validação de dados com type hints. Usada por FastAPI, LangChain,
Instructor.

**Q: O que é `json_repair`?**
A: Biblioteca que conserta JSON malformado (vírgula sobrando, aspas simples,
markdown em volta, etc.). Não valida schema.

**Q: O pipeline recomendado é qual?**
A: LLM → `json_repair` → Pydantic → retry. Cada camada resolve um problema.

**Q: Quando o retry falha?**
A: Quando o schema é impossível (ex: `max_length=10` mas o LLM precisa
gerar 50 chars). Retry não é mágica.

**Q: Como extrair dados de PDF?**
A: `pdfplumber` extrai o texto → o pipeline (LLM → reparo → validação) processa.

**Q: PDFs escaneados funcionam?**
A: Não. `pdfplumber` só extrai texto de PDFs com texto. Para escaneados,
seria necessário OCR.

**Q: Como usar os schemas da pasta schemas/?**
A: Carregar via `importlib.util.spec_from_file_location` (como no 04).

**Q: Posso usar Instructor com DeepSeek?**
A: Sim, via `instructor.from_provider("deepseek/deepseek-chat", ...)`.
O Mode.JSON é mais rápido que Mode.TOOLS.

**Q: O `json_repair` conserta qualquer JSON?**
A: Conserta a maioria dos casos (vírgula, aspas, markdown). Mas se o JSON é
muito quebrado (não parece JSON), retorna vazio ou erro.

**Q: Como validar schema sem Pydantic?**
A: Manualmente (como no 01), mas é frágil. Pydantic é o padrão.

**Q: O que é `model_json_schema()`?**
A: Método do Pydantic que gera o JSON Schema do modelo. Útil para enviar
ao LLM no prompt.

**Q: O que é `InstructorRetryException`?**
A: Exceção levantada pelo Instructor quando o retry esgota (o LLM não conseguiu
gerar uma resposta válida após `max_retries`).

**Q: Como aumentar a taxa de sucesso do Instructor?**
A: Schema mais flexível (evitar `max_length` muito curto), `max_retries` maior,
e prompt claro.

**Q: O que é `Mode.TOOLS` vs `Mode.JSON`?**
A: `Mode.TOOLS` usa function calling (mais overhead). `Mode.JSON` usa JSON mode
nativo (mais direto, mais rápido).

**Q: O que é response_model no Instructor?**
A: Parâmetro que recebe a classe Pydantic. O Instructor valida a resposta
contra esse schema.

**Q: `json_repair` tem dependências?**
A: Não. É leve e independente.

---

## 11. TAGS DE BUSCA

`#structured-outputs #json-mode #pydantic #instructor`
`#json-repair #validacao #reparo #retry`
`#extracao-estruturada #extracao-de-pdf #pdfplumber`
`#curriculo #contrato #nota-fiscal #schemas`
`#response-format #json-object #model-json-schema`
`#mode-tools #mode-json #instructor-retry-exception`
`#deepseek #llm-factory`
`#eai-08 #02-structured-outputs #submodulo-structured-outputs`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Submódulo:** `02_Structured_Outputs`
**Última atualização:** `Outubro 2026`

---