# Extrator Estruturado

> Projeto do `EAI_08_AI_Engineering`.
> Recebe **texto livre** (currículo, contrato, nota fiscal ou qualquer domínio) e devolve **objeto Pydantic validado**, com fallback em 2 camadas e rastreabilidade completa.

---

## O que você vai ver

| Camada | O que faz | Vem de |
|---|---|---|
| Ingestão | Lê `.txt` / `.md` / `.pdf`, limpa, normaliza | — |
| Schema | 3 predefinidos (currículo, contrato, nota) + custom | — |
| Extração 1 | `instructor` (schema garantido, retry automático) | `02_Structured_Outputs` |
| Extração 2 | JSON mode + `json_repair` + Pydantic | `02_Structured_Outputs` |
| Pipeline | instructor → fallback → erro | — |
| Saída | JSON com `_meta` (fonte, tentativas, duração) | — |

---

## Setup

```bash
cd Projetos/Extrator_Estruturado
pip install -r requirements.txt
cp ../../../.env .        # DEEPSEEK_API_KEY
```

Rodar o notebook primeiro (ele cria os arquivos de exemplo em data/inputs/):

```bash
jupyter notebook notebook/extrator.ipynb
```

Depois, subir a app:

```bash
streamlit run app.py
```

---

## Como usar o notebook

1. **Setup** — `bootstrap` + `load_dotenv` + `get_provider_info()`.

2. **Schemas** — define `Curriculo`, `Contrato`, `NotaFiscal` (com `ItemNotaFiscal` aninhado).

3. **Extração via Instructor** — camada 1, 3 testes (1 por schema).

4. **Extração via Fallback** — JSON mode + `json_repair` + Pydantic, 3 testes.

5. **Pipeline unificado** — `extrair(texto, schema)` com fallback automático.

6. **Batch** — roda 3×3 e monta tabela consolidada.

7. **Salvar** — `.json` com `_meta` em `data/outputs/`.

Tempo médio por extração: ~1.5–3s (depende do schema).

---

## Como usar a app

```bash
streamlit run app.py
```

* **Sidebar**: escolha do schema (3 predefinidos + custom), upload ou colar texto.

* **Botão "Extrair"**: roda o pipeline.

* **Resultado**:

  * **JSON** validado (com syntax highlighting).

  * **Métricas:** fonte (`instructor` / `fallback` / `erro`), tentativas, duração.

  * **Download** do `.json`.

`st.session_state` guarda o último resultado.

---

## Estrutura

Extrator_Estruturado/  
├── AGENT_CONTEXT.md  
├── README.md  
├── requirements.txt  
├── app.py  
├── notebook/  
│   └── extrator.ipynb  
└── data/  
    ├── inputs/         # .txt / .md / .pdf  
    └── outputs/        # extrações (.json)  

---

## Padrões (herdados dos submódulos)

* **Setup:** `bs.setup() + load_dotenv`.

* **LLM:** `shared.llm_factory.chat()` (fallback).

* **Extração:** `instructor.from_provider("deepseek/deepseek-chat", ...)` (camada 1).

* **Repair:** `json_repair` antes de `json.loads` (camada 2).

* **Validação:** Pydantic v2 (`schema(**dados)`).

* **App:** `st.session_state` para persistir entre reruns.

---

## Armadilhas conhecidas

1. `instructor` falha em schema muito grande — fallback salva (mas é menos robusto).

2. `json_repair` não valida schema — o `schema(**dados)` é que valida; captura `ValidationError` e `JSONDecodeError` no fallback.

3. **Pydantic coerge** `"27"` → `27` — por design. Para rigor, `strict=True`.

4. **PDF escaneado não funciona** — precisa de OCR.

5. **Custom schema via eval** — só para notebook/ambiente local. Não usar em produção multiusuário.

---

**Módulo:** `EAI_08_AI_Engineering`
**Projeto:** `Extrator_Estruturado`
**Versão:** `1.0`

---