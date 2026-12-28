# AGENT_CONTEXT — EAI_08 / 03_Workflows

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este submódulo via RAG.
> **Última atualização**: Outubro 2026
> **Versão**: 1.0
> **Submódulo pai**: `EAI_08_AI_Engineering`

---

## 1. RESUMO EXECUTIVO

**Submódulo**: `03_Workflows`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Ensina a estruturar **fluxos determinísticos** com LLMs
(chains, roteamento, map-reduce) e a diferenciar de **agentes autônomos**.
**Notebooks**: 4, todos novos.

---

## 2. ESTRUTURA DE ARQUIVOS

03_Workflows/  
├── AGENT_CONTEXT.md [este arquivo]  
├── README.md [versão humana]  
├── 01_chains_sequenciais_e_paralelas.ipynb  
├── 02_roteamento_de_prompts.ipynb  
├── 03_map_reduce_com_llm.ipynb  
└── 04_workflows_vs_agentes.ipynb  

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| fluxo de trabalho | workflow |
| cadeia | chain |
| cadeia sequencial | sequential chain |
| cadeia paralela | parallel chain |
| roteamento | routing |
| roteador | router |
| mapa-redução | map-reduce |
| âncora | anchor (embedding example) |
| agente | agent |
| ferramenta | tool |
| chamada de ferramenta | tool call |
| executor de thread | thread pool executor |
| limite de contexto | context window |
| previsibilidade | predictability |

---

## 4. PADRÕES DO SUBMÓDULO

### 4.1. Chain Sequencial

```python
def chain_sequencial(texto):
    topico = extrair_topico(texto)
    titulo = gerar_titulo(topico)
    return {"topico": topico, "titulo": titulo}
```

### 4.2. Chain Paralela

```python
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
    futures = {executor.submit(func, texto): nome for nome, func in tarefas.items()}
    for future in concurrent.futures.as_completed(futures):
        resultados[nome] = future.result()
```

### 4.3. Roteamento por Embeddings

```python
emb_pergunta = normalizar(modelo_emb.encode([pergunta])[0])
# Compara com as âncoras de cada categoria e escolhe a de maior similaridade
```

### 4.4. Map-Reduce

```python
chunks = dividir_em_chunks(texto, tamanho_max=3000)
# MAP: processa cada chunk em paralelo
# REDUCE: junta os resumos parciais num resumo final
```

---

## 5. NOTEBOOKS — CONTEXTO DETALHADO

### 5.1. `01_chains_sequenciais_e_paralelas.ipynb`

**Conceitos:**

* Workflow vs Agente (teoria).

* Chain sequencial (output → input).

* Chain paralela (`ThreadPoolExecutor`).

**Resultados validados:**

* **Sequencial:** 5.40s (benchmark).

* **Paralelo:** 2.48s (benchmark).

* **Ganho:** 54% mais rápido.

**Armadilha:** O modelo pode retornar markdown (`**título**`) se o prompt não pedir texto puro.

---

### 5.2. `02_roteamento_de_prompts.ipynb`

**Conceitos:**

* Roteamento por **Regras** (`if palavra in pergunta`).

* Roteamento por **LLM** (classificador).

* Roteamento por **Embeddings** (similaridade com âncoras).

* Classe `Router` unificada.

**Resultados validados (benchmark):**

| Abordagem	| Acurácia	| Tempo/pergunta    | 
|---|---|---|
| Regras	| 6/7	| 0.0 ms    | 
| LLM	| 7/7	| 1648.9 ms | 
| Embeddings	| 7/7	| 24.1 ms   | 

**Insight:** Embeddings são a "bala de prata" — 100% de acurácia com latência muito baixa. O LLM é preciso, mas caro.

**Warning inofensivo:** Hugging Face emite warning de "unauthenticated requests" se não houver HF_TOKEN. Não afeta a execução.

---

### 5.3. `03_map_reduce_com_llm.ipynb`

**Conceitos:**

* Context window limitado.

* Chunking (respeitando parágrafos).

* MAP (paralelo) + REDUCE.

* Pipeline `resumir_documento_longo()`.

**Resultados validados:** 

* **Texto base:** `04_RAG/AGENT_CONTEXT.md` (~8k tokens, 11 chunks).

* **MAP:** 15.8s (11 chunks em paralelo).

* **REDUCE:** 3.6s.

* O resumo final capturou a essência do documento (RAG, 10 notebooks, gargalo de chunking).

**Limitações:** Pode quebrar a coesão do texto. Custo = N chamadas (uma por chunk).

---

### 5.4. `04_workflows_vs_agentes.ipynb`

**Conceitos:**

* Workflow determinístico (extração → geração → formatação).

* Agente com `ToolRunner` (tools: `calcular`, `info_sistema`).

**Resultados validados:**

* **Workflow:** 11.57s (geração de texto livre é lenta).

* **Agente:** 3.02s (usou tools determinísticas que são instantâneas).

* **Insight:** Agentes podem ser mais rápidos que workflows se usarem tools determinísticas (ex: matemática, data/hora) em vez de geração de texto livre.

