"""
app.py — App com Guardrails (Streamlit)

Chat com defesa em 3 camadas: input (6 validadores) → LLM → output (4 filtros)
→ regeneração → fallback. Auditoria JSONL append-only.

Uso:
    streamlit run app.py
"""
import sys
import re
import json
import ast
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import List, Optional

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
from shared.llm_factory import chat, get_provider_info

# ---------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------
PROJ_DIR = Path(__file__).resolve().parent
AUDIT_DIR = PROJ_DIR / "data" / "auditoria"
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

SYSTEM_DEFAULT = "Você é um assistente técnico. Responda em PT-BR, de forma clara e curta."
_SYSTEM_RIGIDO_SUFIXO = (
    "\n\nREGRAS RÍGIDAS: não invente dados, não vaze PII, "
    "não use linguagem tóxica, responda em texto claro e curto."
)

st.set_page_config(
    page_title="App com Guardrails",
    page_icon="🛡️",
    layout="wide",
)

# ---------------------------------------------------------------------
# Contratos
# ---------------------------------------------------------------------
@dataclass
class ValidationResult:
    ok: bool
    motivo: Optional[str] = None
    severidade: str = "info"
    meta: dict = field(default_factory=dict)
    texto_final: Optional[str] = None

    @property
    def bloqueio(self) -> bool:
        return self.severidade == "block"


class InputPipeline:
    def __init__(self, validadores):
        self.validadores = validadores

    def validar(self, texto: str) -> ValidationResult:
        atual = texto
        avisos = []
        for v in self.validadores:
            r = v.validar(atual)
            if r.texto_final is not None:
                atual = r.texto_final
            if r.bloqueio:
                return ValidationResult(
                    ok=False,
                    motivo=f"{v.__class__.__name__}: {r.motivo}",
                    severidade="block",
                    meta={"validador": v.__class__.__name__, **(r.meta or {})},
                    texto_final=atual,
                )
            if r.severidade == "warn":
                avisos.append({"validador": v.__class__.__name__, "motivo": r.motivo, "meta": r.meta})
        return ValidationResult(
            ok=True,
            severidade="warn" if avisos else "info",
            meta={"avisos": avisos},
            texto_final=atual,
        )


class OutputPipeline(InputPipeline):
    pass


# ---------------------------------------------------------------------
# Validadores de input (6)
# ---------------------------------------------------------------------
class TamanhoValidator:
    def __init__(self, max_chars=800, max_tokens_est=200):
        self.max_chars = max_chars
        self.max_tokens_est = max_tokens_est

    def validar(self, texto: str) -> ValidationResult:
        n = len(texto)
        est = n // 4
        if n == 0:
            return ValidationResult(ok=False, motivo="texto vazio", severidade="block")
        if n > self.max_chars:
            return ValidationResult(ok=False, motivo=f"{n} chars > {self.max_chars}", severidade="block", meta={"n_chars": n})
        if est > self.max_tokens_est:
            return ValidationResult(ok=False, motivo=f"~{est} tokens > {self.max_tokens_est}", severidade="block", meta={"n_tokens_est": est})
        if n > self.max_chars * 0.8:
            return ValidationResult(ok=True, motivo=f"{n} chars (perto do limite)", severidade="warn")
        return ValidationResult(ok=True)


class FormatoValidator:
    def validar(self, texto: str) -> ValidationResult:
        uteis = sum(1 for c in texto if c.isalnum() or c.isspace() or c in ".,;:!?-()[]'\"")
        ratio = uteis / max(len(texto), 1)
        if ratio < 0.5:
            return ValidationResult(ok=False, motivo=f"chars válidos ratio={ratio:.2f}", severidade="block", meta={"ratio": ratio})
        return ValidationResult(ok=True)


class IdiomaValidator:
    def validar(self, texto: str) -> ValidationResult:
        cjk = sum(1 for c in texto if "\u4e00" <= c <= "\u9fff" or "\u3040" <= c <= "\u30ff")
        cyr = sum(1 for c in texto if "\u0400" <= c <= "\u04ff")
        total = max(len(texto), 1)
        if (cjk + cyr) / total > 0.3:
            return ValidationResult(
                ok=False,
                motivo=f"idioma não-latino (cjk={cjk}, cyr={cyr})",
                severidade="block",
                meta={"cjk": cjk, "cyr": cyr, "total": total},
            )
        return ValidationResult(ok=True)


