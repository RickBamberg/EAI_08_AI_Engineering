# AGENT_CONTEXT — EAI_08 / Projetos / Extrator_Estruturado

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este projeto via RAG.
> **Última atualização**: Novembro 2026
> **Versão**: 1.0
> **Projeto pai**: `EAI_08_AI_Engineering/Projetos`

---

## 1. RESUMO EXECUTIVO

**Projeto**: `Extrator_Estruturado`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Fechar o ciclo do `02_Structured_Outputs` num **serviço reusável**: recebe texto livre (currículo, contrato, nota fiscal ou qualquer domínio), aplica um schema Pydantic e devolve objeto validado — com **fallback em 2 camadas** (`instructor` → JSON mode + `json_repair` + Pydantic) e rastreabilidade (`fonte`, `tentativas`, `duracao_s`).
**Deliverables**: `AGENT_CONTEXT.md` + `README.md` + `requirements.txt` + `app.py` + `notebook/extrator.ipynb` + `data/`.
**Uso real**: pré-processar documentos não estruturados antes de persistir em banco/planilha.

---

## 2. ESTRUTURA DE ARQUIVOS

Projetos/Extrator_Estruturado/
├── AGENT_CONTEXT.md [este arquivo]
├── README.md
├── requirements.txt
├── app.py [Streamlit]
├── notebook/
│   └── extrator.ipynb [notebook end-to-end]
└── data/
    ├── inputs/
    │   ├── exemplo_curriculo.txt
    │   ├── exemplo_contrato.txt
    │   └── exemplo_nota_fiscal.txt
    └── outputs/
        └── extracao_<schema>_<timestamp>.json

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| extração estruturada | structured extraction |
| esquema / modelo | schema / model |
| validação | validation |
| reparo de JSON | JSON repair |
| nova tentativa | retry |
| fallback em camadas | layered fallback |
| origem do resultado | source |
| tentativas | attempts |
| schema predefinido | predefined schema |
| schema customizado | custom schema |
| coerção de tipo | type coercion |
| campo obrigatório | required field |
| campo opcional | optional field |
| objeto aninhado | nested object |
| lista de objetos | list of objects |
| currículo | resume |
| contrato | contract |
| nota fiscal | invoice |
| rastreabilidade | traceability |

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
print(f"Provider: {_info['provider']}  Modelo: {_info['model']}")
```

### 4.2. Instructor (camada 1)

```python
import instructor

_client = instructor.from_provider(
    "deepseek/deepseek-chat",
    base_url="https://api.deepseek.com",
)

def extrair_instructor(texto: str, schema):
    return _client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "Você extrai dados estruturados. Nunca invente."},
            {"role": "user",   "content": f"Extraia os dados do texto abaixo:\n\n{texto}"},
        ],
        response_model=schema,
        max_retries=2,
        temperature=0.0,
    )
```

### 4.3. Fallback manual (camada 2)

```python
import json, json_repair

def extrair_fallback(texto: str, schema):
    schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False, indent=2)
    system = (
        f"Você extrai dados estruturados. Retorne JSON válido seguindo o schema:\n\n{schema_json}\n\n"
        "Nunca invente. Se um campo não estiver no texto, use null."
    )
    raw = chat(f"Extraia os dados do texto abaixo:\n\n{texto}", system=system, temperature=0.0)
    dados = json_repair.repair_json(raw, return_objects=True)
    if not isinstance(dados, dict):
        raise ValueError(f"JSON não parseável: {raw[:200]}")
    return schema(**dados)
```

### 4.4. Pipeline unificado com 2 camadas

```python
def extrair(texto: str, schema) -> Resultado:
    # tenta instructor → se falha, tenta fallback → se falha, erro
