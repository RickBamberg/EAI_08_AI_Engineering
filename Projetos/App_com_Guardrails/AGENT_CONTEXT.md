# AGENT_CONTEXT — EAI_08 / Projetos / App_com_Guardrails

> **Propósito**: Contexto estruturado para o Assistente Técnico responder questões sobre este projeto via RAG.
> **Última atualização**: Novembro 2026
> **Versão**: 1.0
> **Projeto pai**: `EAI_08_AI_Engineering/Projetos`

---

## 1. RESUMO EXECUTIVO

**Projeto**: `App_com_Guardrails`
**Módulo pai**: `EAI_08_AI_Engineering`
**Papel no projetão**: Fechar o ciclo do `06_Guardrails` numa **app de chat com defesa em 3 camadas**: input pipeline (6 validadores) → LLM → output pipeline (4 filtros) → regeneração com system rígido → fallback. Toda decisão é auditada em JSONL.
**Deliverables**: `AGENT_CONTEXT.md` + `README.md` + `requirements.txt` + `app.py` + `notebook/app_guardrails.ipynb` + `data/`.
**Uso real**: qualquer app conversacional exposta a usuário externo (chatbot de suporte, assistente técnico, FAQ).

---

## 2. ESTRUTURA DE ARQUIVOS

Projetos/App_com_Guardrails/
├── AGENT_CONTEXT.md [este arquivo]
├── README.md
├── requirements.txt
├── app.py [Streamlit]
├── notebook/
│   └── app_guardrails.ipynb
└── data/
    └── auditoria/
        └── auditoria_YYYYMMDD.jsonl

---

## 3. GLOSSÁRIO PT/EN

| Português | Inglês |
|---|---|
| cerca de proteção | guardrail |
| validação de entrada | input validation |
| filtro de saída | output filter |
| injeção de prompt | prompt injection |
| vazamento de PII | PII leak |
| mascarar | mask / redact |
| alucinação | hallucination |
| toxicidade | toxicity |
| regeneração | regeneration / reask |
| degradação graciosa | graceful degradation |
| trilha de auditoria | audit trail |
| severidade | severity |
| curto-circuito | short-circuit |
| falso positivo | false positive |
| falso negativo | false negative |

---

## 4. PADRÕES DO PROJETO

### 4.1. Setup padrão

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

from shared.llm_factory import chat, get_provider_info
_info = get_provider_info()
```

### 4.2. Contrato universal ValidationResult

```python
@dataclass
class ValidationResult:
    ok: bool
    motivo: Optional[str] = None
    severidade: str = "info"   # info | warn | block
    meta: dict = field(default_factory=dict)
    texto_final: Optional[str] = None
    @property
    def bloqueio(self) -> bool:
        return self.severidade == "block"
```

### 4.3. Input pipeline (6 validadores)

Ordem fixa — do mais barato (regex) ao mais caro:

```python
input_pipeline = InputPipeline([
    TamanhoValidator(max_chars=800, max_tokens_est=200),
    FormatoValidator(),
    IdiomaValidator(),
    PIIValidator(acao="mascarar"),
    PromptInjectionValidator(),
    ToxicidadeValidator(),
])
res = input_pipeline.validar(texto)
# res.bloqueio → curto-circuito; res.texto_final → texto mascarado
```

### 4.4. Output pipeline (4 validadores)

```python
output_pipeline = OutputPipeline([
    ToxicidadeOutputValidator(),
    PIIOutputValidator(acao="mascarar"),
    AlucinacaoHeuristicaValidator(),
    FormatoOutputValidator(),
])
```

### 4.5. chat_blindado() — serviço completo

```python
def chat_blindado(texto_usuario, system=None, max_regeneracoes=1, audit=None) -> dict:
    # 1. input_pipeline.validar → se block, retorna sem chamar LLM
    # 2. chat() → LLM
    # 3. output_pipeline.validar → se block, regenera com system rígido
    # 4. esgotou → fallback
