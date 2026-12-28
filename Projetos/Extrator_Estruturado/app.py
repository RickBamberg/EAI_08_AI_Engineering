"""
app.py — Extrator Estruturado (Streamlit)

Interface web para `notebook/extrator.ipynb`.
Recebe texto livre, aplica schema Pydantic, devolve JSON validado.
Fallback: instructor → JSON mode + json_repair.

Uso:
    streamlit run app.py
"""
import sys
import re
import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import List, Optional, Any

# ---------------------------------------------------------------------
# Bootstrap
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

st.set_page_config(
    page_title="Extrator Estruturado",
    page_icon="🔎",
    layout="wide",
)

# ---------------------------------------------------------------------
# Ingestão
# ---------------------------------------------------------------------
def carregar_texto_bytes(nome: str, dados: bytes) -> str:
    suffix = Path(nome).suffix.lower()
    if suffix == ".pdf":
        import pdfplumber
        import io
        with pdfplumber.open(io.BytesIO(dados)) as pdf:
            texto = "\n".join((p.extract_text() or "") for p in pdf.pages)
    else:
        texto = dados.decode("utf-8", errors="replace")
    texto = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", texto)
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto).strip()
    return texto


# ---------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------
class Curriculo(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: Optional[str] = None
    telefone: Optional[str] = None
    cidade: Optional[str] = None
    formacao: List[str] = Field(default_factory=list)
    experiencias: List[str] = Field(default_factory=list)
    habilidades: List[str] = Field(default_factory=list)


class Contrato(BaseModel):
    contratante: str
    cnpj_contratante: Optional[str] = None
    contratada: str
    cnpj_contratada: Optional[str] = None
    objeto: str
    valor: float = Field(ge=0)
    prazo_dias: int = Field(ge=0)
    clausulas: List[str] = Field(default_factory=list)
    data_assinatura: Optional[str] = None


class ItemNotaFiscal(BaseModel):
    descricao: str
    quantidade: int = Field(ge=1)
    valor_unitario: float = Field(ge=0)
    subtotal: float = Field(ge=0)


class NotaFiscal(BaseModel):
    numero: str
    emitente: str
    cnpj_emitente: Optional[str] = None
    destinatario: Optional[str] = None
    itens: List[ItemNotaFiscal] = Field(min_length=1)
    subtotal: float = Field(ge=0)
    icms: Optional[float] = Field(default=None, ge=0)
    total: float = Field(ge=0)
    data_emissao: Optional[str] = None


SCHEMAS = {
    "Currículo": Curriculo,
    "Contrato": Contrato,
    "Nota Fiscal": NotaFiscal,
}


# ---------------------------------------------------------------------
# Instructor (camada 1)
# ---------------------------------------------------------------------
_client = instructor.from_provider(
    "deepseek/deepseek-chat",
    base_url="https://api.deepseek.com",
)


def extrair_instructor(texto: str, schema):
    return _client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": (
                    "Você extrai dados estruturados. Nunca invente. "
                    "Se um campo não estiver no texto, use null."
                ),
            },
            {"role": "user", "content": f"Extraia os dados do texto abaixo:\n\n{texto}"},
        ],
        response_model=schema,
        max_retries=2,
        temperature=0.0,
    )


# ---------------------------------------------------------------------
# Fallback (camada 2)
# ---------------------------------------------------------------------
def extrair_fallback(texto: str, schema):
    schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False, indent=2)
    system = (
        f"Você extrai dados estruturados. Retorne JSON válido seguindo o schema:\n\n"
        f"{schema_json}\n\n"
        "Nunca invente. Se um campo não estiver no texto, use null."
    )
    raw = chat(
        f"Extraia os dados do texto abaixo:\n\n{texto}",
        system=system,
        temperature=0.0,
    )
    dados = json_repair.repair_json(raw, return_objects=True)
    if not isinstance(dados, dict):
        raise ValueError(f"JSON não parseável: {raw[:200]}")
    return schema(**dados)


# ---------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------
@dataclass
class Resultado:
    ok: bool
    dados: Optional[dict]
    fonte: str
    tentativas: int
    duracao_s: float
    erro: Optional[str] = None