**Armadilha:** Agentes podem entrar em loop se as tools não resolverem o problema.

---

## 6. ERROS COMUNS / ARMADILHAS

1. **Workflow é frágil** a variações de input (ex: nome/email em formatos diferentes).

2. **Agente pode entrar em loop** se as tools não resolverem (o LLM tenta de novo).

3. `ThreadPoolExecutor` **com muitas threads** pode estourar o rate limit da API.

4. **O modelo pode retornar markdown** (`**texto**`) quando não deveria.

5. **Map-Reduce quebra a coesão** de textos muito dependentes de contexto global.

6. **Reduzir muitos chunks** num único Reduce pode perder detalhes.

---

## 7. O QUE NÃO ESTÁ AQUI
**
* **Structured Outputs** (JSON, Pydantic) → `02_Structured_Outputs`

* **Memória e estado** → `04_State_e_Memory`

* **Orquestração (async)** → `05_Orchestration`

* **Guardrails** → `06_Guardrails`

* **Observabilidade** → `07_Evaluation_e_Observability`

* **Agentes avançados** (ReAct, MCP) → `EAI_09_Agentes_e_MCP`

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `01_LLM_Applications`:

* Chains usam o `shared/llm_factory` e o `shared/tool_runner`.

→ `02_Structured_Outputs`:

* Os workflows podem usar JSON mode ou Instructor para garantir a saída das etapas.

→ `04_State_e_Memory`:

* Workflows com histórico precisam de memória persistente.

→ `EAI_09_Agentes_e_MCP`:

* Agentes avançados (ReAct, MCP) expandem o que vimos no notebook 04.

---

## 9. FAQ

**Q: O que é um workflow em LLMs?**
A: Fluxo de execução pré-definido no código. O desenvolvedor define os passos (A → B → C), e o LLM apenas executa cada passo.

**Q: Qual a diferença entre workflow e agente?**
A: Workflow é determinístico (sempre o mesmo caminho). Agente é autônomo (o LLM decide o próximo passo e usa tools).

**Q: Qual a vantagem da chain paralela?**
A: Reduz o tempo total de execução. No benchmark do curso, o paralelo foi 54% mais rápido que o sequencial.

**Q: O que é Map-Reduce com LLM?**
A: Divide um documento longo em chunks (Map), processa cada um (em paralelo) e junta os resultados (Reduce). Resolve o limite do context window.

**Q: Qual a melhor forma de rotear prompts?**
A: Embeddings (melhor acurácia + baixa latência). O LLM é preciso, mas custa ~1.6s por chamada.

**Q: Como funciona o roteamento por embeddings?**
A: Cada categoria tem exemplos (âncoras). O embedding da pergunta é comparado com os embeddings das âncoras, e a categoria mais similar vence.

**Q: Por que o agente foi mais rápido que o workflow no notebook 04?**
A: O workflow usou geração de texto livre (lento). O agente usou tools determinísticas (`calcular`, `info_sistema`), que são instantâneas.

**Q: Quando usar workflow e quando usar agente?**
A: Use workflow se o caminho é conhecido e fixo. Use agente se o problema é aberto e exige decisão autônoma.

**Q: O que é o `ThreadPoolExecutor`?**
A: Classe do `concurrent.futures` que gerencia um pool de threads. Usada para rodar tarefas I/O-bound em paralelo (como chamadas de API).

**Q: Map-Reduce sempre melhora a qualidade?**
A: Não. Pode quebrar a coesão de textos longos e dependentes de contexto global. É uma solução para o limite de contexto, não uma melhoria de qualidade.

**Q: Posso usar `asyncio` em vez de `ThreadPoolExecutor`?**
A: Sim, mas as chamadas ao SDK da OpenAI (síncrono) não são nativas para async. `ThreadPoolExecutor` é mais simples para esse caso.

**Q: O que é "âncora" no roteamento por embeddings?**
A: São os exemplos de cada categoria. A qualidade das âncoras determina a qualidade do roteamento.

**Q: O warning do Hugging Face é problema?**
A: Não. É só um aviso de que você não está autenticado. A execução funciona normalmente.

**Q: Como evitar loops em agentes?**
A: Defina um limite de iterações (`max_iteracoes` no `ToolRunner`), use tools com escopo claro e prompts que instruam o agente a responder quando não houver mais ações.

**Q: Qual a diferença entre `chain sequencial` e `map-reduce`?**
A: A sequencial passa o output de uma etapa para a próxima. O map-reduce processa partes em paralelo e junta no final.

---

## 10. TAGS DE BUSCA

`#workflows #chains #sequential-chain #parallel-chain`
`#map-reduce #chunking #thread-pool-executor #routing`
`#prompt-routing #embeddings #regras #llm-classifier`
`#agents #agentes #tool-calling #tool-runner`
`#deterministico #autonomo #latencia #benchmark`
`#eai-08 #03-workflows #submodulo-workflows`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Submódulo:** `03_Workflows`
**Última atualização:** `Outubro 2026`

---