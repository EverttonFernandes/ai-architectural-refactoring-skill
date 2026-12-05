# M6 — Final Judge & Delivery

**Status:** planejado. Depende dos gates M1–M5 e de autorização para M6. A publicação exige autorização própria.

## Objetivo, entradas e arquivos

Julgar a entrega contra o [enunciado](../challenge.md) e os gates da [spec](../spec.md), usando baselines originais, três auditorias históricas, código/diffs, transcripts, logs, resultados dos evals e commits. Completar README raiz, evidências em `reports/validation/` e resultados em `evals/refactor-arch/results/`.

## Tarefas

1. Usar julgador em contexto separado, com critérios definidos antes de observar resultados. Combinar checks objetivos e revisão semântica de linhas, severidade, achados, contratos, remediações e desenho MVC.
2. Executar E01–E14 e as regressões em sessões isoladas, sem gabarito no contexto de auditoria. Registrar `case_id`, revisão da skill, snapshot, modelo quando disponível, entrada, esperado, observado, evidência e PASS/FAIL/BLOCKED. Medir achados válidos, recall sobre golden findings, regressões, referências lidas e tokens/custo se disponíveis.
3. Verificar os limites do monorepo em cada execução e comparar as três cópias por caminho e bytes, sem cópia adicional na raiz. Confirmar execução da revisão final em cada snapshot legado original. Quando houver mudança na skill, sincronizar e repetir evals e validações afetadas em cópias descartáveis e com aprovações reais.
4. Completar o README com **Análise Manual**, **Construção da Skill**, **Resultados** e **Como Executar**. Incluir decisões de estrutura e roteamento, padrões do catálogo e justificativas, desafios e como foram resolvidos, iterações e agnosticidade, contagens por severidade, árvores antes/depois, três checklists completos item a item, incluindo a contagem real de arquivos analisados, evidências de boot e endpoints, diferenças entre stacks, limitações, versões, comandos e aprovações.
5. Verificar os commits dos três projetos e a relação de fork público do remote `mba`. Verificar higiene dos artefatos e preservar as auditorias iniciais. Preparar a branch de entrega descendente de `mba/main` conforme o ADR, ensaiar localmente a transferência SHA-256 → SHA-1 antes de publicar e conferir ancestralidade, mapeamento dos commits, caminhos, modos e hashes de conteúdo. Registrar as diferenças autorizadas e bloquear a publicação se houver divergência sem explicação. Publicar em `mba` somente após autorização explícita.
6. Listar requisitos pendentes com arquivo/linha/comando e, se autorizado, criar `milestone-fix-N.md` com causa, correção e teste de aceite. Rejulgar após correção. Limitar a três tentativas por falha.

## Critérios de aceite e evidências

| Requisito | Critério | Evidência esperada |
|---|---|---|
| R01, R11 | Análise manual completa e mínimos de auditoria nos três projetos, incluindo ≥5 matches no projeto 1 | README histórico e comparação semântica revisada |
| R02–R05, R12, R15 | Descoberta, três fases, todas as referências, 14 padrões e 14 transformações, leitura seletiva e três cópias idênticas | Validação do formato, links, inventário, logs de referência e comparação das cópias |
| R06–R10, R13 | Gate por projeto integral, três relatórios históricos, checklists e README completo | Transcripts, relatórios, linhas conferidas, matrizes de comportamento, boot e diffs MVC |
| R14 | Commits dos três projetos e fork público confirmado em `mba` | Metadados do GitHub e evidência do ensaio local com ancestralidade, mapeamento das revisões e equivalência do conteúdo verificados |
| R16–R18 | Contratos, reauditoria, todos os evals classificados como críticos pela rubric aprovada antes das execuções aprovados e nenhum falso positivo crítico conhecido, evidências sanitizadas | Logs, fixtures, parecer independente, snapshots, aprovações e resultados de evals |

## Gate de release

**Versão prevista:** `v1.6.0`, sujeita ao SemVer conforme a mudança efetivamente entregue. O aceite do marco é entrada para o [Release Quality Gate](../spec.md#91-governança-git-e-release-quality-gate). Registrar revisão candidata, validações aplicáveis, histórico e changelog conferidos e os aceites independente e humano. A tag anotada depende do gate completo.

## Riscos

Mudança de versão pode invalidar validações anteriores. Falha, ausência de evidência ou requisito obrigatório pendente impede PASS global. Registrar cada déficit sem compensar por pontuação em outro requisito.
