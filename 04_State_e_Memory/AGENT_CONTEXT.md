# AGENT_CONTEXT — EAI_08 / 04_State_e_Memory

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este submódulo via RAG.
> **Última atualização**: Outubro 2026
> **Versão**: 1.0
> **Submódulo pai**: `EAI_08_AI_Engineering`

---

## 1. RESUMO EXECUTIVO

**Submódulo**: `04_State_e_Memory`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Ensina a construir a **camada de memória** de agentes LLM,
desde estratégias conversacionais até persistência criptografada e compressão
de histórico com perda controlada.
**Notebooks**: 4 (1 migrado + expandido, 3 novos).

---

## 2. ESTRUTURA DE ARQUIVOS

04_State_e_Memory/  
├── AGENT_CONTEXT.md [este arquivo]  
├── README.md [versão humana]  
├── 01_memoria_conversacional.ipynb  
├── 02_tipos_de_memoria.ipynb  
├── 03_memoria_persistente.ipynb  
└── 04_compressao_de_historico.ipynb  

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| memória conversacional | conversational memory |
| memória de curto prazo | working memory |
| memória episódica | episodic memory |
| memória semântica | semantic memory |
| memória procedural | procedural memory |
| janela deslizante | sliding window |
| memória híbrida | hybrid memory |
| resumo incremental | rolling summary |
| persistência | persistence |
| versionamento de schema | schema versioning |
| criptografia em repouso | encryption at rest |
| tempo de vida | time-to-live (TTL) |
| compactação | compaction |
| backup rotativo | rotating backup |
| preservação de fatos | fact preservation |
| compressão com perda | lossy compression |
| mapa-redução | map-reduce |
| cobertura de fatos | fact coverage |

---

## 4. PADRÕES DO SUBMÓDULO

### 4.1. Fachada `chat()` compatível com histórico

Todos os notebooks usam esta fachada — o `shared/llm_factory.chat()` é `str`-only,
mas a memória precisa enviar listas de mensagens.

```python
def chat(messages, system=None, **kw):
    if isinstance(messages, str):
        return _chat(messages, system=system, **kw)
    sys_parts = [m["content"] for m in messages if m["role"] == "system"]
    sys_str   = "\n\n".join(sys_parts) if sys_parts else system
    turnos    = [m for m in messages if m["role"] in ("user", "assistant")]
    if len(turnos) == 1 and turnos[0]["role"] == "user":
        return _chat(turnos[0]["content"], system=sys_str, **kw)
    linhas = [f"[{m['role'].upper()}]\n{m['content']}" for m in turnos]
    linhas.append("[USER]")
    return _chat("\n\n".join(linhas), system=sys_str, **kw)
```

### 4.2. Estratégias de memória (`01_memoria_conversacional.ipynb`)

```python
class BufferMemory:     # histórico completo (deque sem maxlen)
class SlidingWindowMemory:  # deque(maxlen=N*2)
class SummaryMemory:    # resumo incremental + deque(curto)
class HybridMemory:     # resumo + janela, com sumarização automática
```

### 4.3. MemoryHub (`02_tipos_de_memoria.ipynb`)

```python
hub = MemoryHub(usuario="kaik")
hub.sem.add(sujeito="kaik", predicado="estuda", objeto="IA")
hub.epi.add("pedido", "revisar notebook de RAG")
hub.responder("Como faço para migrar um notebook?")
# → injeta fatos + eventos + procedimentos no system, respeitando TTL
```

### 4.4. PersistentMemoryStore (`03_memoria_persistente.ipynb`)

```python
store = PersistentMemoryStore(usuario="kaik", backend="sqlite",
                              encrypt=True, default_ttl_days=90)
store.add("fato", "estuda IA")
store.recentes(5)
store.buscar("IA")
store.purge()
store.backup(manter=5)
```

### 4.5. Compressão adaptativa (`04_compressao_de_historico.ipynb`)

```python
def comprimir_adaptativo(conversa, janela_tokens=8000):
    uso = tokens(conversa) / janela_tokens
    if uso < 0.30: return {"estrategia": "none"}
    if uso < 0.60: return {"estrategia": "slide"}
    if uso < 0.80: return {"estrategia": "single_summary"}
    return {"estrategia": "hierarchical_facts"}
```

