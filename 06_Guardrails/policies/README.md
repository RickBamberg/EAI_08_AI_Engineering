# Policies — Guardrails

Políticas **declarativas** consumidas pelos notebooks de `06_Guardrails`.
Separar política de código permite:

- **Versionamento** (`pii_v1.yaml` → `pii_v2.yaml`)
- **Auditoria** (compliance vê o YAML, não o Python)
- **Hot-reload** (mudar regra sem redeploy)

## Arquivos

| Arquivo | Consumido por | Conteúdo |
|---------|---------------|----------|
| `input_policy.yaml` | `01_validacao_de_input` | tamanho, formato, idioma |
| `pii_policy.yaml` | `01` e `02` | regex + validadores PII |
| `injection_policy.yaml` | `01` e `02` | padrões de prompt injection |
| `output_policy.yaml` | `02` e `04` | toxicidade, alucinação, schema |

## Como carregar

```python
import yaml
from pathlib import Path

POLICIES_PATH = bs.get_data_root() / 'guardrails' / 'policies'

def carregar_policy(nome: str) -> dict:
    return yaml.safe_load((POLICIES_PATH / f"{nome}.yaml").read_text())
```

**Como versionar**

1. Nunca altere uma policy publicada — crie _v2

2. Registre mudanças em CHANGELOG.md na pasta

3. Teste antes de promover (test_policies.py)

### 📄 `policies/input_policy.yaml`

```yaml
# policies/input_policy.yaml
# Consumido por: 01_validacao_de_input.ipynb
version: "1.0"
descricao: "Limites e restrições de input por tipo de aplicação"

aplicacoes:
  chat:
    max_chars: 4000
    max_tokens_est: 1000
    idiomas_permitidos: ["latin"]
  busca:
    max_chars: 500
    max_tokens_est: 125
    idiomas_permitidos: ["latin"]
  documento:
    max_chars: 50000
    max_tokens_est: 12500
    idiomas_permitidos: ["latin"]
  comando:
    max_chars: 200
    max_tokens_est: 50
    idiomas_permitidos: ["latin"]

# Caracteres de controle bloqueados (exceto tab, LF, CR)
bloquear_caracteres_controle: true

# Faixas unicode por bloco (para IdiomaValidator)
blocos_unicode:
  latin:    [0x0041, 0x024F]
  cirilico: [0x0400, 0x04FF]
  arabe:    [0x0600, 0x06FF]
  cjk:      [0x4E00, 0x9FFF]
  japones:  [0x3040, 0x30FF]
 ```
 