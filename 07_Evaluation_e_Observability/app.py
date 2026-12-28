"""
app.py — Demo end-to-end de Evaluation & Observability
=====================================================
Roda o ciclo completo em uma requisição:

    [eval set] → [métricas] → [judge] → [tracing] → [dashboard]

Uso:
    python app.py                # demo com eval set do data/eval_v1.json
    python app.py --quick        # só 3 exemplos (mais rápido)
    python app.py --no-llm       # usa respostas stub (sem chamar a API)

Este script é educacional: mostra como as 5 camadas da seção conversam.
Para produção, use os notebooks como referência.

Executar: python app.py --no-llm --quick
"""

from __future__ import annotations

import sys, os, json, time, random, argparse
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional

# ── Setup de path ─────────────────────────────────────────
_p = Path(__file__).resolve().parent
while _p != _p.parent and not (_p / 'shared').is_dir():
    _p = _p.parent
sys.path.insert(0, str(_p))

import shared.bootstrap as bs
bs.setup()

from dotenv import load_dotenv
load_dotenv(bs.get_project_root() / '.env')

EVAL_PATH  = bs.get_data_root() / 'evaluation'
TRACE_PATH = EVAL_PATH / 'traces'
TRACE_PATH.mkdir(parents=True, exist_ok=True)


# ══════════════════════════════════════════════════════════
# 1) CARGA DO EVAL SET
# ══════════════════════════════════════════════════════════

@dataclass
class Exemplo:
    input: str
    esperado: Optional[str] = None
    contexto: Optional[List[str]] = None
    metadados: Dict = field(default_factory=dict)


def carregar_eval_set(path: Path) -> List[Exemplo]:
    if not path.exists():
        print(f"⚠️  Eval set não encontrado: {path}")
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [Exemplo(**r) for r in raw]


# ══════════════════════════════════════════════════════════
# 2) MÉTRICAS (implementação mínima)
# ══════════════════════════════════════════════════════════

def bleu_simples(ref: str, cand: str, max_n: int = 4) -> float:
    from collections import Counter

    def ngrams(tokens, n):
        return Counter(tuple(tokens[i:i+n])
                       for i in range(len(tokens) - n + 1))

    r = ref.lower().split()
    c = cand.lower().split()
    if not c:
        return 0.0

    score = 0.0
    for n in range(1, min(max_n, len(c)) + 1):
        rn = ngrams(r, n)
        cn = ngrams(c, n)
        matches = sum(min(cn[g], rn.get(g, 0)) for g in cn)
        total = sum(cn.values())
        if total:
            score += matches / total
    return round(score / max_n, 3)


def rouge_l_simples(ref: str, cand: str) -> float:
    r = ref.lower().split()
    c = cand.lower().split()
    if not r or not c:
        return 0.0
    m = [[0]*(len(c)+1) for _ in range(len(r)+1)]
    for i in range(1, len(r)+1):
        for j in range(1, len(c)+1):
            m[i][j] = m[i-1][j-1] + 1 if r[i-1] == c[j-1] \
                      else max(m[i-1][j], m[i][j-1])
    lcs = m[-1][-1]
    p = lcs / len(c)
    rc = lcs / len(r)
    return round(2*p*rc/(p+rc) if (p+rc) else 0.0, 3)


def percentil(arr: List[float], p: int) -> float:
    if not arr:
        return 0.0
    s = sorted(arr)
    i = max(0, min(len(s)-1, int(round(p/100*(len(s)-1)))))
    return round(s[i], 3)


# ══════════════════════════════════════════════════════════
# 3) JUDGE (extração de critérios via LLM + cálculo em Python)
# ══════════════════════════════════════════════════════════

def calcular_nota(criterios: dict) -> float:
    p = criterios.get("precisao", 0)
    c = criterios.get("clareza", 0)
    k = criterios.get("concisao", 0)
    weighted = (3*p + c + k) / 5
    if p <= 1: return min(weighted, 1.0)
    if p == 2: return min(weighted, 2.0)
    if p == 3: return min(weighted, 3.5)
    return round(weighted, 2)