---

## 5. NOTEBOOKS — CONTEXTO DETALHADO

### 5.1. `01_memoria_conversacional.ipynb`

**Conceitos:**

* LLM stateless × memória como decisão de engenharia.

* Buffer, Sliding Window, Summary, Hybrid.

* estimate_tokens() como heurística de custo (~4 chars/token).

**Resultados validados:**

* **Buffer:** 7 mensagens, 85 tokens estimados após 3 turnos.

* **Sliding (`max=2`)**: janela de 4 mensagens; nome sai da janela.

* **Summary (`keep_last=1`)**: resumo acumulado preserva fatos antigos.

* **Hybrid (`window=4, every=2`)**: resumo consolidado em **128 tokens**.

**Armadilha:** O bot tende a repetir fatos nas próprias respostas (ex:
"Olá, Kaik!"). Isso faz o sliding window parecer que não esqueceu — porque o
fato vazou lateralmente. Para demonstrar o esquecimento, use system proibindo
o modelo de repetir dados do usuário.

---

### 5.2. `02_tipos_de_memoria.ipynb`

**Conceitos:**

* **Working Memory** — escopo de tarefa, volátil (deque).

* **Episodic Memory** — eventos com `timestamp`, persistidos em JSON.

* **Semantic Memory** — fatos (`sujeito, predicado, objeto`), extraídos via LLM.

* **Procedural Memory** — procedimentos (lista de passos).

* **`MemoryHub`** — orquestra as 4 e monta o prompt.

**Resultados validados:**

* **Semântica:** LLM extraiu 6 fatos de uma conversa sintética
(nome, idade, estudo, Python, café, projeto, provider).

* **Episódica:** busca por "`rag`" retornou 2 eventos correlatos.

* **Procedural:** recall("`migrar_notebook`") devolveu 4 passos.

* **`MemoryHub`:** resposta em "Como faço para migrar?" citou o episódio
anterior ("o `03_rag_basico` foi migrado com sucesso") — prova de que
a memória episódica funciona em produção.

**Armadilha:** Extração semântica inventa fatos se não instruída a não
fazê-lo. Sempre use `system="Nunca invente."` no prompt de extração.

---

### 5.3. `03_memoria_persistente.ipynb`

**Conceitos:**

* `schema_version` — todo arquivo versionado, migrações em cadeia.

* **JSON × SQLite** — prototipagem vs escala/filtro.

* **Fernet** — AES-128 + HMAC, chave em .env ou `.mem_key` (chmod 600).

* **TTL** — expira_em por item, `purge_expired()` remove.

* **Compactação** — quando N eventos > limiar, sumariza antigos via LLM.

* **Backup rotativo** — `.zip datado`, mantém N mais recentes.

**Resultados validados:**

* **Migração v1→v2:** `descricao → texto`, `confianca=0.5` adicionado.

* **JSONStore:** 4 itens → purge removeu 1 expirado → 3 restantes.

* **SQLiteStore:** comportamento idêntico (filtros por usuário/tipo OK).

* **Criptografia:** disco mostra `gAAAAABq5Ih_...` (Fernet), API mostra texto claro.

* **Compactação:** 15 eventos → 3 eventos + 1 resumo com resultado coerente.

* **Backup:** 4 chamadas com manter=3 → exatamente 3 zips remanescentes.

**Armadilhas:**

1. **PII em meta** — EncryptedMixin cifra só texto, não meta.
Estenda o `mixin` se precisar.

2. **Backup "sumido"** — rotação apaga o mais antigo. Não é bug; é política.

3. **`.mem_key` local** — em produção, use `KMS` ou `MEM_KEY` no `.env`.

---

### 5.4. `04_compressao_de_historico.ipynb`

**Conceitos:**

* Quando comprimir (30/60/80% da janela).

* **Resumo único** (baseline), hierárquico, map-reduce multi-nível.

* **Fact-preserving** — extrai JSON estruturado antes de prosear.

* **Adaptativo** — escolhe estratégia com base em `uso = tokens/janela`.

* **Métricas** — taxa de compressão × cobertura de fatos.

**Resultados validados** (conversa sintética de 18 turnos / ~317 tokens):

