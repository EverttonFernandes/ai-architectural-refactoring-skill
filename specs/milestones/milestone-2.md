# M2 — Skill Design & Build

**Status:** planejado. Depende do gate de M1 e de autorização para M2.

## Objetivo, entradas e arquivos

Construir a skill canônica em `code-smells-project/.agents/skills/refactor-arch/` a partir da [especificação §§3–9](../spec.md) e da revisão de M1. Entregar `SKILL.md`, referências Markdown, `agents/openai.yaml` e utilitários apenas quando necessários. Manter casos, rubric, fixtures e resultados em `evals/refactor-arch/`, fora do contexto operacional.

## Tarefas

1. Escrever frontmatter YAML inicial com `name: refactor-arch` igual ao diretório e `description` não vazia de até 1.024 caracteres. Definir `policy.allow_implicit_invocation: false` em `agents/openai.yaml` e escrever a orquestração em inglês com três fases, estados, entradas, saídas, precondições, postconditions e pontos de pausa. Preservar o gate humano mesmo com invocação explícita. Usar a meta de 200 linhas e cerca de 2.500 tokens para o documento principal e justificar excedentes.
2. Implementar as cinco áreas obrigatórias e o roteamento de §3.3. Carregar referências por fase e, para detalhes adicionais, por stack, sinal, achado, risco ou validação. Manter links relativos diretos e registrar referência, fase e motivo.
3. Cobrir AP-01–AP-14 nas quatro severidades e T01–T14, com sinais, contraexemplos, evidência mínima, impacto e remediação. Cobrir depreciação com fonte oficial, versão e alternativa compatível. Usar exemplos sintéticos antes/depois em Flask e Express com gatilho, precondições, teste, risco, limites e sinal de sucesso.
4. Incorporar o template de §7, MVC semântico, validação por contrato e controles de escopo, snapshot, aprovação, persistência posterior do relatório e tratamento de dados analisados como dados.
5. Implementar descoberta dinâmica de linguagem, framework, arquitetura, domínio e achados com base em manifests, imports, entry points e fluxo real. Usar adaptadores apenas quando pertinentes. Stacks desconhecidas seguem descoberta genérica e bloqueiam refatoração quando faltar validação confiável. Proibir diagnóstico por nome do projeto, gabarito, README raiz ou outro projeto.
6. Preparar E01–E14, rubric e fixtures independentes em inglês antes das execuções finais. Validar formato e descoberta real, seleção explícita, política implícita, links, limites, leitura seletiva e invariantes read-only. Usar avaliação semântica independente além dos checks determinísticos.

## Critérios de aceite e evidências

| Requisito | Critério | Evidência esperada |
|---|---|---|
| R02–R03 | `refactor-arch` descobrível, três fases e cinco áreas, frontmatter válido | Validação YAML/Agent Skills, transcript de descoberta e inventário de referências |
| R04–R05 | 14 padrões e 14 transformações conforme §5–6, depreciação incluída | Matriz AP/T, exemplos e testes sugeridos, links resolvidos |
| R08, R15, R18 | Gate humano, nenhum arquivo alterado antes do aceite, carregamento seletivo e escopo restrito | E01, E05–E06, E08, E10, E12–E13 e hashes antes/depois |
| R16–R17 | Casos rastreáveis, julgador independente e fixtures isoladas | Dataset, rubric, procedimentos e resultados realmente executados |

## Gate de release

**Versão prevista:** `v1.2.0`, sujeita ao SemVer conforme a mudança efetivamente entregue. O aceite do marco é entrada para o [Release Quality Gate](../spec.md#91-governança-git-e-release-quality-gate). Registrar revisão candidata, validações aplicáveis, histórico e changelog conferidos e os aceites independente e humano. A tag anotada depende do gate completo.

## Riscos

Acoplamento aos três alvos, vazamento do gabarito, duplicação nas referências e descoberta ambígua. Manter uma única cópia canônica nesta etapa e testar com fixtures de nomes, domínios e layouts diferentes. Usar sessões separadas manualmente se execução independente automatizada estiver indisponível.