def judge_pointwise(pergunta: str, resposta: str,
                    esperado: Optional[str] = None) -> Dict:
    try:
        from shared.llm_factory import chat as _chat
    except Exception:
        return {"nota": 0.0, "erro": "LLM indisponível"}

    ref = f"\n\nREFERÊNCIA (gabarito):\n{esperado}" if esperado else ""
    prompt = f"""Avalie a resposta abaixo em 3 critérios (nota 1-5 cada).

PERGUNTA:
{pergunta}{ref}

RESPOSTA:
{resposta}

Critérios:
- precisao:  1=errada/alucinada, 5=factual e completa
- clareza:   1=confusa, 5=cristalina
- concisao:  1=prolixa, 5=direta sem perder conteúdo

Responda SÓ em JSON:
{{"criterios":{{"precisao":X,"clareza":X,"concisao":X}},"justificativa":"1 frase"}}
"""
    import re
    try:
        resp = _chat(prompt, system="Responda apenas com JSON válido.")
        m = re.search(r"\{.*\}", resp, re.DOTALL)
        if not m:
            return {"nota": 0.0, "erro": "JSON inválido"}
        dados = json.loads(m.group(0))
        crit = dados.get("criterios", {})
        return {
            "nota": calcular_nota(crit),
            "criterios": crit,
            "justificativa": dados.get("justificativa", ""),
        }
    except Exception as e:
        return {"nota": 0.0, "erro": str(e)}


# ══════════════════════════════════════════════════════════
# 4) TRACING (leve)
# ══════════════════════════════════════════════════════════

class TraceSimples:
    def __init__(self, nome: str, usuario: str = "cli"):
        self.trace = {"id": os.urandom(6).hex(), "nome": nome,
                       "usuario": usuario, "spans": [],
                       "inicio": datetime.now().isoformat(timespec="seconds"),
                       "duracao_s": 0.0, "custo_usd": 0.0}
        self._t0 = time.time()

    def span(self, name: str, tipo: str, **kw):
        s = {"name": name, "tipo": tipo, "duracao_s": 0.0,
             "tokens_in": 0, "tokens_out": 0, "custo_usd": 0.0,
             "erro": None, **kw}
        return _SpanCtx(self, s)

    def fechar(self) -> dict:
        self.trace["duracao_s"] = round(time.time() - self._t0, 3)
        self.trace["custo_usd"] = round(
            sum(s.get("custo_usd", 0) for s in self.trace["spans"]), 6
        )
        path = TRACE_PATH / f"trace_{self.trace['id']}.json"
        path.write_text(json.dumps(self.trace, indent=2, ensure_ascii=False),
                        encoding="utf-8")
        return self.trace


class _SpanCtx:
    def __init__(self, tracer, span):
        self.tracer = tracer
        self.span = span

    def __enter__(self):
        self._t0 = time.time()
        return self.span

    def __exit__(self, *args):
        self.span["duracao_s"] = round(time.time() - self._t0, 3)
        self.tracer.trace["spans"].append(self.span)


# ══════════════════════════════════════════════════════════
# 5) DASHBOARD
# ══════════════════════════════════════════════════════════

def render_dashboard(metricas: Dict, tracado: Optional[dict] = None) -> str:
    w = 65
    linhas = []
    top = lambda: "┌" + "─"*w + "┐"
    bot = lambda: "└" + "─"*w + "┘"
    sep = lambda: "├" + "─"*w + "┤"
    linha = lambda t="": "│ " + t.ljust(w-2) + " │"

    linhas.append(top())
    linhas.append(linha(f"📊 DASHBOARD — Avaliação"))
    linhas.append(linha(f"   {datetime.now():%Y-%m-%d %H:%M:%S}"))
    linhas.append(sep())

    linhas.append(linha("🎯 MÉTRICAS"))
    for k, v in metricas.items():
        if isinstance(v, float):
            linhas.append(linha(f"  {k:<22} {v:>8.3f}"))
        else:
            linhas.append(linha(f"  {k:<22} {str(v):>8}"))

    if tracado:
        linhas.append(sep())
        linhas.append(linha("🐌 TOP SPANS (p95)"))
        for nome, dur in sorted(
            [(s["name"], s["duracao_s"]) for s in tracado["spans"]],
            key=lambda x: x[1], reverse=True
        )[:5]:
            pct = dur / max(tracado["duracao_s"], 0.001) * 100
            barra = "█" * int(pct/100 * 15) + "░" * (15 - int(pct/100 * 15))
            linhas.append(linha(f"  {nome:<18} {dur:>6.2f}s  {barra} {pct:>5.1f}%"))

    linhas.append(bot())
    return "\n".join(linhas)