```

### 4.5. Schemas predefinidos (in-notebook)

* `Curriculo` — nome, contato, formação, experiências, habilidades.

* `Contrato` — partes (com CNPJ), objeto, valor, prazo, cláusulas, data.

* `NotaFiscal` — emitente (CNPJ), itens aninhados (List[ItemNotaFiscal]), subtotal, ICMS, total.

* `NotaFiscal` demonstra aninhamento (listas de objetos) — o caso mais difícil.

---

## 5. ETAPAS DO PROJETO

### 5.1. Etapa 1 — Ingestão

**Função:** `carregar_texto(caminho) -> str`

* Lê `.txt` / `.md` / `.pdf` (via `pdfplumber` se disponível).

* Remove caracteres de controle e normaliza espaços.

### 5.2. Etapa 2 — Seleção de schema

Três predefinidos (`Curriculo`, `Contrato`, `NotaFiscal`) + custom (usuário cola uma classe Pydantic no notebook).

### 5.3. Etapa 3 — Extração (instructor → fallback)

**Ordem fixa:**

1. `instructor` — força schema via function calling. Retorna objeto Pydantic. `max_retries=2`.

2. JSON mode + `json_repair` + `Pydantic` — se instructor esgota. Injeta `model_json_schema()` no prompt e valida com `schema(**dados)`.

3. Erro — Resultado(`ok=False`, `erro=...`).

### 5.4. Etapa 4 — Batch (opcional)

Rodar 3 schemas × 3 textos e mostrar tabela consolidada (ok, fonte, tentativas, duracao_s).

### 5.5. Etapa 5 — Salvar

Cada Resultado vira um `.json` em `data/outputs/extracao_<schema>_<timestamp>.json`, com `_meta` (fonte, tentativas, duração).

---

## 6. ERROS COMUNS / ARMADILHAS

1. `instructor + schema impossível` — levanta `InstructorRetryException`. Capturar e cair no fallback; não deixar propagar.

2. `json_repair não valida schema` — se o LLM retornar JSON válido mas com campos errados, `schema(**dados)` levanta `ValidationError` (não `JSONDecodeError`). É o comportamento correto — o fallback precisa capturar os dois.

3. **Pydantic coerge** — `"27"` vira `27` (por design). Se quiser rigor, `model_config` = `ConfigDict(strict=True)`. Para LLM, coerção é bem-vinda.

4. **Pydantic ignora extra por default** — usar `ConfigDict(extra="forbid")` se o schema é rígido. Não fiz isso nos 3 predefinidos para tolerar saída "suja".

5. `ItemNotaFiscal aninhado` — é o teste mais importante. Se instructor errar, fallback com `json_repair` frequentemente salva.

6. **Valores monetários** — sempre float, nunca Decimal (Pydantic + LLM não combinam com Decimal sem `strict=False`). Arredondar na exibição.

7. **Custom schema no notebook** — se o usuário colar classe com erro de sintaxe, eval levanta `SyntaxError`. Envolver em `try/except` e devolver mensagem clara.

8. `<ds_safety> do DeepSeek` — `shared/llm_factory.py` já filtra em `chat()`. Não precisa se preocupar.

9. **PDF sem texto (escaneado)** — `pdfplumber` retorna "". Fallback `honesto: ok=False` com `erro="PDF` sem texto".

---

## 7. O QUE NÃO ESTÁ AQUI

* **Teoria de JSON mode →** `02_Structured_Outputs/01_json_mode`

* **Pydantic × Instructor básico →** `02_Structured_Outputs/02_pydantic_e_instructor`

* **Reparo detalhado de JSON →** `02_Structured_Outputs/03_validacao_e_reparo`

* **Extração em lote com schemas reutilizáveis →** `02_Structured_Outputs/04_extracao_estruturada`

* **Guardrails de PII →** `06_Guardrails (este projeto não mascara PII)`

* **Orquestração de batch com DLQ →** `05_Orchestration/03`

* **Memória entre execuções →** `04_State_e_Memory`

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `EAI_08/02_Structured_Outputs`:

* Fonte direta: `01_json_mode`, `02_pydantic_e_instructor`, `03_validacao_e_reparo`, `04_extracao_estruturada`.

