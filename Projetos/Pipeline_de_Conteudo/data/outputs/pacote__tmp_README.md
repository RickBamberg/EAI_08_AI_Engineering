# Extrator Estruturado: extração de dados com Pydantic e fallback em duas camadas
*Gerado em 2026-11-18 08:33 • Fonte: `_tmp_README.md`*

**Tópico:** Extração estruturada de dados com LLM  
**Sentimento:** neutro  
**Tags:** extração estruturada, pydantic, instructor, json_repair, streamlit, deepseek, fallback, llm

**QA:** 3.0/3 — fidelidade=3, clareza=3, coesao=3

---

## Resumo

- O projeto "Extrator Estruturado" recebe texto livre (currículo, contrato, nota fiscal ou qualquer domínio) e retorna um objeto Pydantic validado, usando pipeline de duas camadas de extração (instructor → fallback com JSON mode + json_repair) e saída JSON com metadados de rastreabilidade (`_meta`: fonte, tentativas, duração).
- O setup envolve instalar dependências, configurar `DEEPSEEK_API_KEY` via `.env`, rodar o notebook (que cria arquivos de exemplo) e então subir a app Streamlit, que oferece seleção de schema (3 predefinidos + custom), upload/colagem de texto, exibição do JSON validado com métricas e download do resultado.
- Os padrões herdados incluem `bs.setup()` + `load_dotenv`, `shared.llm_factory.chat()`, `instructor.from_provider("deepseek/deepseek-chat")`, `json_repair` antes de `json.loads`, validação Pydantic v2 e `st.session_state`; entre as armadilhas conhecidas estão falhas do instructor em schemas grandes, coerção automática do Pydantic, PDFs escaneados sem OCR e uso de `eval` para custom schema apenas em ambiente local.


## Post

# Extração Estruturada de Dados com LLM

Pedir para um LLM "extrair os dados deste contrato" e receber um parágrafo em texto livre é fácil. O problema começa quando esse texto precisa virar uma linha no banco de dados. Neste post, mostro por que a extração estruturada é um problema diferente de geração de texto — e como montar uma pipeline que aguenta produção.

## 1. O problema: por que LLMs "puros" não bastam

Respostas em texto livre são frágeis para consumo programático. O modelo pode responder em markdown, em prosa, com campos a mais, com campos faltando, ou com `"valor": "R$ 1.200,00"` em um campo que deveria ser `float`. Cada variação quebra o parser.

Casos reais — notas fiscais, currículos, contratos, laudos, e-mails — têm algo em comum: o destino final é sempre uma estrutura com tipos e campos bem definidos. É aí que JSON e schema entram. O schema não é burocracia: é o contrato entre o LLM e o resto do sistema.

Os erros mais comuns quando se ignora isso:

- **Alucinação de campos**: o modelo inventa um CNPJ plausível quando o documento não tem.
- **Valores fora de domínio**: `status: "aprovado com ressalvas"` quando o enum só aceita `aprovado | rejeitado`.
- **Tipos incorretos**: datas em formatos variados, números como string, listas como string única.

## 2. Fundamentos: como forçar estrutura

Existem três níveis de controle, do mais fraco ao mais forte:

**Prompt-only.** Instruções claras + few-shot + schema descrito no prompt. Funciona, mas depende da obediência do modelo. Sempre precisa de parsing defensivo.

**Function calling / JSON mode.** OpenAI, Anthropic e Gemini expõem modos que restringem a saída a JSON válido. É o salto de qualidade mais barato: o modelo ainda pode errar o *conteúdo*, mas raramente o *formato*.

**Constrained decoding / Structured Outputs.** A decodificação é restrita à gramática do schema — o modelo fisicamente não consegue emitir um campo inválido. É o mais robusto, mas nem todo provedor oferece.

Na prática, a combinação que uso é: **`instructor`** (que embrulha function calling + validação Pydantic + retry automático) como camada primária, e **JSON mode + `json_repair` + Pydantic** como fallback. O `instructor` falha em schemas muito grandes; o fallback é menos robusto, mas salva o caso.

Detalhe importante: Pydantic v2 **coerge** `"27"` para `27` por padrão. Se você precisa de rigor, use `strict=True` — caso contrário, um erro de tipo passa silenciosamente.

## 3. Arquitetura de uma pipeline confiável

O fluxo que funciona em produção tem cinco estágios:

```
ingestão → pré-processamento → extração → validação → persistência
```

**Ingestão e pré-processamento.** Ler `.txt`/`.md`/`.pdf`, limpar, normalizar. PDF escaneado exige OCR — não tente resolver isso no prompt.

**Extração em camadas.** Primária com schema garantido; fallback com JSON mode + repair; erro explícito se ambos falharem. Cada tentativa é registrada.

**Validação em camadas.** Schema (Pydantic) → regras de negócio (datas coerentes, somas batendo) → verificação cruzada quando possível.

**Tratamento de falhas.** Retries com o mesmo modelo, fallback para um modelo maior, e human-in-the-loop para casos de baixa confiança.

**Observabilidade.** Logar prompt, resposta bruta, tentativas e duração. Sem isso, você não sabe se a acurácia caiu por mudança no modelo ou nos documentos.

Para documentos longos, chunking é obrigatório — mas cuidado: extrair por chunk e concatenar gera duplicatas e perde relações entre seções. Prefira extrair por seção com schema parcial e consolidar depois.

