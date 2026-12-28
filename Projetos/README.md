# Projetos — EAI_08

> Três projetos que fecham o `EAI_08_AI_Engineering`.
> Cada um aplica um conjunto diferente de submódulos num caso end-to-end.

---

## Mapa

| Projeto | Foco | Submódulos usados | Tempo de execução |
|---|---|---|---|
| `Extrator_Estruturado` | Texto livre → objeto Pydantic validado | `02` | ~2s/extração |
| `Pipeline_de_Conteudo` | Documento → pacote publicável | `02` + `03` + `05` + `07` | ~14s/documento |
| `App_com_Guardrails` | Chat protegido com auditoria | `01` + `06` | ~2s/mensagem |

---

## Quando usar cada

### `Extrator_Estruturado`
Você tem **texto não estruturado** (currículo, contrato, nota fiscal) e precisa **dados em campos** para banco/planilha.
- **Camada 1**: `instructor` (schema garantido, retry automático)
- **Camada 2**: JSON mode + `json_repair` + Pydantic (fallback)
- **Saída**: JSON com `_meta` (fonte, tentativas, duração)

### `Pipeline_de_Conteudo`
Você tem **um documento** (artigo, notícia) e precisa de **pacote de conteúdo** (metadados, resumo, post, snippets sociais) com QA gate.
- **Etapas**: Ingestão → Extração (instructor) → Transformações (chains paralelas) → QA Gate (LLM-judge) → Publicação
- **Saída**: `pacote_<fonte>.{md,json}` em `data/outputs/`

### `App_com_Guardrails`
Você tem **usuários externos** digitando texto e precisa proteger o LLM (input) e o usuário (output), com **auditoria**.
- **Input pipeline**: 6 validadores (tamanho, formato, idioma, PII, injection, toxicidade)
- **Output pipeline**: 4 filtros (toxicidade, PII, alucinação, formato)
- **`chat_blindado()`**: input → LLM → output → regeneração → fallback
- **Saída**: resposta + auditoria JSONL em `data/auditoria/`

---

## Padrão de qualidade (todos seguem)

- **Setup**: `bs.setup()` + `load_dotenv` + `get_provider_info()`
- **`AGENT_CONTEXT.md`** (10 seções) + **`README.md`** + **`requirements.txt`** + **`app.py`** + **`notebook/<nome>.ipynb`** + **`data/`**
- **`instructor.from_provider("deepseek/deepseek-chat", ...)`** para structured outputs (só nos 2 primeiros)
- **`shared.llm_factory.chat()`** para geração livre
- **`json_repair`** antes de `json.loads` cru
- **Streamlit** com `st.session_state` para persistir entre reruns
- **Fallback honesto** — nunca inventa dado

---

## Setup comum

```bash
cd Projetos/<nome_do_projeto>
pip install -r requirements.txt
cp ../../../.env .        # DEEPSEEK_API_KEY

# 1. Rodar notebook (cria data/inputs/ e valida)
jupyter notebook notebook/<nome>.ipynb

# 2. Subir app
streamlit run app.py
```

---

## Estrutura

Projetos/  
├── AGENT_CONTEXT.md          # contexto RAG desta pasta  
├── README.md                 # este arquivo  
├── Extrator_Estruturado/  
│   ├── AGENT_CONTEXT.md  
│   ├── README.md  
│   ├── requirements.txt 
│   ├── app.py
│   ├── notebook/extrator.ipynb
│   └── data/{inputs,outputs}/
├── Pipeline_de_Conteudo/
│   ├── AGENT_CONTEXT.md
│   ├── README.md
│   ├── requirements.txt
│   ├── app.py
│   ├── notebook/pipeline.ipynb
│   └── data/{inputs,outputs}/
└── App_com_Guardrails/
    ├── AGENT_CONTEXT.md
    ├── README.md
    ├── requirements.txt
    ├── app.py
    ├── notebook/app_guardrails.ipynb
    └── data/auditoria/

---

## Como evoluir

De `Extrator` para Pipeline: o `Pipeline` usa a mesma extração estruturada, mas adiciona transformações + QA. Se você já domina `Extrator`, migrar é adicionar 3 cadeias.

De `Pipeline` para `App_com_Guardrails`: são complementares, não evolutivos. Um é batch protegido (`Pipeline`, LLM-judge no QA); o outro é chat protegido (App, guardrails em tempo real). Aplicações reais combinam os dois: chat com input validado → pipeline de extração dos dados → QA no output final.

Evolução natural: transformar `Pipeline_de_Conteudo` num agente que decide qual transformação rodar (`EAI_09_Agentes_e_MCP`).

---

**Módulo:** `EAI_08_AI_Engineering`
**Pasta:** `Projetos/`
**Versão:** `1.0`

---