# Pipeline de Conteúdo

> Projeto final do submódulo `EAI_08_AI_Engineering`.
> Recebe um documento bruto (artigo, notícia, transcrição) e devolve um **pacote de conteúdo publicável**: metadados, resumo, post, snippets por canal e nota de QA.

---

## O que você vai ver

| Camada | O que faz | Vem de |
|---|---|---|
| Ingestão | Lê `.md`/`.txt`, limpa, conta tokens | — |
| Extração estruturada | Metadados via Pydantic + Instructor | `02_Structured_Outputs` |
| Transformações | Resumo, post e snippets em paralelo | `03_Workflows` |
| QA gate | LLM-judge com nota composta | `07_Evaluation` |
| Publicação | Pacote `.md` + `.json` | — |

---

## Setup

```bash
cd Projetos/Pipeline_de_Conteudo
pip install -r requirements.txt
cp ../../../.env .        # DEEPSEEK_API_KEY
```

**Rodar o notebook primeiro (ele cria os arquivos de exemplo em data/inputs/):**

```bash
jupyter notebook notebook/pipeline.ipynb
```

**Depois, subir a app:**

```bash
streamlit run app.py
```

---

## Como usar o notebook

1. **Setup** — bootstrap + load_dotenv + `get_provider_info()`.

2. **Etapa 1** — carrega `data/inputs/exemplo_artigo.md`, limpa, conta tokens.

3. **Etapa 2** — `instructor extrai `Metadados` (título, tópico, resumo, tags, entidades, sentimento).

4. **Etapa 3** — 3 cadeias em paralelo: `resumo`, `post`, `snippets` (twitter/linkedin/instagram).

5. **Etapa 4** — `LLM-judge` avalia fidelidade, clareza, coesao; Python calcula nota composta.

6. **Etapa 5** — monta `pacote_<fonte>.md` + `.json` em `data/outputs/`.

**Tempo médio:** ~14s por documento (medido com DeepSeek).

---

## Como usar a app

```bash
streamlit run app.py
```

* **Sidebar**: upload de arquivo (`.md` / `.txt`) ou seleção de arquivo em `data/inputs/`.

* **Botão "Processar":** roda o pipeline.

* **Tabs de resultado:**

  * **Metadados** — JSON estruturado.

  * **Resumo** — 3 bullets.

  * **Post** — long-form.

  * **Snippets** — por canal.

  * **QA** — critérios + nota + status.

  * **Pacote (.md)** — prévia completa.

* **Download:** pacote .md e .json.

O `st.session_state` guarda o último pacote — trocar de aba não perde.

---

## Estrutura

Pipeline_de_Conteudo/  
├── AGENT_CONTEXT.md        # contexto para RAG  
├── README.md               # este arquivo  
├── requirements.txt  
├── app.py                  # Streamlit  
├── notebook/  
│   └── pipeline.ipynb      # notebook end-to-end  
└── data/  
    ├── inputs/             # .md / .txt de entrada  
    └── outputs/            # pacotes gerados  

---

## Padrões (herdados dos submódulos)

* **Setup:** `bs.setup()` + `load_dotenv` + `get_provider_info()`.

* **LLM:** `shared.llm_factory.chat()`.

* **Extração:** `instructor.from_provider("deepseek/deepseek-chat", ...)`.

* **QA:** LLM extrai critérios, Python calcula nota (nunca o LLM).

* **JSON:** `json_repair` antes de `json.loads`.

* **App:** `st.session_state` para persistir entre reruns.

---

## Resultados validados

Rodando com DeepSeek em `exemplo_artigo.md` (781 chars):

| Etapa	| Resultado | 
|---|---|  
| Ingestão	| 781 chars · 195 tokens · 8 parágrafos | 
| Metadados	| 8 tags · 2 entidades · sentimento neutro  | 
| Resumo	| 551 chars | 
| Post	| 4496 chars    | 
| Snippets	| twitter 216 / linkedin 1074 / instagram 1410  | 
| QA	| 3.0/3 (1ª chamada) · 2.2/3 (2ª chamada) — ambas aprovadas | 
| Duração total	| 14.34s    | 

> ⚠️ As duas chamadas de QA deram notas diferentes mesmo com temperature=0 — variabilidade esperada em LLMs. Threshold 2.0 absorve.

---

## Armadilhas conhecidas

1. **Docs > 16k tokens:** precisa de chunking. Ver `03_Workflows/03_map_reduce_com_llm`.

2. **QA com `criterios`:** null: `json_repair` não valida schema; a nota vira 0. Comportamento correto (reprovado).

3. **Rate limit:** 3 workers paralelos é conservador. Não suba sem monitorar 429.

4. **Sobrescrita:** rodar 2× no mesmo arquivo sobrescreve o pacote anterior. Idempotência por hash é melhoria futura.

5. **LLM-judge varia com `temperature=0`:** redução, não eliminação. Mediana de 2–3 chamadas é mais robusta em produção.

---

**Módulo:** `EAI_08_AI_Engineering`
**Projeto:** `Pipeline_de_Conteudo`
**Versão:** `1.0`

---