# M1 — Manual Analysis

**Status:** planejado. Depende de M0 aprovado, com as três fontes originais no monorepo e o fork oficial verificado no remote `mba`, e de autorização explícita para M1.

## Objetivo, entradas e arquivos

Revisar os três projetos legados antes de construir a skill. Usar o snapshot original vinculado em [M0](milestone-0.md), o [enunciado](../challenge.md) e a [especificação](../spec.md). Atualizar a seção **Análise Manual** do README raiz e registrar a revisão de referência para o gabarito independente em M2.

## Tarefas

1. Confirmar revisão original e inventariar fonte, manifests, versões declaradas/resolvidas, pontos de entrada, rotas, contratos observáveis, persistência, camadas e comandos candidatos.
2. Ler o código real de cada projeto. Verificar achados por contexto e impacto, com papel ativo do estudante na revisão de evidências, linhas e severidade.
3. Registrar no README caminho relativo, intervalo inclusivo, evidência sanitizada, severidade, justificativa e revisão original. Preservar essa seção como registro histórico.
4. Fixar um commit/tag ou snapshot verificável para a comparação independente. Manter o README e o gabarito fora do contexto das futuras auditorias. Capturar o baseline executável apenas após aprovação da Fase 3.

## Critérios de aceite e evidências

| Requisito | Critério | Evidência esperada |
|---|---|---|
| R01, R13 | Em cada projeto, ≥5 achados distintos, sendo ≥1 CRITICAL/HIGH, ≥2 MEDIUM e ≥2 LOW | README com 3 grupos, linhas conferidas no snapshot, justificativas e revisão do estudante |
| R11, R16–R17 | Baseline original reproduzível e material para validar ≥5 matches manuais no projeto 1 | Revisão/hash e mapeamento verificável dos achados |
| R18 | Revisão manual anterior à skill, preservação da fonte e sanitização | Diff limitado à documentação planejada e histórico verificável |

## Gate de release

**Versão prevista:** `v1.1.0`, sujeita ao SemVer conforme a mudança efetivamente entregue. O aceite do marco é entrada para o [Release Quality Gate](../spec.md#91-governança-git-e-release-quality-gate). Registrar revisão candidata, validações aplicáveis, histórico e changelog conferidos e os aceites independente e humano. A tag anotada depende do gate completo.

## Riscos

Quotas podem incentivar duplicação ou distorção da severidade. Registrar insuficiência quando a evidência real faltar. Usar caminhos e comportamento observável para distinguir problemas de convenções legítimas.
