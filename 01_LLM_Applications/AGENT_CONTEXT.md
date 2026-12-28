# AGENT_CONTEXT — EAI_08 / 01_LLM_Applications

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este submódulo via RAG.
> **Última atualização**: Outubro 2026
> **Versão**: 1.0
> **Submódulo pai**: `EAI_08_AI_Engineering`

---

## 1. RESUMO EXECUTIVO

**Submódulo**: `01_LLM_Applications`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Primeiro submódulo do `EAI_08`. Ensina a construir
aplicações reais com LLMs — não só chamar a API, mas usá-la como componente
de software.
**Notebooks**: 6 no total — 3 migrados do projeto antigo (`01`–`03`) e 3 novos
(`04`–`06`).
**Origem dos migrados**: projeto antigo `02_Modelos_PreTreinados` (migrados para o `EAI_08`).

---

## 2. ESTRUTURA DE ARQUIVOS

01_LLM_Applications/  
├── AGENT_CONTEXT.md [este arquivo]  
├── README.md [versão humana]  
├── 01_uso_apis_llm.ipynb [migrado — APIs básicas]  
├── 02_function_calling.ipynb [migrado — tools]  
├── 03_ferramentas_customizadas.ipynb [migrado — tools avançadas]  
├── 04_context_engineering.ipynb [NOVO — context engineering]  
├── 05_aplicacao_llm_completa.ipynb [NOVO — lib.py + app.py]  
└── 06_tratamento_de_erros_e_retries.ipynb [NOVO — retry, circuit breaker]  


---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| chamada de API | API call |
| chamada de função | function calling / tool calling |
| ferramenta | tool |
| janela de contexto | context window |
| engenharia de contexto | context engineering |
| perda no meio | lost in the middle |
| compressão de histórico | history compression |
| delimitador | delimiter |
| nova tentativa | retry |
| backoff exponencial | exponential backoff |
| jitter | jitter |
| disjuntor | circuit breaker |
| fallback | fallback |
| cache | cache |
| idempotência | idempotency |
| chave de idempotência | idempotency key |
| registro | logging |
| estado (Streamlit) | state (Streamlit) |

---

## 4. PADRÕES DO SUBMÓDULO

### 4.1. Bootstrap padrão

Todos os notebooks usam o snippet canônico:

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

### 4.2. API via llm_factory

```python
from shared.llm_factory import chat, chat_stream, get_provider_info

resposta = chat("O que é RAG?")
for chunk in chat_stream("Explique atenção"):
    print(chunk, end="", flush=True)
```

### 4.3. Tools via tool_runner

```python
from shared.tool_runner import ToolRunner

runner = ToolRunner(system="Assistente técnico", verbose=True)
runner.registrar(tool_def, funcao_python)
resposta = runner.perguntar("Quantos arquivos .py existem?")
```

### 4.4. Aplicação completa (lib.py / app.py)

```python
# assistente_lib.py
class AssistenteLLM:
    def __init__(self, max_historico=10): ...
    def responder(self, pergunta: str) -> dict: ...

# app.py
import streamlit as st
from assistente_lib import AssistenteLLM

if 'assistente' not in st.session_state:
    st.session_state.assistente = AssistenteLLM()
```

---

## 5. NOTEBOOKS — CONTEXTO DETALHADO

### 5.1. `01_uso_apis_llm.ipynb` (migrado)

**Conceitos implementados:**

* Estrutura de mensagens: `system` / `user` / `assistant`

* `temperature` (0.0 = determinístico, 1.0 = criativo)

* `max_tokens` (limite da resposta)

* Streaming com `chat_stream()`

* Multi-turno (enviar histórico completo)

* Estimativa de custo (DeepSeek: $0.27/1M input, $1.10/1M output)

**Parâmetros importantes:**

| `temperature`	| Comportamento	| Uso   | 
|---|---|---|
| 0.0	| Determinístico	| Código, extração  | 
| 0.2	| Focado (padrão)	| Q&A técnico   | 
| 0.7	| Criativo	| Brainstorm    | 
| 1.0	| Muito criativo	| Poesia    | 