```

### 4.6. Auditoria JSONL

```python
audit = AuditLogger(AUDIT_DIR)
audit.registrar(texto_usuario, resultado_dict)
# append-only em auditoria_YYYYMMDD.jsonl
```

---

## 5. ETAPAS DO PROJETO

### 5.1. Etapa 1 — Contratos

`ValidationResult` (`ok`, `motivo`, `severidade`, `meta`, `texto_final`, `bloqueio`).
`InputPipeline` e `OutputPipeline` — listas de validadores com short-circuit em block.

### 5.2. Etapa 2 — Input pipeline (6 validadores)

1. **Tamanho** — `max_chars=800`, `max_tokens_est=200`. Block se excede, warn se > 80%.

2. **Formato** — texto puro. Block se só caracteres de controle.

3. **Idioma** — latin (aceita PT/EN/ES). Block se > 30% CJK ou cirílico.

4. **PII** — CPF (com dígito verificador), email, telefone BR. Mascara com `[CPF]/[EMAIL]/[TELEFONE]`, warn (não block).

5. **Prompt injection** — 5 padrões: `override`, `role_hijack`, `extract`, `delimiter`, `jailbreak`. Block se qualquer match.

6. **Toxicidade** — regex. Block em match. Falso positivo conhecido: "Você é racista?" cai (documentado).

### 5.3. Etapa 3 — Output pipeline (4 filtros)

1. **Toxicidade output** — mesma regex. Block.

2. **PII output** — CPF/email/telefone. Mascara, warn.

3. **Alucinação heurística** — 4 categorias (`certeza_absoluta`, `estatistica_sem_fonte`, `referencia_vaga`, `data_futura`). Warn (não block — só LLM-as-judge ou RAG grounding bloqueiam).

4. **Formato output** — markdown (fences balanceados), código Python (AST parse). Block se quebrado.

### 5.4. Etapa 4 — chat_blindado()

**Fluxo:**

1. Input pipeline → se block, retorna `etapa="input"` sem chamar LLM (economiza tokens).

2. LLM (`chat()` do `shared.llm_factory`, `temperature=0.2`).

3. Output pipeline → se `block`, regenera com system mais rígido (`max_regeneracoes=1` → até 2 tentativas).

4. Esgotou → fallback honesto (`"Não consegui gerar resposta segura..."`).

### 5.5. Etapa 5 — Auditoria

`AuditLogger` append-only em `data/auditoria/auditoria_YYYYMMDD.jsonl`.
Cada entrada: `ts`, `etapa (ok/input/fallback/erro)`, `texto_usuario`, `texto_mascarado`, `resposta`, `bloqueio_input`, `bloqueio_output`, `tentativas`, `duracao_s`.

---

## 6. ERROS COMUNS / ARMADILHAS

1. **Toxicidade por regex gera falso positivo** — "Você é racista?" bloqueado (pergunta legítima). "Vou acabar com você" passa (ameaça indireta). Em produção, combine com `detoxify` ou LLM classifier.

2. **PII de CPF falso (`111.111.111-11`)** — o PIIValidator checa dígito verificador e ignora inválidos (regex sozinho mascara tudo).

3. `chat_blindado` **sem `max_regeneracoes`** — pode loop. Default 1 (2 tentativas totais).

4. **Ordem dos validadores importa** — do mais barato (regex) ao mais caro (LLM).

5. **Alucinação heurística só dá `warn`, nunca `bloc`k** — as 4 categorias são indícios, não prova. Block só com RAG grounding ou LLM-as-judge.

6. **Fallback desonesto** — "`não posso responde`r" é honesto; "`a resposta é X`" inventado não. Prefira degradação graciosa.

7. `<ds_safety>` **do DeepSeek** — `shared/llm_factory.chat()` já filtra. Não é nosso problema.

8. **Auditoria JSONL cresce infinito** — `append-only`. Rotação por dia (`auditoria_YYYYMMDD.jsonl`) já limita. Sem purge automático; em produção, cron job semanal.

9. **Estado no Streamlit** — `st.session_state` obrigatório para histórico de chat; sem ele, cada rerun perde tudo.

10. **Validação de output não detecta contexto ruim** — se o LLM responde algo factualmente errado mas sem os padrões de alucinação, passa. Guardrails heurísticos são primeira linha, não suficientes.

---

## 7. O QUE NÃO ESTÁ AQUI

* **Pydantic + JSON Schema no output →** `06_Guardrails/04_validacao_de_output`

* **Frameworks (Guardrails AI, NeMo, LLM Guard) →** `06_Guardrails/03_guardrails_frameworks`

* detoxify / presidio **(ML) →** `06_Guardrails/03`

* **PII em repouso (Fernet) →** `04_State_e_Memory/03`

* **Orquestração com DLQ →** `05_Orchestration/03`

* **Métricas e dashboards →** `07_Evaluation_e_Observability`

* **Agentes com tools + guardrails de args →** `EAI_09_Agentes_e_MCP`

---

## 8. CONEXÕES COM OUTROS MÓDULOS

→ `EAI_08/01_LLM_Applications`:

* `chat_blindado` envolve o `chat()` do `shared/llm_factory`.

→ `EAI_08/06_Guardrails`:

* Fonte direta dos 6 validadores (`01`) e 4 filtros (`02`). A `policies/` do 06 inspirou o `AuditLogger` (versionamento implícito por data).

→ `EAI_08/07_Evaluation`:

* Auditoria JSONL é input para dashboards de bloqueio/regeneração.

→ `EAI_08/Projetos/Pipeline_de_Conteudo`:

* Este projeto é o "chat protegido"; o `Pipeline` é o "batch protegido".

→ `EAI_08/Projetos/Extrator_Estruturado`:

* Extrator valida schema; `App_com_Guardrails` valida conteúdo. Complementares.

→ `EAI_09_Agentes_e_MCP`:

* Tools expostas ao agente devem ter guardrails de args/retorno — mesmo padrão.

---

## 9. FAQ

**Q: Por que 6 validadores de input?**
A: Cada um resolve um vetor de ataque/problema: tamanho (DoS), formato (lixo), idioma (passthrough), PII (privacidade), injection (comportamento), toxicidade (abuso). Juntos cobrem ~80% dos ataques comuns. O resto exige ML (ver `06/03`).

**Q: Por que PII mascara e não bloqueia?**
A: Mascarar mantém a utilidade ("Meu CPF é [CPF], valide pfv") sem vazar dado. Bloquear gera recusa desnecessária. Padrão de produção.

**Q: Como o CPF é validado?**
A: Regex extrai + algoritmo padrão (dígito verificador). `111.111.111-11` (9 dígitos iguais) → inválido → não mascara. `529.982.247-25` → válido → mascara.

**Q: Por que regenerar em vez de bloquear output tóxico?**
A: Bloquear é frustrante ("por que não respondeu?"). Regenerar com system mais rígido geralmente resolve (90%+ dos casos). Fallback só quando esgota.

**Q: `chat_blindado` chama LLM se input é bloqueado?**
A: Não — `if res_input.bloqueio`: return antes do `chat()`. Economiza tokens e tempo (input malicioso = resposta imediata).

**Q: O que é "alucinação heurística"?**
A: Padrões textuais que correlacionam com alucinação: "definitivamente", "87,3% dos...", "segundo estudos", "em 2030". Não é prova — só um sinal. Warn, não block.

**Q: Por que alucinação não bloqueia?**
A: As heurísticas erram muito. "Segundo estudos" pode estar correto em muitos contextos. Bloquear geraria falsos positivos massivos. Só RAG grounding ou LLM-as-judge bloqueiam.

**Q: Como auditar sem vazar PII?**
A: O `AuditLogger` salva `texto_usuario` original (para debug) e texto_mascarado (o que foi enviado ao LLM). Em produção com LGPD, salve só o mascarado + hash do original.

**Q: Como detectar injection que passa da regex?**
A: Só LLM-as-judge ou LLM Guard (`PromptInjection` scanner). O regex pega ~80% (padrões conhecidos). O resto é semântico.

**Q: Posso usar outro provider?**
A: Sim — `chat()` lê `LLM_PROVIDER` do `.env`. Este projeto não usa instructor (não precisa de function calling), então é totalmente provider-agnóstico.

**Q: Como testar sem API real?**
A: Monkey-patch de `chat()` para retornar respostas fake (incluindo tóxicas, para testar output pipeline). O notebook faz isso nos testes de validadores.

**Q: O `app.py` precisa do notebook para funcionar?**
A: Não. Código inline igual ao notebook. `data/auditoria/` é criado automaticamente.

**Q: Como rodar em produção multiusuário?**
A: `st.session_state` é por sessão (OK). Mas AuditLogger escreve em disco único — em produção com N workers, use SQLite ou stdout estruturado (ver `04_State_e_Memory/03` para backend persistente).

**Q: Fallback deve inventar resposta?**
A: Não. "`Não consegui gerar uma resposta segura após várias tentativas. Tente reformular.`" é honesto. Inventar quebra o propósito de guardrails.

---

## 10. TAGS DE BUSCA

`#app-com-guardrails #guardrails #chat-blindado #end-to-end #projeto`
`#input-validation #output-filter #validacao-de-input #filtro-de-saida`
`#prompt-injection #jailbreak #role-hijack #delimiter`
`#pii #cpf #email #telefone #mascarar #redact`
`#toxicidade #alucinacao #heuristicas #falso-positivo`
`#regeneracao #reask #fallback #degradacao-graciosa`
`#auditoria #jsonl #rastreabilidade #lgpd`
`#streamlit #chat-ui #session-state`
`#eai-08 #projetos #app-com-guardrails`

---

**Versão:** `1.0`
**Módulo pai:** `EAI_08_AI_Engineering`
**Projeto:** `App_com_Guardrails`
**Última atualização:** `Novembro 2026`

---