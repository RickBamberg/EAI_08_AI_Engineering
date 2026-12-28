# CHANGELOG — Policies de Guardrails

## v1.0 — Novembro 2026
- Criação inicial:
  - `input_policy.yaml`: limites por aplicação + blocos unicode
  - `pii_policy.yaml`: CPF, CNPJ, email, telefone, cartão, CEP
  - `injection_policy.yaml`: 6 categorias (override, role_hijack, extract, delimiter, jailbreak, task_inject)
  - `output_policy.yaml`: toxicidade, alucinação, schemas (pessoa, pedido), repair