**Bibliotecas:** `shared.llm_factory`, `openai`, `dotenv`

---

### 5.2. `02_function_calling.ipynb` (migrado)

**Conceitos implementados:**

* Definição de tool: `name` + `description` + `parameters` (JSON schema)

* Ciclo completo: pergunta → tool_call → execução → resposta

* `ToolRunner` como interface OO

* Tratamento de DSML (formato proprietário do DeepSeek) via `shared/tool_runner.py`

**Tools implementadas:**

* `calcular(operacao, a, b)` — matemática

* `info_sistema(incluir)` — data, Python, diretório

* `listar_arquivos(caminho, extensao)` — lista arquivos

* `resumo_modulo(modulo)` — info de módulos do curso

**Armadilha:** DeepSeek às vezes "vaza" tool calls no campo content em vez de `tool_calls`. O `tool_runner.py` detecta e parseia automaticamente.

**Bibliotecas:** `shared.llm_factory`, `shared.tool_runner`, `pathlib`, `datetime`

---

### 5.3. `03_ferramentas_customizadas.ipynb` (migrado)

**Conceitos implementados:**

* Ferramentas ricas: busca web, leitura de arquivo, geração de código

* Composição: agente combina múltiplas ferramentas

* Tratamento de falhas: ferramenta retorna erro como string

**Ferramentas implementadas:**

* `calcular(expressao)` — eval com whitelist

* `buscar_web(query, max_resultados)` — DuckDuckGo HTML

* `ler_arquivo(caminho, max_linhas)` — valida caminho dentro do projeto

* `listar_arquivos(caminho, extensao)` — rglob com filtros

* `gerar_codigo(descricao, contexto)` — LLM especializado em Python

**Boas práticas:**

* Sempre retornar string (não lançar exceção)

* Descrição precisa no schema (o LLM decide baseado nela)

* `required correto`

**Bibliotecas:** `shared.llm_factory`, `shared.tool_runner`, `requests`, `beautifulsoup4`

---

### 5.4. `04_context_engineering.ipynb` [NOVO]

**Conceitos implementados:**

* Diferença entre prompt engineering e context engineering

* Context window (DeepSeek: 64k tokens)

* "Lost in the middle" — informação no meio é ignorada

* Priorização: system → RAG → histórico → pergunta

* Delimitadores (XML tags, markdown)

* Compressão de histórico (resumir antes de enviar)

**Experimento:**

4 estratégias testadas com a mesma pergunta:

1. Sem contexto → alucinou (inventou 4 significados de EAI_07)

2. Contexto truncado (200 chars) → correto

3. Contexto completo (1016 chars) → correto + detalhes

4. Com delimitadores → mesmo resultado

**Insights:**

* Sem contexto = alucinação (e 5× mais lento: 10.27s vs 1.86s)

* Contexto truncado já resolve se a informação crítica está no início

* Delimitadores não fazem diferença em contextos curtos (< 2k tokens)

* Compressão de histórico curto piora (adiciona texto explicativo)

**Bibliotecas:** `shared.llm_factory`

---

### 5.5. `05_aplicacao_llm_completa.ipynb` [NOVO]

**Conceitos implementados:**

* Junção de API + tools + context engineering numa app

* Padrão `assistente_lib.py` / `app.py`

* `st.session_state` para histórico

* Tratamento de erros com `try/except`

* Testes em 3 níveis (unitário, integração, avaliação)

**Classe implementada:**

```python
class AssistenteLLM:
    def responder(self, pergunta: str) -> dict:
        # 1. Context engineering (monta prompt)
        # 2. ToolRunner (tools)
        # 3. LLM (resposta)
        # 4. Histórico
        # 5. Retorna {resposta, tempo_s, erro, n_historico}
```

**Tools:** calcular, info_sistema.

**Testes:**

* Sem tool → resposta geral