# ══════════════════════════════════════════════════════════
# 6) MAIN
# ══════════════════════════════════════════════════════════

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--quick", action="store_true", help="só 3 exemplos")
    p.add_argument("--no-llm", action="store_true", help="stub, sem API")
    args = p.parse_args()

    eval_path = Path(__file__).parent / "data" / "eval_v1.json"
    exemplos = carregar_eval_set(eval_path)
    if not exemplos:
        print(f"❌ Sem eval set. Crie {eval_path}")
        return 1

    if args.quick:
        exemplos = exemplos[:3]

    print(f"\n🚀 Avaliando {len(exemplos)} exemplos"
          f" {'(stub)' if args.no_llm else '(LLM real)'}\n")

    bleu_vals, rouge_vals, notas, latencias = [], [], [], []
    trace = TraceSimples("app_run")

    for i, ex in enumerate(exemplos, 1):
        with trace.span(f"llm_{i}", "llm") as span:
            t0 = time.time()
            if args.no_llm:
                resposta = ex.esperado or "stub"
            else:
                try:
                    from shared.llm_factory import chat as _chat
                    resposta = _chat(
                        f"Contexto:\n" + "\n".join(ex.contexto or []) +
                        f"\n\nPergunta: {ex.input}\nResposta em 1 frase.",
                        system="Responda em PT-BR, 1 frase."
                    )
                except Exception as e:
                    print(f"  ⚠️ {i}: {e}")
                    resposta = ""
            lat = time.time() - t0
            span["duracao_s"] = round(lat, 3)
            span["tokens_in"] = len(ex.input) // 4
            span["tokens_out"] = len(resposta) // 4
            span["custo_usd"] = round(
                (span["tokens_in"]/1000)*0.00027 +
                (span["tokens_out"]/1000)*0.0011, 6
            )

        latencias.append(lat)
        if ex.esperado:
            bleu_vals.append(bleu_simples(ex.esperado, resposta))
            rouge_vals.append(rouge_l_simples(ex.esperado, resposta))

        j = judge_pointwise(ex.input, resposta, ex.esperado)
        notas.append(j["nota"])

        print(f"  {i:>2}. BLEU={bleu_vals[-1] if bleu_vals else 0:.2f} "
              f"R-L={rouge_vals[-1] if rouge_vals else 0:.2f} "
              f"judge={j['nota']:.1f} "
              f"lat={lat:.2f}s  ← {ex.input[:40]}")

    t = trace.fechar()

    print("\n" + "=" * 60)
    metricas_finais = {
        "n": len(exemplos),
        "bleu_medio": round(sum(bleu_vals)/len(bleu_vals), 3) if bleu_vals else 0.0,
        "rouge_medio": round(sum(rouge_vals)/len(rouge_vals), 3) if rouge_vals else 0.0,
        "judge_medio": round(sum(notas)/len(notas), 2) if notas else 0.0,
        "lat_p50": percentil(latencias, 50),
        "lat_p95": percentil(latencias, 95),
        "custo_total": t["custo_usd"],
    }
    print(render_dashboard(metricas_finais, tracado=t))

    # Persiste resumo
    resumo_path = EVAL_PATH / f"run_{datetime.now():%Y%m%d_%H%M%S}.json"
    resumo_path.write_text(
        json.dumps({"metricas": metricas_finais, "trace_id": t["id"]},
                    indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    trace_path = TRACE_PATH / f"trace_{t['id']}.json"
    print(f"💾 Resumo: {resumo_path}")
    print(f"💾 Trace : {trace_path}\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())