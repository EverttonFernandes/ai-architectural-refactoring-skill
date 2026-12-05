# M5 — Project 3

**Status:** planejado. Depende do gate de M4 e de autorização para M5. A Fase 3 exige uma aprovação humana própria.

## Objetivo, entradas e arquivos

Executar e validar a skill em `task-manager-api/`. Stack/domínio esperados para o julgador: Python/Flask, Task Manager com separação parcial. Entradas operacionais: snapshot original, skill canônica versionada e destino de relatório autorizado. O baseline de M1, os gabaritos e relatórios anteriores ficam acessíveis ao julgador em contexto separado. Entregas: `reports/audit-project-3.md` na raiz, código da aplicação em commit rastreável e evidências em `reports/validation/`.

## Tarefas

1. Confirmar snapshot e root do alvo. Copiar integralmente o diretório da skill canônica e comparar os hashes. Mapear as responsabilidades de models, routes, services e utils antes de decidir mudanças estruturais.
2. Abrir sessão interativa nova e invocar `$refactor-arch` a partir de `task-manager-api/`, informando `../reports/audit-project-3.md` como destino. Fases 1 e 2 são somente leitura. Limitar análise e edição ao root deste alvo e carregar detalhes somente se pertinentes. Preservar as aplicações irmãs e manter README raiz, gabaritos e relatórios anteriores fora do contexto operacional. Registrar versão da skill, referências abertas, inventário e relatório exibido.
3. Mostrar o plano e pausar. Confirmação humana deve vincular projeto, snapshot, escopo e plano. Se houver recusa, ausência ou confirmação ambígua, encerrar em leitura. Se o snapshot mudar, reauditar e pedir novo aceite. Respeitar aprovação parcial.
4. Após o aceite, salvar a auditoria original. Revisar comandos, verificar compatibilidade do Python e das dependências fixadas, preparar ambiente isolado e reservar a porta local em execução separada e caracterizar boot e todos os endpoints originais antes de editar. Refatorar em lotes coerentes, testar a cada lote e fazer verificação completa e reauditoria no fim.
5. Aplicar gate independente de §9, registrar evidências e só então commitar. Limitar reparos a três ciclos por falha. Se a skill mudar, versionar e sincronizar cópias e revalidar os baselines afetados, com novas aprovações reais.

## Critérios de aceite e evidências

| Requisito | Critério | Evidência esperada |
|---|---|---|
| R06 | Linguagem, framework, dependências, domínio, arquitetura, persistência aplicável e contagens corretas de arquivos inventariados e efetivamente analisados | Resumo da Fase 1 com origem das versões, critérios de inclusão/exclusão e listas conciliadas com as contagens |
| R07, R11, R13 | Relatório original no destino, contagens coerentes, ≥5 findings reais e ≥1 CRITICAL/HIGH, ordenação e linhas exatas, depreciação verificada quando aplicável | Arquivo de relatório e revisão independente de template, linhas, evidências e severidade |
| R08, R18 | Sem mutações antes da confirmação humana real. Escopo e snapshot checados, logs sanitizados | Transcript e checagem antes/depois da pausa |
| R09 | Estrutura MVC, config externalizada, models, views/routes, controllers, tratamento central de erros e entry point claro | Diff, árvore antes/depois e checklist |
| R10, R16 | Boot inicial/final, todos os métodos/paths originais funcionam, sem regressões não autorizadas, achados reavaliados | Matriz com status, schema, efeitos, casos negativos e logs com comando, ambiente, revisão e exit code |
| R12 | Cópia completa e idêntica à canônica | Comparação por caminho e conteúdo |
| R14, R17 | Julgamento semântico e determinístico, resolução por ID com evidência, nenhuma pendência obrigatória e commit após gate | Parecer independente, resolução por ID e commit verificável |

## Gate de release

**Versão prevista:** `v1.5.0`, sujeita ao SemVer conforme a mudança efetivamente entregue. O aceite do marco é entrada para o [Release Quality Gate](../spec.md#91-governança-git-e-release-quality-gate). Registrar revisão candidata, validações aplicáveis, histórico e changelog conferidos e os aceites independente e humano. A tag anotada depende do gate completo.

## Riscos

Preservar camadas que já cumprem suas responsabilidades. Cobrir tarefas, ownership, autorização e relatórios conforme a superfície original verificada. Bloquear o gate se o baseline, o boot, os endpoints ou as correções obrigatórias ficarem sem evidência. Registrar diferenças intencionais de contrato com justificativa e autorização.