* Com tool → cálculo correto

* Multi-turno → mantém contexto

* Fora do escopo → responde com conhecimento geral

**Armadilha:** no Streamlit, `st.session_state` é necessário porque cada interação
recria o script. Sem ele, o histórico seria perdido.

**Bibliotecas:** `shared.llm_factory`, `shared.tool_runner`, `streamlit` (só no `app.py`)

---

### 5.6. `06_tratamento_de_erros_e_retries.ipynb` [NOVO]

**Conceitos implementados:**

* Tipos de erro: `RateLimitError`, `APITimeoutError`, `APIConnectionError`, `APIStatusError`

* Retry com backoff exponencial (manual + `tenacity`)

* Circuit breaker (CLOSED → OPEN → HALF_OPEN)

* Fallback entre providers (DeepSeek → OpenAI → Ollama)

* Cache de respostas (hash do prompt)

* Logging estruturado (sem API keys, sem PII)

* Cliente resiliente combinando tudo

**Resultados validados:**

| Mecanismo	| Resultado | 
|---|---|
| Retry manual	| 2 falhas → sucesso na 3ª, esperas 0.7s → 1.3s | 
| `tenacity`	| Logging automático de cada tentativa  | 
| Circuit breaker	| Abriu após 2 falhas, parou de tentar  | 
| Fallback	| DeepSeek falhou → OpenAI respondeu    | 
| Cache	| 1s → 0s (100% de economia)    | 
| Logging	| JSON estruturado  | 

**Regra de retry:**

| Erro	| Retry?    | 
|---|---|
| 5xx (servidor)	| ✅ Sim    | 
| Rate limit	| ✅ Sim    | 
| Timeout	| ✅ Sim    | 
| 4xx (client)	| ❌ Não    | 

**Bibliotecas:** `openai`, `tenacity`, `hashlib`, `logging`

---

## 6. ERROS COMUNS / ARMADILHAS

1. **Sem contexto, o LLM alucina** — e fica mais lento (10s vs 2s).

2. **"Lost in the middle"** — informação no meio do contexto é ignorada.

3. **Compressão de histórico curto piora** — só vale para históricos longos (20+ msgs).

4. **Retry em erro 4xx não resolve** — `401` (auth), `400` (client) não se recuperam.

5. **Circuit breaker mal configurado** — pode travar o sistema por tempo demais.

6. **API de LLM não é idempotente** — retry pode duplicar chamadas. Use cache.

7. `temperature=0.0` garante reprodutibilidade, mas não é determinístico 100% em todos os providers.

8. **Streaming não funciona com todas as tools** — `chat_stream` é separado do `ToolRunner`.

9. **DSML do DeepSeek** — precisa do `tool_runner.py` para parsear.

10. **`tenacity` + `circuit breaker`** — combinar pode duplicar retries. Cuidado.

---

## 7. O QUE NÃO ESTÁ AQUI

**Para evitar alucinação do agente RAG:**

* Structured outputs (JSON mode, Pydantic) → `02_Structured_Outputs`

* Workflows (chains, roteamento) → `03_Workflows`

* Memória e estado (persistência) → `04_State_e_Memory`

* Orquestração (padrões async) → `05_Orchestration`

* Guardrails (input/output) → `06_Guardrails`

* Observabilidade (métricas, Langfuse) → `07_Evaluation_e_Observability`

* Projetos práticos → `Projetos/`

* RAG completo → `EAI_07/04_RAG`

* Fine-tuning → `EAI_07/05_Fine_Tuning`

* Multimodal → `EAI_07/06_Multimodal`

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `EAI_07/01_Fundamentos_LLM:`

* Fundamentos de atenção, tokenização, quantização.

→ `EAI_07/02_Modelos_e_APIs:`

* API via `llm_factory`, tools via `tool_runner`.

→ `EAI_07/03_Prompt_Engineering:`

* Técnicas de prompting (`few-shot`, `CoT`) usadas aqui.

