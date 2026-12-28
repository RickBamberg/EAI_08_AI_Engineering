# 04 — State e Memory

**Submódulo de** `EAI_08_AI_Engineering`  
**Ambiente:** `esp_ai` (Python 3.11)

---

## 🎯 Objetivo de aprendizado

Este submódulo ensina a construir a **camada de memória** de agentes LLM.
Você vai aprender as 4 estratégias conversacionais, os 4 tipos de memória,
como persistir tudo com **criptografia + TTL + backup**, e como **comprimir
histórico** com perda controlada preservando fatos críticos.

Ao final, você será capaz de:

- ✅ Escolher entre **Buffer, Sliding, Summary e Hybrid** por cenário.
- ✅ Implementar os **4 tipos** de memória (working, episódica, semântica, procedural).
- ✅ Persistir memória com **`schema_version`**, **Fernet** e **backup rotativo**.
- ✅ Comprimir conversas longas com **fact-preserving** e medir **cobertura de fatos**.
- ✅ Integrar tudo em uma fachada única (`PersistentMemoryStore` + `MemoryHub`).

---

## 📚 Notebooks

| # | Notebook | Foco |
|---|---|---|
| 01 | `01_memoria_conversacional.ipynb` | Buffer, sliding window, summary e hybrid (com benchmark de tokens) |
| 02 | `02_tipos_de_memoria.ipynb` | Working, episódica, semântica e procedural + `MemoryHub` |
| 03 | `03_memoria_persistente.ipynb` | `schema_version`, JSON × SQLite, Fernet, TTL, compactação e backup |
| 04 | `04_compressao_de_historico.ipynb` | Resumo único, hierárquico, map-reduce e fact-preserving (com métricas) |

---

## 📂 Estrutura

04_State_e_Memory/  
├── AGENT_CONTEXT.md  
├── README.md  
├── 01_memoria_conversacional.ipynb  
├── 02_tipos_de_memoria.ipynb  
├── 03_memoria_persistente.ipynb  
└── 04_compressao_de_historico.ipynb  

---

## ⚙️ Pré-requisitos

- Ambiente `esp_ai` ativo
- `.env` configurado na raiz do projetão:

```env
LLM_PROVIDER=deepseek
LLM_MODEL=deepseek-chat
DEEPSEEK_API_KEY=sk-...
```

* Dependências: `cryptography` (para Fernet no notebook 03)

* `shared/llm_factory.py` com `filtro _strip_safety` ativo (default)

---

## 💡 Conceitos-chave

**Buffer Memory** — Mantém o histórico completo. Máxima fidelidade, custo máximo.

**Sliding Window** — Só as últimas N trocas. Barato, mas esquece fatos antigos.

**Summary Memory** — Resumo incremental + janela curta. Bom equilíbrio.

**Hybrid Memory** — Resumo (longo prazo) + janela (curto prazo). Padrão de produção.

**Memória Episódica** — Eventos com timestamp ("o que aconteceu").

**Memória Semântica** — Fatos consolidados ("o que é verdade sobre o usuário").

**Memória Procedural** — Habilidades e procedimentos ("como fazer X").

`schema_version` — Todo arquivo carrega a versão do formato. Migrações rodam em cadeia.

**Fernet** — Criptografia simétrica (AES-128 + HMAC) para PII em repouso.

**Fact-Preserving** — Compressão que extrai fatos em JSON antes de resumir, para garantir cobertura.

---

## 📌 Estratégia de memória — Regra de Ouro

| Situação	| Use   | 
|---|---|
| Conversa curta (< 20 turnos)	| Buffer    | 
| Chat aberto sem fatos críticos	| Sliding Window    | 
| Sessão longa com fatos importantes	| Summary   | 
| Assistente pessoal / tutor	| Hybrid ✅ | 
| Agente com decisões dependentes de identidade	| Hybrid + Semântica    | 

> **Compressão:** prefira fact-preserving quando o agente depende de
nome, decisões ou pendências. Resumo único comprime mais, mas perde fatos.

---

## 📖 Recursos recomendados

* `LangChain Memory Types` (referência de patterns)

* `Building Effective Agents` (Anthropic)

* `OWASP Top 10 for LLM Applications` (seção PII)

* `LGPD` — Guia de Boas Práticas (retenção e esquecimento)

---