| Estratégia	| Taxa	| Cobertura	| Insight   | 
|---|---|---|---|
| Resumo único	| 2.02×	| 0.46	| Melhor compressão, perde metade dos fatos | 
| Hierárquico	| 1.40×	| 0.38	| Pior que baseline — "telefone sem fio"    | 
| Map-Reduce	| 1.28×	| 0.38	| Mesmo problema em conversa curta  | 
| Fact-preserving	| 1.42×	| 0.69	| ✅ Melhor cobertura   | 

**Adaptativo (com janelas calibradas 2000/800/450/300):**

🪟 janela= 2000  uso=0.16  → none                    tokens=317  
🪟 janela=  800  uso=0.40  → slide                   tokens=170  
🪟 janela=  450  uso=0.70  → single_summary          tokens=179  
🪟 janela=  300  uso=1.06  → hierarchical_facts      tokens=242  

**Armadilhas:**

1. **Janela × uso** — o teste adaptativo precisa de janelas calibradas ao
tamanho da conversa. Se a menor janela é > 3× tokens da conversa, só cai
em none — o notebook não exercita as outras faixas.

2. **Hierárquico perde fatos em conversas curtas** — cada passada de resumo
descarta detalhe. Prefira hierárquico só quando a conversa excede a janela
de verdade.

3. **PersistentMemoryStore não persiste entre kernels** — o 04 espera
que 03 tenha rodado no mesmo kernel, senão cai em fallback simplificado.

---

## 6. ERROS COMUNS / ARMADILHAS

1. **PII em meta** — só o campo texto é cifrado pelo `EncryptedMixin`.

2. **Backup rotativo "`apaga`"** — política esperada, não é bug.

3. **`Sliding window` "não esquece"** — bot repete fato nas próprias respostas;
ajustar system para não repetir dados do usuário.

4. **Adaptativo sempre none** — janelas mal calibradas ao tamanho da conversa.

5. **Hierárquico pior que baseline** — cada passada perde detalhe; usar só
quando a conversa excede a janela real.

6. **`<ds_safety>` vazando** — camada de moderação do backend DeepSeek;
já tratado em `shared/llm_factory.py`.

7. **`schema_version` esquecido** — todo arquivo novo deve declarar
`_schema_version` no momento de criação.

8. **Chave Fernet versionada** — `.mem_key` e `.env` nunca vão pro Git.

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `03_Workflows`:

* Workflows com histórico precisam de memória persistente (`PersistentMemoryStore`).

→ `05_Orchestration`:

* Estado compartilhado entre nós de workflow; TTL por etapa; retry com estado.

→ `06_Guardrails`:

* Histórico auditável para validar outputs; filtro de PII antes de persistir.

→ `07_Evaluation_e_Observability`:

* Métricas de cobertura de fatos viram `LLM-as-judge` contínuo.

→ `EAI_09_Agentes_e_MCP`:

* Memória de agentes (`multi-turn`, `long-running`) sobre `PersistentMemoryStore`.

→ `EAI_10/LLMOps`:

* Cache semântico, versionamento de prompts.

→ `EAI_10/AgentOps`:

* Memória em produção, TTL, políticas de esquecimento.

---

## 9. FAQ

**Q: O que é memória conversacional?**
A: Estratégia de decidir o que enviar ao LLM a cada turno, já que LLMs são stateless.

**Q: Qual a diferença entre Buffer e Sliding Window?**
A: Buffer guarda tudo (fidelidade máxima, custo máximo). Sliding guarda as últimas N trocas (barato, esquece fatos antigos).

**Q: Quando usar Hybrid?**
A: Sempre que o agente precisa lembrar de fatos antigos (nome, preferências) e também do contexto imediato. É o padrão de produção.

**Q: O que é memória episódica?**
A: Guarda eventos com `timestamp` ("o usuário migrou X em 30/10"). Base para o agente dizer "você já fez isso antes".

**Q: O que é memória semântica?**
A: Guarda fatos consolidados ("o usuário estuda IA"). Extraídos via LLM a partir das conversas.

**Q: O que é memória procedural?**
A: Guarda procedimentos ("`para migrar notebook: passo 1, 2, 3`"). São as "`skills`" do agente.

**Q: Como o schema_version evita quebra?**
A: Todo arquivo `carrega _schema_version`. Na leitura, um pipeline de migrações converte dados antigos para o formato atual — sem `if` espalhado pelo código.