→ `EAI_08/02_Structured_Outputs:`

* Próximo passo: forçar saída em `JSON/Pydantic`.

→ `EAI_08/05_Orchestration`:

* Padrões async e falhas parciais se conectam com `retry/fallback`.

---

## FAQ

**Q: O que é function calling?**
A: Mecanismo em que o LLM decide chamar uma função Python com parâmetros
específicos. O `tool_runner.py` executa e devolve o resultado ao modelo.

**Q: O que é context engineering?**
A: Gerenciar tudo que entra no LLM (system, RAG, histórico, ferramentas,
pergunta), não só o prompt. Inclui priorização, compressão e delimitadores.

**Q: O que é "lost in the middle"?**
A: Fenômeno em que LLMs prestam menos atenção ao meio do contexto.
Informação crítica deve estar no início ou no fim.

**Q: O que é backoff exponencial?**
A: Esperar cada vez mais entre retries (1s → 2s → 4s → 8s) para dar tempo
ao servidor se recuperar.

**Q: O que é circuit breaker?**
A: Parar de tentar um serviço após N falhas consecutivas. Protege o servidor
de ser sobrecarregado. Depois de um tempo, tenta de novo (HALF_OPEN).

**Q: O que é fallback?**
A: Tentar outro provider se o principal falha (ex: DeepSeek → OpenAI).

**Q: O que é idempotência?**
A: Garantir que uma operação executada 2× tem o mesmo efeito que executada 1×.
Importante em retry — para não duplicar chamadas.

**Q: Por que a API de LLM não é idempotente?**
A: A maioria dos providers não suporta idempotency key nativa. Solução:
cache local por hash do prompt.

**Q: Como testar resiliência sem API real?**
A: Usar `ClienteFake` que simula falhas (como no notebook 06).

**Q: O `tenacity` substitui a implementação manual?**
A: Sim, e oferece mais opções (`logging`, `callbacks`, `políticas de retry`).
Mas entender o manual é importante.

**Q: O que é `DSML`?**
A: Formato proprietário do DeepSeek para tool calls. O `shared/tool_runner.py`
detecta e parseia.

**Q: Por que o ToolRunner é importante?**
A: Abstrai o ciclo de tool calling + tratamento de DSML + fallback. Sem ele,
você reimplementaria isso em cada app.

**Q: Como o `st.session_state` funciona?**
A: O Streamlit recria o script a cada interação. O `st.session_state`
persiste dados entre reruns (histórico, configurações, etc.).

**Q: Como testar uma aplicação LLM?**
A: 3 níveis: unitário (funções), integração (com LLM), avaliação (qualidade).

**Q: O que é `temperature=0.0`?**
A: Modo determinístico — sempre escolhe o token mais provável. Útil para
código, extração e testes.

**Q: Por que "sem contexto" foi 5× mais lento?**
A: O modelo "explorou" mais (alucinou, considerou alternativas). Com contexto,
vai direto ao ponto. Contexto reduz latência além de melhorar qualidade.

**Q: Delimitadores ajudam sempre?**
A: Só em contextos longos (> 2k tokens). Em contextos curtos, não fazem diferença.

**Q: Compressão de histórico funciona sempre?**
A: Só quando o histórico é longo (20+ msgs). Para históricos curtos,
a compressão adiciona texto explicativo que aumenta o tamanho.

---

## 10. TAGS DE BUSCA

`#llm-applications #function-calling #tool-calling #tools #tool-runner`
`#context-engineering #context-window #lost-in-the-middle #compression`
`#delimiters #retry #backoff-exponencial #circuit-breaker #fallback`
`#cache #idempotency #logging #tenacity`
`#lib-py #app-py #streamlit #session-state`
`#deepseek #dsml #llm-factory`
`#eai-08 #01-llm-applications #submodulo-llm-applications`

---

Versão: `1.0`
Módulo pai: `EAI_08_AI_Engineering`
Submódulo: `01_LLM_Applications`
Última atualização: `Outubro 2026`

---
