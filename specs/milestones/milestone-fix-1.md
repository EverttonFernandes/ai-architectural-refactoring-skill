# Correction for M1

## Candidate 1a2fc5c892997710ab0c05ace0c70bc0608b2a4b45b52363fc3450eb1f463abd

- **R01/R13**
  - Evidence: README.md:6 e :69 indicam confirmação pendente do conjunto atualizado. A contagem em cópia isolada confirmou 25 IDs distintos (9/8/8), as cotas e os intervalos no baseline.
  - Cause: A evidência disponível registra revisão humana dos 15 achados iniciais. Falta confirmação verificável para os 25 achados do candidato.
  - Acceptance: Registrar a revisão do estudante vinculada à versão final, com confirmação ou ajuste dos caminhos, linhas, justificativas e severidades. Em TM-05, citar também report_routes.py:24-28 e distinguir a prioridade numérica do rótulo.
- **R18**
  - Evidence: specs/milestones/milestone-1.md:22 exige diff limitado à documentação planejada. O candidato inclui engenharia em engineering/harness.py e engineering/test_harness.py. A aprovação de início em engineering/state.json descreve análise estática assistida e documentação no README. As árvores legadas permanecem intactas e o README omite valores sensíveis nas evidências.
  - Cause: O diff inclui duas alterações de infraestrutura além da documentação prevista no critério.
  - Acceptance: Submeter um candidato de M1 cujo diff de entrega esteja limitado à documentação planejada, com o ajuste de infraestrutura tratado em escopo autorizado próprio, e repetir as verificações obrigatórias para o novo fingerprint.
