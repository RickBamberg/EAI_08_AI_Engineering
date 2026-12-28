"""
app.py — Pipeline de Conteúdo (Streamlit)

Interface web para o pipeline de `notebook/pipeline.ipynb`.
Mesmo código, organizado por seções.

Uso:
    streamlit run app.py
"""
import sys
import re
import json
import concurrent.futures
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import List, Literal, Optional

# ---------------------------------------------------------------------
# Bootstrap (igual aos notebooks)
# ---------------------------------------------------------------------
_p = Path(__file__).resolve().parent
while _p != _p.parent and not (_p / "shared").is_dir():
    _p = _p.parent
sys.path.insert(0, str(_p))

import shared.bootstrap as bs
bs.setup()

from dotenv import load_dotenv
load_dotenv(bs.get_project_root() / ".env")

import streamlit as st
import instructor
import json_repair
from pydantic import BaseModel, Field
from shared.llm_factory import chat, get_provider_info

# ---------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------
PROJ_DIR = Path(__file__).resolve().parent
INPUT_DIR = PROJ_DIR / "data" / "inputs"
OUTPUT_DIR = PROJ_DIR / "data" / "outputs"
INPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

QA_THRESHOLD = 2.0
SNIPPET_LIMITS = {"twitter": 280, "linkedin": 1300, "instagram": 2200}

st.set_page_config(
    page_title="Pipeline de Conteúdo",
    page_icon="📝",
    layout="wide",
)

# ---------------------------------------------------------------------
# Etapa 1 — Ingestão
# ---------------------------------------------------------------------
@dataclass
class Documento:
    texto: str
    fonte: str
    n_chars: int
    n_tokens_est: int
    n_paragrafos: int


def carregar_documento(caminho: Path) -> Documento:
    bruto = caminho.read_text(encoding="utf-8")
    limpo = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", bruto)
    limpo = re.sub(r"[ \t]+", " ", limpo)
    limpo = re.sub(r"\n{3,}", "\n\n", limpo).strip()
    paragrafos = [p for p in limpo.split("\n\n") if p.strip()]
    return Documento(
        texto=limpo,
        fonte=caminho.name,
        n_chars=len(limpo),
        n_tokens_est=len(limpo) // 4,
        n_paragrafos=len(paragrafos),
    )


# ---------------------------------------------------------------------
# Etapa 2 — Extração estruturada
# ---------------------------------------------------------------------
class Metadados(BaseModel):
    titulo: str = Field(min_length=5, max_length=120, description="Título chamativo")
    topico: str = Field(min_length=3, max_length=60, description="Tópico principal")
    resumo_curto: str = Field(min_length=40, max_length=400, description="Resumo de 1-2 frases")
    tags: List[str] = Field(min_length=3, max_length=8, description="Tags SEO")
    entidades: List[str] = Field(default_factory=list, description="Pessoas, orgs, produtos citados")
    sentimento: Literal["positivo", "neutro", "negativo"] = "neutro"


_client = instructor.from_provider(
    "deepseek/deepseek-chat",
    base_url="https://api.deepseek.com",
)


def extrair_metadados(doc: Documento) -> Metadados:
    system = (
        "Você extrai metadados estruturados de documentos. "
        "Nunca invente fatos. Se uma entidade não é citada, não inclua."
    )
    user = f"Extraia metadados do seguinte documento:\n\n{doc.texto[:6000]}"
    return _client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_model=Metadados,
        max_retries=2,
        temperature=0.0,
    )


# ---------------------------------------------------------------------
# Etapa 3 — Transformações
# ---------------------------------------------------------------------
def gerar_resumo(doc: Documento, meta: Metadados) -> str:
    angulo = chat(
        f"Em 1 frase, qual é o ângulo central deste texto?\n\n{doc.texto[:3000]}",
        system="Você identifica o ângulo de textos técnicos.",
        temperature=0.2,
    )
    resumo = chat(
        f"Resuma o texto abaixo em 3 bullets objetivos.\n\n"
        f"Ângulo central: {angulo}\n\nTexto:\n{doc.texto[:4000]}",
        system="Você escreve resumos técnicos concisos.",
        temperature=0.2,
    )
    return resumo.strip()


def gerar_post(doc: Documento, meta: Metadados) -> str:
    outline = chat(
        f"Crie um outline de 4 seções para um blog post sobre: {meta.topico}",
        system="Você é editor de blog técnico.",
        temperature=0.3,
    )
    post = chat(
        f'Escreva um blog post (500-700 palavras) sobre "{meta.topico}".\n\n'
        f"Outline:\n{outline}\n\nBase de conteúdo:\n{doc.texto[:4000]}",
        system="Você escreve posts técnicos claros, sem exageros.",
        temperature=0.4,
    )
    return post.strip()