def extrair(texto: str, schema) -> Resultado:
    t0 = perf_counter()
    tentativas = 0

    try:
        tentativas += 1
        obj = extrair_instructor(texto, schema)
        return Resultado(
            ok=True, dados=obj.model_dump(), fonte="instructor",
            tentativas=tentativas, duracao_s=round(perf_counter() - t0, 2),
        )
    except Exception:
        pass

    try:
        tentativas += 1
        obj = extrair_fallback(texto, schema)
        return Resultado(
            ok=True, dados=obj.model_dump(), fonte="fallback",
            tentativas=tentativas, duracao_s=round(perf_counter() - t0, 2),
        )
    except Exception as e:
        return Resultado(
            ok=False, dados=None, fonte="erro",
            tentativas=tentativas, duracao_s=round(perf_counter() - t0, 2),
            erro=str(e),
        )


def salvar(r: Resultado, schema_nome: str) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    caminho = OUTPUT_DIR / f"extracao_{schema_nome.lower().replace(' ', '_')}_{ts}.json"
    payload = {
        "_meta": {
            "schema": schema_nome,
            "fonte": r.fonte,
            "tentativas": r.tentativas,
            "duracao_s": r.duracao_s,
            "timestamp": ts,
            "ok": r.ok,
            "erro": r.erro,
        },
        "dados": r.dados,
    }
    caminho.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return caminho


# ---------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------
info = get_provider_info()
st.title("🔎 Extrator Estruturado")
st.caption(
    f"Texto livre → objeto Pydantic validado. "
    f"Provider: `{info['provider']}` • Modelo: `{info['model']}`"
)

# Sidebar
with st.sidebar:
    st.header("Schema")
    schema_nome = st.selectbox("Escolha", list(SCHEMAS.keys()))
    schema_cls = SCHEMAS[schema_nome]

    if schema_nome == "Nota Fiscal":
        st.caption("⚠️ Schema aninhado: `List[ItemNotaFiscal]`.")

    st.header("Entrada")
    modo = st.radio(
        "Origem",
        ("Colar texto", "Upload (.txt/.md/.pdf)", "Arquivo em data/inputs/"),
        horizontal=False,
    )

    texto = None
    nome_origem = None

    if modo == "Colar texto":
        texto = st.text_area("Texto", height=220, placeholder="Cole aqui…")
        nome_origem = "colado"
    elif modo == "Upload (.txt/.md/.pdf)":
        up = st.file_uploader("Arquivo", type=["txt", "md", "pdf"])
        if up is not None:
            texto = carregar_texto_bytes(up.name, up.read())
            nome_origem = up.name
    else:
        existentes = sorted(
            [p.name for p in INPUT_DIR.glob("*.txt")] +
            [p.name for p in INPUT_DIR.glob("*.md")] +
            [p.name for p in INPUT_DIR.glob("*.pdf")]
        )
        if existentes:
            nome_origem = st.selectbox("Arquivo", existentes)
            texto = carregar_texto_bytes(
                nome_origem, (INPUT_DIR / nome_origem).read_bytes()
            )
        else:
            st.warning("Nenhum arquivo em data/inputs/. Rode o notebook primeiro.")

    extrair_btn = st.button(
        "🚀 Extrair",
        type="primary",
        disabled=not (texto and texto.strip()),
    )

# Execução
if extrair_btn and texto:
    with st.spinner(f"Extraindo com schema **{schema_nome}**… (~2s)"):
        r = extrair(texto, schema_cls)
    st.session_state["resultado"] = r
    st.session_state["resultado_schema"] = schema_nome

# Resultado
r: Optional[Resultado] = st.session_state.get("resultado")
schema_used: Optional[str] = st.session_state.get("resultado_schema")

if r is None:
    st.info("Escolha um schema, cole o texto e clique em **Extrair**.")
else:
    badge = "✅" if r.ok else "⚠️"
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Status", f"{badge} {'ok' if r.ok else 'falhou'}")
    c2.metric("Fonte", r.fonte)
    c3.metric("Tentativas", r.tentativas)
    c4.metric("Duração", f"{r.duracao_s}s")

    if not r.ok:
        st.error(f"Erro: {r.erro}")
    else:
        st.subheader("JSON validado")
        st.json(r.dados)

        payload = {
            "_meta": {
                "schema": schema_used,
                "fonte": r.fonte,
                "tentativas": r.tentativas,
                "duracao_s": r.duracao_s,
                "ok": r.ok,
                "erro": r.erro,
            },
            "dados": r.dados,
        }
        st.download_button(
            "⬇️ Baixar .json",
            data=json.dumps(payload, ensure_ascii=False, indent=2),
            file_name=f"extracao_{schema_used.lower().replace(' ', '_')}.json",
            mime="application/json",
        )