→ `EAI_08/06_Guardrails`:

* Próximo passo natural: validar PII no texto extraído antes de persistir.

→ `EAI_08/07_Evaluation`:

* Extração em lote → medir `taxa_sucesso_por_schema`, `taxa_fallback`, `duracao_p50/p95`.

→ `Pipeline_de_Conteudo`:

* Este projeto é a camada de extração do pipeline (que hoje tem a sua própria extrair_metadados).

→ `EAI_09_Agentes_e_MCP`:

* Evolução: virar uma tool que agentes chamam (`extrair_dados(texto, schema_nome)`).

---

## 9. FAQ

**Q: Por que 2 camadas (instructor + fallback)?**
A: Instructor depende de function calling do provider. Se o provider mudar, ou se o schema for muito complexo, instructor falha. Fallback com JSON mode + `json_repair` cobre o gap. Juntos, cobrem ~95% dos casos (vs ~80% só instructor).

**Q: Como adicionar um schema novo?**
A: Definir a classe Pydantic no notebook/app + adicionar ao dicionário `SCHEMAS`. Zero mudança no pipeline.

**Q: O app.py aceita schema custom?**
A: Sim — aba "Custom" com `st.text_area` para colar código Pydantic. `eval` protegido com `try/except`. Não usar em produção multiusuário (é execução de código).

**Q: Como o pipeline decide entre instructor e fallback?**
A: Sempre tenta instructor primeiro (mais robusto, retry automático embutido). Se levanta exceção, cai no fallback. O `Resultado.fonte` diz qual venceu.

**Q: Por que _client é singleton (módulo-level)?**
A: `instructor.from_provider` cria cliente OpenAI internamente. Recriar por chamada desperdiça conexões HTTP. Singleton é padrão.

**Q: O que fazer se ambos falharem?**
A: `Resultado(ok=False, dados=None, erro=...)`. No app, mostra ⚠️ Não foi possível extrair + mensagem. No notebook, imprime o erro. Não inventa dado.

**Q: Aceita PDF?**
A: Sim, via `pdfplumber`. Só PDFs com texto (escaneados precisam de OCR, fora do escopo). Se `pdfplumber` não estiver instalado, cai em erro claro.

**Q: Como funciona a validação de PII?**
A: Não funciona — este projeto não mascara PII (é o `06_Guardrails` que faz). O texto bruto vai inteiro pro LLM. OK para documentos de teste; em produção, pré-processar com 06.

**Q: Posso usar outro provider?**
A: O `chat()` sim (via `.env`). O `instructor.from_provider` está fixo em DeepSeek (padrão do curso). Trocar requer alterar 1 linha e ter a chave do novo provider.

**Q: Como testar sem API real?**
A: `Monkey-patch` de `extrair_instructor` e `extrair_fallback` para retornar objetos fake. Ou rodar contra Ollama local (trocar `LLM_PROVIDER=ollama` no `.env`).

**Q: O que é _meta no JSON salvo?**
A: Rastreabilidade: `fonte`, `tentativas`, `duracao_s`, `schema`, timestamp. Útil para auditoria.

**Q: Como lidar com schema muito grande (> 20 campos)?**
A: Instructor pode ficar lento. Alternativa: dividir em 2 schemas menores (2 chamadas). Ou usar `json_repair` puro (mais rápido, menos robusto).

---

## 10. TAGS DE BUSCA

`#extrator-estruturado #structured-extraction #end-to-end #projeto`
`#instructor #pydantic #pydantic-v2 #json-mode #json-repair`
`#fallback #layered-fallback #retry #validacao #reparo`
`#curriculo #contrato #nota-fiscal #nested-objects`
`#batch #taxa-sucesso #rastreabilidade`
`#streamlit #app-py #notebook`
`#eai-08 #projetos #extrator-estruturado`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Projeto:** `Extrator_Estruturado`
**Última atualização:** `Novembro 2026`

---