def gerar_snippet(canal: str, doc: Documento, meta: Metadados) -> str:
    limite = SNIPPET_LIMITS[canal]
    return chat(
        f'Crie um post de {canal} (máx {limite} chars) sobre "{meta.topico}". '
        f"Não use hashtags genéricas. Foque em 1 insight do texto.",
        system=f"Você escreve posts para {canal}.",
        temperature=0.5,
    ).strip()[:limite]


def gerar_snippets(doc: Documento, meta: Metadados) -> dict:
    canais = list(SNIPPET_LIMITS.keys())
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(canais)) as executor:
        futures = {executor.submit(gerar_snippet, c, doc, meta): c for c in canais}
        out = {}
        for f in concurrent.futures.as_completed(futures):
            out[futures[f]] = f.result()
    return out


# ---------------------------------------------------------------------
# Etapa 4 — QA Gate
# ---------------------------------------------------------------------
def qa_judge(doc: Documento, meta: Metadados, resumo: str, post: str) -> dict:
    prompt = (
        "Avalie o pacote de conteúdo abaixo nos critérios (0-3):\n"
        "- fidelidade: o resumo/post reflete o original?\n"
        "- clareza: é fácil de entender?\n"
        "- coesao: as partes se conectam?\n"
        f"\nORIGINAL (trecho):\n{doc.texto[:2000]}\n"
        f"\nMETADADOS:\n{meta.model_dump_json()}\n"
        f"\nRESUMO:\n{resumo}\n"
        f"\nPOST (trecho):\n{post[:1500]}\n"
        "\nRetorne JSON com 'criterios': {fidelidade, clareza, coesao}."
    )
    raw = chat(
        prompt,
        system="Você é um avaliador rigoroso. Retorne JSON válido.",
        temperature=0.0,
    )
    dados = json_repair.repair_json(raw, return_objects=True)
    if not isinstance(dados, dict):
        return {}
    return dados.get("criterios", {}) or {}


def calcular_nota(criterios: dict) -> float:
    f = criterios.get("fidelidade", 0)
    c = criterios.get("clareza", 0)
    k = criterios.get("coesao", 0)
    weighted = f * 0.5 + c * 0.3 + k * 0.2
    if f <= 1:
        return round(min(weighted, 1.0), 2)
    if f == 2:
        return round(min(weighted, 2.2), 2)
    return round(weighted, 2)


# ---------------------------------------------------------------------
# Etapa 5 — Publicação
# ---------------------------------------------------------------------
def montar_pacote(doc, meta, resumo, post, snippets, criterios, nota) -> str:
    agora = datetime.now().strftime("%Y-%m-%d %H:%M")
    partes = [
        f"# {meta.titulo}",
        f"*Gerado em {agora} • Fonte: `{doc.fonte}`*\n",
        f"**Tópico:** {meta.topico}  ",
        f"**Sentimento:** {meta.sentimento}  ",
        f"**Tags:** {', '.join(meta.tags)}\n",
        f"**QA:** {nota}/3 — fidelidade={criterios.get('fidelidade')}, "
        f"clareza={criterios.get('clareza')}, coesao={criterios.get('coesao')}\n",
        "---\n",
        "## Resumo\n",
        resumo, "\n",
        "## Post\n",
        post, "\n",
        "## Snippets\n",
    ]
    for canal, texto in snippets.items():
        partes.append(f"### {canal.title()}\n{texto}\n")
    if meta.entidades:
        partes.append(f"## Entidades\n{', '.join(meta.entidades)}\n")
    return "\n".join(partes)


@dataclass
class PacoteConteudo:
    metadados: dict
    resumo: str
    post: str
    snippets: dict
    qa: dict
    duracao_s: float
    md: str
    json_str: str


def rodar_pipeline(caminho: Path) -> PacoteConteudo:
    t0 = perf_counter()
    doc = carregar_documento(caminho)
    meta = extrair_metadados(doc)

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        f1 = ex.submit(gerar_resumo, doc, meta)
        f2 = ex.submit(gerar_post, doc, meta)
        f3 = ex.submit(gerar_snippets, doc, meta)
        resumo, post, snippets = f1.result(), f2.result(), f3.result()

    criterios = qa_judge(doc, meta, resumo, post)
    nota = calcular_nota(criterios)

    pacote_md = montar_pacote(doc, meta, resumo, post, snippets, criterios, nota)
    pacote_json = json.dumps(
        {
            "fonte": doc.fonte,
            "metadados": meta.model_dump(),
            "resumo": resumo,
            "post": post,
            "snippets": snippets,
            "qa": {"criterios": criterios, "nota": nota},
        },
        ensure_ascii=False,
        indent=2,
    )

    stem = Path(doc.fonte).stem
    (OUTPUT_DIR / f"pacote_{stem}.md").write_text(pacote_md, encoding="utf-8")
    (OUTPUT_DIR / f"pacote_{stem}.json").write_text(pacote_json, encoding="utf-8")

    return PacoteConteudo(
        metadados=meta.model_dump(),
        resumo=resumo,
        post=post,
        snippets=snippets,
        qa={"criterios": criterios, "nota": nota},
        duracao_s=round(perf_counter() - t0, 2),
        md=pacote_md,
        json_str=pacote_json,
    )


