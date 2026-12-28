# 01 — LLM Applications

**Submódulo de** `EAI_08_AI_Engineering`  
**Ambiente:** `esp_ai` (Python 3.11)

---

## 🎯 Objetivo de aprendizado

Este submódulo ensina a **construir aplicações reais com LLMs** — não apenas
chamar a API, mas usá-la como componente de software.

Ao final, você será capaz de:

- ✅ Fazer chamadas de API com controle de custo e latência
- ✅ Implementar **function calling** (tools) com o LLM
- ✅ Criar **ferramentas customizadas** (busca web, leitura de arquivo)
- ✅ Aplicar **context engineering** (priorização, compressão, delimitadores)
- ✅ Construir uma **aplicação completa** (`lib.py` + `app.py`)
- ✅ Tratar **erros e retries** em produção (backoff, circuit breaker, fallback)

---

## 📚 Notebooks

| # | Notebook | Foco |
|---|---|---|
| 01 | `01_uso_apis_llm.ipynb` (migrado) | APIs, mensagens, `temperature`, streaming, custo |
| 02 | `02_function_calling.ipynb` (migrado) | Definição de tools, ciclo completo, DSML |
| 03 | `03_ferramentas_customizadas.ipynb` (migrado) | Busca web, leitura de arquivo, geração de código |
| 04 | `04_context_engineering.ipynb` (novo) | Lost in the middle, compressão, delimitadores |
| 05 | `05_aplicacao_llm_completa.ipynb` (novo) | Padrão `lib.py`/`app.py`, tools + context + estado |
| 06 | `06_tratamento_de_erros_e_retries.ipynb` (novo) | Retry, circuit breaker, fallback, cache, logging |

---

## ⚙️ Pré-requisitos

- Ambiente `esp_ai` ativo
- `.env` configurado na raiz do projetão:

  ```env
  LLM_PROVIDER=deepseek
  LLM_MODEL=deepseek-chat
  DEEPSEEK_API_KEY=sk-...
  ```

  * Dependências: openai, python-dotenv, tenacity, requests, beautifulsoup4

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

PROJETO_BASE = bs.get_project_root()
```

## 💡 Conceitos-chave

**Function calling** — o LLM decide quando chamar uma função Python e com quais parâmetros.

**ToolRunner** — classe do `shared/tool_runner.py` que gerencia tools + ciclo de execução + fallback DSML.

**Context engineering** — gerenciar tudo que vai para o LLM (system, histórico, RAG, ferramentas, pergunta), não só a pergunta.

**Lost in the middle** — LLMs prestam mais atenção ao início/fim do contexto; informação no meio é ignorada.

**Backoff exponencial** — esperar cada vez mais entre retries (1s → 2s → 4s → 8s).

**Circuit breaker** — parar de tentar um serviço que está falhando, para não sobrecarregá-lo.

**Fallback** — tentar outro provider se o principal falhar.

---

## 📌 Padrões aprendidos

| Padrão	| Onde  | 
|---|---|
| Bootstrap padrão	| Todos | 
| shared/llm_factory.py para chamadas	| Todos | 
| shared/tool_runner.py para tools	| 02, 03, 05    | 
| Context engineering	    | 04, 05    | 
| Separação lib.py/app.py	| 05  | 
| Resiliência (retry, fallback, cache)	| 06    | 

---


