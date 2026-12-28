# 02 — Structured Outputs

**Submódulo de** `EAI_08_AI_Engineering`  
**Ambiente:** `esp_ai` (Python 3.11)

---

## 🎯 Objetivo de aprendizado

Este submódulo ensina a **forçar o LLM a retornar dados estruturados** (JSON, Pydantic)
de forma confiável, mesmo quando o modelo "escorrega".

Ao final, você será capaz de:

- ✅ Usar **JSON mode** do DeepSeek (`response_format`)
- ✅ Validar schemas com **Pydantic**
- ✅ Usar **Instructor** para schema garantido + retry
- ✅ Reparar JSON quebrado com **`json_repair`**
- ✅ Extrair dados estruturados de **textos e PDFs**

---

## 📚 Notebooks

| # | Notebook | Foco |
|---|---|---|
| 01 | `01_json_mode.ipynb` | `response_format`, palavra "json" no prompt, armadilhas |
| 02 | `02_pydantic_e_instructor.ipynb` | Pydantic, Instructor, schema garantido, retry automático |
| 03 | `03_validacao_e_reparo.ipynb` | `json_repair`, pipeline LLM → reparo → validação → retry |
| 04 | `04_extracao_estruturada.ipynb` | Extração de currículos, contratos, notas fiscais e PDFs |

---

## 📂 Estrutura

02_Structured_Outputs/   
├── AGENT_CONTEXT.md   
├── README.md   
├── 01_json_mode.ipynb   
├── 02_pydantic_e_instructor.ipynb   
├── 03_validacao_e_reparo.ipynb   
├── 04_extracao_estruturada.ipynb   
└── schemas/   
    ├── curriculo.py   
    ├── contrato.py   
    └── nota_fiscal.py   


---

## ⚙️ Pré-requisitos

- Ambiente `esp_ai` ativo
- `.env` configurado na raiz do projetão:

```env
LLM_PROVIDER=deepseek
LLM_MODEL=deepseek-chat
DEEPSEEK_API_KEY=sk-...
```

* **Dependências:** `pydantic`, `instructor`, `json-repair`, `pdfplumber`

* **Opcional:** `reportlab` (só para gerar PDF de teste na demo)

---

## 🚀 Como executar

**Bootstrap padrão:**

```python
import sys
from pathlib import Path

_p = Path.cwd().resolve()
while _p != _p.parent and not (_p / 'shared').is_dir():
    _p = _p.parent
sys.path.insert(0, str(_p))

import shared.bootstrap as bs
bs.setup()

from dotenv import load_dotenv
load_dotenv(bs.get_project_root() / '.env')
```

---

## 💡 Conceitos-chave

**JSON mode** — `response_format={'type': 'json_object'}`. Garante JSON sintaticamente válido, mas não garante schema.

**Pydantic** — biblioteca de validação de dados com type hints. Define schemas (tipos, ranges, enums).

**Instructor** — biblioteca que transforma schema Pydantic em chamada ao LLM, com retry automático.

`json_repair` — biblioteca que conserta JSON quebrado (vírgula sobrando, aspas simples, markdown em volta, etc.). Não valida schema.

**Extração estruturada** — transformar texto não estruturado em JSON validado por schema.

---

## 📌 Pipeline recomendado

LLM → json_repair → Pydantic → retry

| Camada	| Resolve   | 
|---|---|
| JSON mode	| JSON sintaticamente válido    | 
| json_repair	| JSON quebrado por "escorregão"    | 
| Pydantic	| Schema (tipos, ranges, enums) | 
| Retry	| Se a validação falhar, tenta de novo  | 

---

## ⚠️ Limitações

* **JSON mode não garante schema** — o modelo pode inventar campos ou violar regras.

* **Retry não é mágica** — schema impossível falha mesmo com retry.

* `json_repair` conserta sintaxe, mas não schema.

* **PDFs escaneados (imagem) não funcionam** — pdfplumber só extrai texto.

---