# ---------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------
info = get_provider_info()
st.title("📝 Pipeline de Conteúdo")
st.caption(
    f"Documento bruto → pacote publicável (metadados + resumo + post + snippets + QA). "
    f"Provider: `{info['provider']}` • Modelo: `{info['model']}`"
)

# Sidebar
with st.sidebar:
    st.header("Entrada")
    modo = st.radio(
        "Origem do documento",
        ("Upload", "Arquivo em data/inputs/"),
        horizontal=False,
    )

    arquivo_bytes = None
    nome_arquivo = None

    if modo == "Upload":
        up = st.file_uploader("Envie .md ou .txt", type=["md", "txt"])
        if up is not None:
            arquivo_bytes = up.read()
            nome_arquivo = up.name
    else:
        existentes = sorted(
            [p.name for p in INPUT_DIR.glob("*.md")] +
            [p.name for p in INPUT_DIR.glob("*.txt")]
        )
        if existentes:
            nome_arquivo = st.selectbox("Arquivo", existentes)
            arquivo_bytes = (INPUT_DIR / nome_arquivo).read_bytes()
        else:
            st.warning("Nenhum arquivo em data/inputs/. Rode o notebook primeiro.")

    processar = st.button(
        "🚀 Processar",
        type="primary",
        disabled=arquivo_bytes is None,
    )

# Execução
if processar and arquivo_bytes is not None:
    tmp = INPUT_DIR / f"_tmp_{nome_arquivo}"
    tmp.write_bytes(arquivo_bytes)
    try:
        with st.spinner("Rodando pipeline… (~15s)"):
            st.session_state["pacote"] = rodar_pipeline(tmp)
        st.success(f"Pacote gerado em {st.session_state['pacote'].duracao_s}s.")

    except Exception as e:
        err = str(e).lower()
        if "402" in str(e) or "insufficient_balance" in err or "insufficient balance" in err:
            st.error(
                "💳 **Saldo insuficiente no provider LLM.** "
                "Recarregue o crédito (DeepSeek) ou troque de provider no `.env`. "
                "Ver `README.md` → seção *Trocar de provider*."
            )
        elif "401" in str(e) or "unauthorized" in err or "invalid_api_key" in err:
            st.error(
                "🔑 **API key inválida.** Confira `DEEPSEEK_API_KEY` no `.env`."
            )
        else:
            st.error(f"Erro no pipeline: {e}")
    finally:
        tmp.unlink(missing_ok=True)

# Resultado
pacote: Optional[PacoteConteudo] = st.session_state.get("pacote")

if pacote is None:
    st.info("Envie um arquivo e clique em **Processar**.")
else:
    qa = pacote.qa
    nota = qa["nota"]
    ok = nota >= QA_THRESHOLD
    badge = "✅" if ok else "⚠️"

    cols = st.columns(4)
    cols[0].metric("QA", f"{badge} {nota}/3")
    cols[1].metric("Duração", f"{pacote.duracao_s}s")
    cols[2].metric("Fidelidade", qa["criterios"].get("fidelidade", "-"))
    cols[3].metric("Clareza", qa["criterios"].get("clareza", "-"))

    tab_meta, tab_resumo, tab_post, tab_snip, tab_qa, tab_pkg = st.tabs(
        ["Metadados", "Resumo", "Post", "Snippets", "QA", "Pacote (.md)"]
    )

    with tab_meta:
        st.json(pacote.metadados)
    with tab_resumo:
        st.markdown(pacote.resumo)
    with tab_post:
        st.markdown(pacote.post)
    with tab_snip:
        for canal, texto in pacote.snippets.items():
            st.subheader(canal.title())
            st.text_area(
                label=f"snippet_{canal}",
                value=texto,
                height=140,
                label_visibility="collapsed",
            )
    with tab_qa:
        if not ok:
            st.warning(
                f"Nota {nota} abaixo do threshold ({QA_THRESHOLD}). "
                "Considere regenerar."
            )
        st.json(qa)
    with tab_pkg:
        st.code(pacote.md, language="markdown")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            "⬇️ Baixar .md",
            data=pacote.md,
            file_name=f"pacote_{Path(nome_arquivo).stem}.md",
            mime="text/markdown",
        )
    with c2:
        st.download_button(
            "⬇️ Baixar .json",
            data=pacote.json_str,
            file_name=f"pacote_{Path(nome_arquivo).stem}.json",
            mime="application/json",
        )