**Q: Por que usar SQLite em vez de JSON?**
A: Quando há filtros frequentes, ordenação ou volume > ~1000 itens. JSON é melhor para prototipagem e versionamento humano.

**Q: Como funciona a criptografia com Fernet?**
A: `Fernet(key).encrypt(texto)` retorna bytes base64. A chave é carregada de `MEM_KEY` (`.env`) ou gerada em `data/state_memory/.mem_key` com chmod 600.

**Q: PII em meta está protegida?**
A: Não. O `EncryptedMixin` cifra apenas o campo texto. Nunca ponha dados sensíveis em meta.

**Q: O que é TTL?**
A: "`Time-to-live`". Cada item declara `expira_em`. `purge_expired()` remove os vencidos — mantém a memória enxuta.

**Q: O que é compactação?**
A: Quando N eventos > limiar, o LLM sumariza os antigos em uma frase e os substitui. Preserva o "espírito" sem crescer infinito.

**Q: Como funciona o backup rotativo?**
A: Cada chamada cria um .zip datado (`memoria_YYYYMMDD_HHMMSS.zip`). A política `manter=N` apaga os mais antigos — o primeiro backup é apagado na N+1ª chamada. Não é bug.

**Q: O que é fact-preserving compression?**
A: Antes de resumir, o LLM extrai JSON estruturado (identidade, decisões, pendências, preferências). O JSON é o contrato: se um fato crítico não aparece, a compressão falhou.

**Q: Por que fact-preserving teve cobertura de 0.69 vs 0.46 do resumo único?**
A: Porque o JSON força o modelo a olhar para os fatos categorizados. O resumo único perde ~50% dos detalhes por "telefone sem fio".

**Q: Por que hierárquico foi pior que baseline em conversa curta?**
A: Cada passada de resumo descarta detalhe. Em conversa curta (que caberia de uma vez), o hierárquico só acumula perdas sem ganhar compressão.

**Q: O que é compressão adaptativa?**
A: Escolhe a estratégia com base em uso = `tokens_conversa / janela_tokens`:
<30% nada, <60% slide, <80% summary, >80% hierárquico+factos.

**Q: Como avaliar uma compressão?**
A: Além da taxa (`tokens_antes/tokens_depois`), meça cobertura de fatos (`fatos_preservados/fatos_originais`). Taxa alta com cobertura baixa é inútil.

**Q: O que é o PersistentMemoryStore?**
A: Fachada única que junta backend (`JSON/SQLite`) + criptografia + TTL + backup. É a API que você usa no dia a dia.

**Q: Por que o `<ds_safety>` aparecia nas respostas?**
A: Camada de moderação do backend DeepSeek injeta um payload em chinês no meio do texto. Já tratado em `shared/llm_factory.py` (`_strip_safety`).

**Q: Como o MemoryHub decide o que injetar no prompt?**
A: Regras fixas por ora: sempre semântica (fatos), episódica `recente/relevante`, procedural se a pergunta contém "`como/passos/tutorial`". Para retrieval agêntico, ver exercícios.

**Q: Como o módulo cobre LGPD?**
A: PII cifrada em repouso; TTL por tipo; `delete_user()` é exercício (direito ao esquecimento).

**Q: Como usar memória em produção?**
A: `PersistentMemoryStore(backend="sqlite", encrypt=True, default_ttl_days=90)` + `rotina noturna de purge` + `backup diário`. Chave via KMS, nunca `.env` em servidor `multi-tenant`.

---

## 10. TAGS DE BUSCA

`#state #memory #memoria #buffer #sliding-window #summary-memory #hybrid-memory`
`#working-memory #episodic-memory #semantic-memory #procedural-memory #memory-hub`
`#schema-version #persistencia #sqlite #json-store #fernet #criptografia`
`#ttl #compactacao #backup-rotativo #persistent-memory-store`
`#compressao #map-reduce #hierarquico #fact-preserving #adaptativo`
`#cobertura-de-fatos #pii #lgpd #retencao #esquecimento`
`#eai-08 #04-state-memory #submodulo-state-memory`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Submódulo:** `04_State_e_Memory`
**Última atualização:** `Outubro 2026`

---
