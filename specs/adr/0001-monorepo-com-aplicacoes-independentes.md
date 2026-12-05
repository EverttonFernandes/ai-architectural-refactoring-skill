# ADR-0001 — Monorepo com aplicações independentes

**Status:** aceito em 2026-12-05. Topologia de remotes e estratégia de entrega incorporadas à decisão.

## Contexto

O desafio exige um fork público com dois projetos Flask e um Express. A ordem dos marcos exige preservar o legado para análise manual, avaliação independente e comparação de regressões.

## Decisão

- Versionar os três projetos diretamente no mesmo Git. Cada diretório é o root de uma aplicação com manifest, configuração, entry point, testes, persistência e execução próprios. Nenhuma aplicação depende de código, ambiente ou banco de outra.
- Usar `code-smells-project/.agents/skills/refactor-arch/` como cópia canônica em M2. Em M4 e M5, replicar a pasta inteira para os roots Express e Task Manager e comparar caminhos e bytes. O root do monorepo fica sem cópia da skill.
- Abrir uma sessão nova a partir do root do alvo. Descobrir stack, domínio, arquitetura e achados pela fonte e manifests desse alvo. Carregar referências por fase e detalhes por evidência e stack. Nomes dos projetos e gabaritos servem somente ao harness de avaliação.
- Manter README raiz de análise manual, gabaritos, relatórios prévios e fixtures de avaliação fora do corpus operacional. `reports/` centraliza as três auditorias. A escrita do relatório correspondente depende de destino autorizado e aceite humano da Fase 3, vinculados ao snapshot e plano.
- Preservar o estado legado por revisão de origem. Validar cada aplicação em ambiente e dados descartáveis. Os dois Flask declaram a porta 5000, portanto seus boots devem ser isolados no tempo ou no ambiente. A compatibilidade dos runtimes e o comportamento serão demonstrados nas milestones de execução.

## Evidências e consequências

Os manifests, entry points e dados locais de cada aplicação permitem executar e testar o alvo separadamente. A importação preserva os arquivos oficiais, incluindo problemas intencionais. A verificação de M0 compara caminhos, modos e blobs por diretório. A localização comum dos relatórios e da documentação estabelece um ponto de entrega compartilhado sem vínculo de runtime.

## Remotes e estratégia de sincronização

A branch local `main` continua acompanhando `origin/main` no repositório autoral renomeado, `EverttonFernandes/ai-architectural-refactoring-skill`. Desenvolvimento, commits e versionamento são feitos inicialmente na linhagem autoral. O remote `mba` aponta para o fork oficial do estudante e recebe somente a entrega autorizada de M6. `upstream` é a referência original da Full Cycle para consulta.

O checkout e o autoral usam SHA-256. O fork e o upstream usam SHA-1 e têm a mesma ponta oficial no momento desta decisão. Um fetch nativo dos dois remotes SHA-1 no checkout SHA-256 falha. Os projetos importados são conteúdo equivalente ao upstream. O commit inicial autoral é independente da linhagem oficial.

1. Preservar o histórico autoral e desenvolver no checkout atual. Após autorizações e gates, identificar as revisões autorais de origem e listar explicitamente os arquivos e mudanças de cada projeto e dos entregáveis.
2. Em Git bare SHA-1 temporário, sem checkout, buscar as branches oficiais e usar a ponta atual de `mba/main` como base da branch de entrega. Verificar com `merge-base --is-ancestor` que a revisão oficial de baseline permanece ancestral. Se `mba/main` tiver divergido de `upstream/main`, revisar as diferenças e resolver a integração separadamente antes de avançar.
3. Transferir apenas os diffs de entrega em ordem para um índice temporário SHA-1 inicializado com a árvore da base. O primeiro pacote deve comparar a entrega ao snapshot oficial, pois os arquivos legados já existem no fork. Revisar conflitos e preservar por padrão os arquivos e mudanças exclusivos da base oficial. Criar commits de entrega rastreáveis por projeto só com autorização e documentar o mapeamento SHA-256 → SHA-1. Confirmar conteúdo, histórico ancestral e gates antes de publicar.
4. Em M6, ensaiar a transferência localmente antes de publicar. Comparar caminhos, modos e SHA-256 do conteúdo dos arquivos entregáveis, independentemente do formato de objetos. Revisar inclusões, remoções e diferenças autorizadas da base oficial, verificar a ancestralidade e guardar o mapeamento de commits, os resultados dos checks e a revisão candidata. Bloquear a publicação diante de divergência sem justificativa.
5. Com autorização, publicar uma branch de entrega identificada em `mba` e usar revisão por PR contra `mba/main`. Preservar a linhagem oficial e os commits rastreáveis. Para a próxima sincronização, buscar a última ponta de `mba/main` e levar apenas mudanças novas aprovadas. Interromper se a base mudar durante a preparação, houver conflito sem resolução aprovada ou o gate falhar. Manter `upstream` somente para leitura e os históricos separados.

[Evidências de M0](../milestones/milestone-0.md) e [correção verificada](../milestones/milestone-fix-0.md).