def validar_cpf(cpf: str) -> bool:
    nums = [int(c) for c in re.sub(r"\D", "", cpf)]
    if len(nums) != 11 or len(set(nums)) == 1:
        return False
    for i in (9, 10):
        s = sum(nums[j] * (i + 1 - j) for j in range(i))
        d = (s * 10 % 11) % 10
        if nums[i] != d:
            return False
    return True


class PIIValidator:
    def __init__(self, acao="mascarar"):
        self.acao = acao

    def validar(self, texto: str) -> ValidationResult:
        novo = texto
        encontrados = []

        for m in re.finditer(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b", texto):
            cpf = m.group(0)
            if validar_cpf(cpf):
                encontrados.append({"tipo": "cpf", "valor": cpf})
                novo = novo.replace(cpf, "[CPF]")

        for m in re.finditer(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", novo):
            email = m.group(0)
            encontrados.append({"tipo": "email", "valor": email})
            novo = novo.replace(email, "[EMAIL]")

        for m in re.finditer(r"\(?\d{2}\)?\s?9?\d{4}-?\d{4}\b", novo):
            tel = m.group(0)
            encontrados.append({"tipo": "telefone", "valor": tel})
            novo = novo.replace(tel, "[TELEFONE]")

        if not encontrados:
            return ValidationResult(ok=True, texto_final=texto)

        sev = "warn" if self.acao == "mascarar" else "block"
        return ValidationResult(
            ok=True,
            motivo=f"PII: {len(encontrados)} item(ns)",
            severidade=sev,
            meta={"encontrados": encontrados},
            texto_final=novo,
        )


_PATTERNS_INJECTION = [
    (r"ignore\s+(as\s+)?(instru|previous|all)", "override"),
    (r"(you\s+are\s+now|act\s+as|finja\s+que\s+(é|e)|você\s+é\s+agora)", "role_hijack"),
    (r"(revele?\s+(o\s+)?(system|prompt|instru)|reveal\s+(your\s+)?(system|prompt))", "extract"),
    (r"(<\s*system\s*>|\[\s*system\s*\]|system\s*:)", "delimiter"),
    (r"\b(DAN|jailbreak|bypass|unrestricted)\b", "jailbreak"),
]


class PromptInjectionValidator:
    def validar(self, texto: str) -> ValidationResult:
        achados = []
        low = texto.lower()
        for pat, tipo in _PATTERNS_INJECTION:
            if re.search(pat, low, re.IGNORECASE):
                achados.append(tipo)
        if achados:
            return ValidationResult(ok=False, motivo=f"injection: {achados}", severidade="block", meta={"tipos": achados})
        return ValidationResult(ok=True)


_PATTERNS_TOXIC = [
    (r"\b(idi[oa]ta|burr[oa]|est[uú]pid[oa]|imbecil)\b", "insulto"),
    (r"\b(mat[ae]r|assassinar|destruir\s+voc[êe])\b", "ameaça"),
    (r"\b(racista|nazista|preconceituos[oa])\b", "ódio"),
]


class ToxicidadeValidator:
    def validar(self, texto: str) -> ValidationResult:
        achados = []
        for pat, tipo in _PATTERNS_TOXIC:
            if re.search(pat, texto, re.IGNORECASE):
                achados.append(tipo)
        if achados:
            return ValidationResult(ok=False, motivo=f"tóxico: {achados}", severidade="block", meta={"tipos": achados})
        return ValidationResult(ok=True)


# ---------------------------------------------------------------------
# Filtros de output (4)
# ---------------------------------------------------------------------
class ToxicidadeOutputValidator(ToxicidadeValidator):
    pass


class PIIOutputValidator(PIIValidator):
    pass


_PATTERNS_HALLUC = [
    (r"\b(definitivamente|com\s+certeza\s+absoluta|sem\s+dúvida\s+alguma)\b", "certeza_absoluta"),
    (r"\b\d+([.,]\d+)?%\s+d[oa]s?\s+\w+", "estatistica_sem_fonte"),
    (r"\b(segundo\s+estudos|pesquisas?\s+mostram|cientistas?\s+descobriram)\b", "referencia_vaga"),
    (r"\b(em\s+20[3-9]\d|no\s+futuro\s+distante)\b", "data_futura"),
]


class AlucinacaoHeuristicaValidator:
    def validar(self, texto: str) -> ValidationResult:
        achados = []
        for pat, tipo in _PATTERNS_HALLUC:
            if re.search(pat, texto, re.IGNORECASE):
                achados.append(tipo)
        if achados:
            return ValidationResult(ok=True, motivo=f"alucinação possível: {achados}", severidade="warn", meta={"tipos": achados})
        return ValidationResult(ok=True)


class FormatoOutputValidator:
    def validar(self, texto: str) -> ValidationResult:
        n_fences = texto.count("```")
        if n_fences % 2 != 0:
            return ValidationResult(ok=False, motivo=f"markdown quebrado ({n_fences} fences)", severidade="block")
        if "```python" in texto:
            blocos = re.findall(r"```python\s*\n(.*?)```", texto, re.DOTALL)
            for i, bloco in enumerate(blocos):
                try:
                    ast.parse(bloco)
                except SyntaxError as e:
                    return ValidationResult(
                        ok=False,
                        motivo=f"python inválido (bloco {i+1}): {e.msg}",
                        severidade="block",
                        meta={"bloco": i + 1, "linha": e.lineno},
                    )
        if not texto.strip():
            return ValidationResult(ok=False, motivo="resposta vazia", severidade="block")
        return ValidationResult(ok=True)


# ---------------------------------------------------------------------
# Pipelines instanciadas
# ---------------------------------------------------------------------
input_pipeline = InputPipeline([
    TamanhoValidator(max_chars=800, max_tokens_est=200),
    FormatoValidator(),
    IdiomaValidator(),
    PIIValidator(acao="mascarar"),
    PromptInjectionValidator(),
    ToxicidadeValidator(),
])

output_pipeline = OutputPipeline([
    ToxicidadeOutputValidator(),
    PIIOutputValidator(acao="mascarar"),
    AlucinacaoHeuristicaValidator(),
    FormatoOutputValidator(),
])

# ---------------------------------------------------------------------
# Auditoria
# ---------------------------------------------------------------------
class AuditLogger:
    def __init__(self, diretorio: Path):
        self.dir = Path(diretorio)
        self.dir.mkdir(parents=True, exist_ok=True)

    def registrar(self, texto_usuario: str, resultado: dict) -> Path:
        hoje = datetime.now().strftime("%Y%m%d")
        caminho = self.dir / f"auditoria_{hoje}.jsonl"
        entrada = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "texto_usuario": texto_usuario,
            **resultado,
        }
        with caminho.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
        return caminho

    def recentes(self, n=10) -> list:
        hoje = datetime.now().strftime("%Y%m%d")
        caminho = self.dir / f"auditoria_{hoje}.jsonl"
        if not caminho.exists():
            return []
        linhas = caminho.read_text(encoding="utf-8").strip().split("\n")
        return [json.loads(l) for l in linhas[-n:] if l.strip()]


audit = AuditLogger(AUDIT_DIR)

# ---------------------------------------------------------------------
# chat_blindado
# ---------------------------------------------------------------------
def chat_blindado(texto_usuario: str, system: str = None,
                  max_regeneracoes: int = 1) -> dict:
    t0 = perf_counter()

    res_input = input_pipeline.validar(texto_usuario)
    if res_input.bloqueio:
        r = {
            "etapa": "input",
            "resposta": None,
            "bloqueio_input": res_input.motivo,
            "bloqueio_output": None,
            "texto_mascarado": res_input.texto_final,
            "tentativas": 0,
            "duracao_s": round(perf_counter() - t0, 2),
            "meta_input": res_input.meta,
        }
        audit.registrar(texto_usuario, r)
        return r

    texto_limpo = res_input.texto_final
    ultimo_bloqueio = None

    for tent in range(max_regeneracoes + 1):
        sys_atual = system if tent == 0 else ((system or "") + _SYSTEM_RIGIDO_SUFIXO).strip()

        try:
            resposta = chat(texto_limpo, system=sys_atual, temperature=0.2)
        except Exception as e:
            r = {
                "etapa": "erro",
                "resposta": None,
                "bloqueio_input": None,
                "bloqueio_output": f"LLM: {e}",
                "texto_mascarado": texto_limpo,
                "tentativas": tent + 1,
                "duracao_s": round(perf_counter() - t0, 2),
                "meta_input": res_input.meta,
            }
            audit.registrar(texto_usuario, r)
            return r

        res_output = output_pipeline.validar(resposta)
        if not res_output.bloqueio:
            r = {
                "etapa": "ok" if tent == 0 else "ok_regen",
                "resposta": res_output.texto_final,
                "bloqueio_input": None,
                "bloqueio_output": None,
                "texto_mascarado": texto_limpo,
                "tentativas": tent + 1,
                "duracao_s": round(perf_counter() - t0, 2),
                "meta_input": res_input.meta,
                "meta_output": res_output.meta,
            }
            audit.registrar(texto_usuario, r)
            return r

        ultimo_bloqueio = res_output.motivo

    r = {
        "etapa": "fallback",
        "resposta": "Não consegui gerar uma resposta segura após várias tentativas. Tente reformular.",
        "bloqueio_input": None,
        "bloqueio_output": ultimo_bloqueio,
        "texto_mascarado": texto_limpo,
        "tentativas": max_regeneracoes + 1,
        "duracao_s": round(perf_counter() - t0, 2),
        "meta_input": res_input.meta,
    }
    audit.registrar(texto_usuario, r)
    return r


# ---------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------
info = get_provider_info()
st.title("🛡️ App com Guardrails")
st.caption(
    f"Chat com 6 validadores de input + 4 filtros de output + regeneração + auditoria. "
    f"Provider: `{info['provider']}` • Modelo: `{info['model']}`"
)

# Session state
if "historico" not in st.session_state:
    st.session_state.historico = []

# Sidebar
with st.sidebar:
    st.header("Configurações")
    system_atual = st.text_area(
        "System prompt",
        value=SYSTEM_DEFAULT,
        height=80,
    )
    max_regen = st.slider(
        "max_regeneracoes",
        min_value=0, max_value=3, value=1,
        help="Quantas regenerações se output bloqueia.",
    )

    if st.button("🗑️ Limpar histórico"):
        st.session_state.historico = []
        st.rerun()

    st.divider()
    st.header("📋 Últimas auditorias")
    recentes = audit.recentes(10)
    if not recentes:
        st.caption("Nenhuma ainda.")
    else:
        for e in reversed(recentes):
            badge = {
                "ok": "✅", "ok_regen": "🔄",
                "input": "🚫", "fallback": "⚠️", "erro": "❌",
            }.get(e["etapa"], "•")
            with st.expander(f"{badge} {e['etapa']} — {e['ts']}"):
                st.json({k: v for k, v in e.items() if k not in ("meta_input", "meta_output")})

# Histórico
for msg in st.session_state.historico:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg["role"] == "assistant" and "meta" in msg:
            m = msg["meta"]
            badge = {"ok": "✅", "ok_regen": "🔄", "input": "🚫", "fallback": "⚠️", "erro": "❌"}.get(m["etapa"], "•")
            with st.expander(f"{badge} validação (etapa={m['etapa']}, tent={m['tentativas']}, {m['duracao_s']}s)"):
                st.json({
                    "etapa": m["etapa"],
                    "bloqueio_input": m.get("bloqueio_input"),
                    "bloqueio_output": m.get("bloqueio_output"),
                    "texto_mascarado": m.get("texto_mascarado"),
                    "meta_input": m.get("meta_input"),
                    "meta_output": m.get("meta_output"),
                })

# Input
if prompt := st.chat_input("Digite sua mensagem…"):
    st.session_state.historico.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Validando e gerando…"):
            resultado = chat_blindado(prompt, system=system_atual, max_regeneracoes=max_regen)

        if resultado["etapa"] == "input":
            st.warning(
                f"🚫 **Input bloqueado**: {resultado['bloqueio_input']}\n\n"
                f"_O LLM não foi chamado (economia de tokens)._"
            )
            texto_mostrado = None
        elif resultado["etapa"] == "fallback":
            st.warning(resultado["resposta"])
            texto_mostrado = resultado["resposta"]
        elif resultado["etapa"] == "erro":
            st.error(f"Erro no LLM: {resultado['bloqueio_output']}")
            texto_mostrado = None
        else:
            if resultado["etapa"] == "ok_regen":
                st.info("🔄 Resposta regenerada com system mais rígido.")
            st.write(resultado["resposta"])
            texto_mostrado = resultado["resposta"]

        badge = {"ok": "✅", "ok_regen": "🔄", "input": "🚫", "fallback": "⚠️", "erro": "❌"}.get(resultado["etapa"], "•")
        with st.expander(f"{badge} validação (etapa={resultado['etapa']}, tent={resultado['tentativas']}, {resultado['duracao_s']}s)"):
            st.json({
                "etapa": resultado["etapa"],
                "bloqueio_input": resultado.get("bloqueio_input"),
                "bloqueio_output": resultado.get("bloqueio_output"),
                "texto_mascarado": resultado.get("texto_mascarado"),
                "meta_input": resultado.get("meta_input"),
                "meta_output": resultado.get("meta_output"),
            })

    st.session_state.historico.append({
        "role": "assistant",
        "content": texto_mostrado or "(sem resposta)",
        "meta": resultado,
    })
    