## 4. Boas práticas, avaliação e armadilhas

**Avaliação por campo.** Acurácia global esconde problemas. Meça precision, recall e exact match **por campo**. Um extrator com 95% de acurácia pode estar errando 100% dos CNPJs.

**Golden set.** Construa um conjunto de documentos reais com extração manual revisada. Rode a cada mudança de prompt, schema ou modelo. Sem isso, você está voando às cegas.

**Custo vs. qualidade.** Modelos menores + caching + batch processing resolvem a maioria dos casos. Reserve o modelo grande para o fallback.

**Privacidade.** Dados sensíveis (LGPD) exigem decisão consciente sobre qual provedor recebe o quê. Considere modelos locais para domínios regulados.

**Armadilhas comuns:**

- Schemas ambíguos — `endereco: str` vs. objeto estruturado.
- Campos opcionais mal definidos — o modelo preenche com `null` ou inventa.
- Drift de formato — o fornecedor muda o layout do PDF e a pipeline silenciosamente degrada.
- `eval` para schema custom — aceitável em notebook, **jamais** em produção multiusuário.

**Checklist para produção:**

- [ ] Schema versionado e validado com Pydantic
- [ ] Camada primária + fallback + erro explícito
- [ ] Golden set com métricas por campo
- [ ] Logging de prompt, resposta e tentativas
- [ ] Métricas de custo e latência por extração
- [ ] Fluxo de revisão humana para baixa confiança
- [ ] Política de retenção e privacidade documentada

Extração estruturada com LLM não é sobre "pedir bonitinho". É sobre tratar o modelo como um componente não-determinístico em um sistema que precisa ser determinístico na saída. Schema, validação e observabilidade não são extras — são o produto.


## Snippets

### Twitter
LLMs não precisam "entender" o documento inteiro pra extrair dados: dar um schema explícito (JSON com campos e tipos) reduz alucinação mais do que qualquer prompt elaborado. Contrato claro > instrução criativa.

### Linkedin
**Insight central:** LLMs falham em extração estruturada não por limitação de raciocínio, mas por falta de *schema explícito* — e a solução é tratar o prompt como contrato de dados, não como instrução em linguagem natural.

---

Todo mundo reclama que LLM "alucina" ao extrair dados de PDFs, e-mails, contratos.

O problema quase nunca é o modelo. É o prompt.

Quando você pede "extraia as informações relevantes deste documento", está delegando ao modelo a decisão sobre *o que* é relevante e *como* estruturar. Cada execução vira uma interpretação diferente.

A virada é tratar o prompt como um schema formal:

→ Defina os campos, tipos e formatos esperados antes de qualquer coisa
→ Use JSON Schema ou Pydantic como contrato, não como sugestão
→ Marque explicitamente o que fazer quando um campo não existir (null ≠ string vazia ≠ campo ausente)
→ Valide a saída programaticamente e reenvie o erro ao modelo — ele corrige bem quando recebe feedback estruturado

O ganho não é "menos alucinação". É *determinismo contratual*: a saída passa a ser verificável por código, não por confiança.

Na prática, isso muda o pipeline de "extração com IA" para "ETL com um parser probabilístico no meio" — e aí você consegue medir, versionar e testar como qualquer outro componente de dados.

Se sua extração a

### Instagram
**Insight central:** LLMs não são confiáveis como *extratores* quando você pede texto livre — mas são excelentes quando você força a saída a um schema (JSON/Pydantic) e valida o resultado.

---

📌 **Extração estruturada com LLM: o schema é o contrato**

Pedir "me diga o nome, o valor e a data desse contrato" funciona… até não funcionar. O modelo inventa um campo, esquece outro, devolve a data em formato diferente a cada execução. Em produção, isso quebra o pipeline.

A virada é simples e muda tudo: **em vez de pedir texto, você define um schema e obriga o modelo a preenchê-lo.**

Com isso, três coisas acontecem:

1️⃣ **A saída deixa de ser "texto plausível" e passa a ser dado verificável.** Se o schema exige `valor: float` e `data: date`, o modelo não tem para onde fugir — ou preenche, ou falha explicitamente.

2️⃣ **A validação vira parte do fluxo, não uma surpresa depois.** Você valida o JSON contra o schema antes de usar. Se não bate, você sabe na hora — e pode reprocessar, pedir correção ou marcar para revisão humana.

3️⃣ **O erro fica visível e rastreável.** Um campo faltando é um evento detectável, não um parágrafo bonito que esconde a falha.

O ponto que muita gente ignora: **o schema não é burocracia, é o que transforma o LLM de "gerador de texto" em "componente de software".** Sem ele, você tem um assistente criativo. Com ele, você tem uma função com entrada e saída previsíveis — e isso é o que permite colocar o modelo num pipeline de verdade.

A lição prática: antes de escrever o prompt, escreva o schema. Ele é o contrato entre o modelo e o resto do seu sistema.

💬 Você já teve saída de LLM quebrando um pipeline em produção? Conta aqui.

## Entidades
EAI_08_AI_Engineering, Extrator_Estruturado, instructor, json_repair, Pydantic, Streamlit, DeepSeek, Jupyter Notebook, Curriculo, Contrato, NotaFiscal, ItemNotaFiscal
