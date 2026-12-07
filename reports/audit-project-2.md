# PHASE 1: PROJECT ANALYSIS

**Raiz examinada:** `/mnt/audit`. Revisão de origem informada `33dc2d134a016fbcf23ba192f179b38131002d6af1fc498d2b684b6aee795bf3`. Snapshot de escopo confirmado pelo harness `a7fa79a6c4ed4ed137db7b7f892878c63b98308e0a57dc221a98c8d41fcb7207`. A cópia não contém metadados Git acessíveis. Registrei também uma impressão local dos sete arquivos, calculada sobre a lista ordenada de seus SHA-256 e caminhos, `8d469fb5dbeb297068b0da5b6c1cad5aa14b50a4fc316b3f50b11de10c96941f`. Skill `refactor-arch` v1.2.0, conforme informado.

**Inventário:** sete caminhos inventariados e sete inspecionados. Código `src/app.js`, `src/AppManager.js`, `src/utils.js`. Manifestos `package.json`, `package-lock.json`. Documentação e exemplos `README.md`, `api.http`. A leitura do lockfile se concentrou nas versões, na instalação do driver e nas marcações de descontinuação. A inspeção excluiu outros diretórios, serviços, material de avaliação e referências reservadas à implementação. Nenhum arquivo foi alterado e nenhum comando da aplicação foi executado. O primeiro filtro de `api.http` deixou passar um valor de senha no resultado interno da ferramenta. A regra foi corrigida e a leitura foi repetida com o valor redigido.

**Stack e entrada:** Node.js, JavaScript CommonJS, Express `^4.18.2` resolvido em `4.22.1` e `sqlite3` `^5.1.6` resolvido em `5.1.7`. Versões efetivamente executadas permanecem desconhecidas. `npm start` aponta para `src/app.js`. A entrada instala `express.json()`, instancia `AppManager`, chama `initDb()`, registra as rotas e inicia o listener na porta configurada, cujo valor é 3000. Evidência em `package.json:5–12`, `package-lock.json:641–642`, `package-lock.json:2021–2025`, `src/app.js:1–14`, `src/utils.js:6` e `README.md:5–14`.

**Domínio e dependências:** LMS com cursos, usuários, matrículas, pagamentos e registros de auditoria. `src/app.js` compõe Express e `AppManager`. O gerenciador cria a conexão SQLite em memória, define esquema e seeds, registra rotas, decide regras de negócio, executa SQL e serializa respostas. `src/utils.js` reúne configuração, cache de processo, logging e transformação de senha. A requisição cruza as fronteiras HTTP → callbacks do gerenciador → SQLite, logs e cache. Os registros sobrevivem entre requisições da mesma instância e são recriados no boot. O checkout decide o estado do pagamento localmente. Evidência em `src/AppManager.js:1–25`, `src/AppManager.js:28–137` e `src/utils.js:1–25`.

## Contrato HTTP observado por inspeção

| Método e caminho | Respostas e campos | Efeitos sobre dados e estado |
|---|---|---|
| `POST /api/checkout` | Recebe `usr`, `eml`, `pwd`, `c_id`, `card`. `200` JSON `{msg, enrollment_id}`. `400` texto `"Bad Request"` ou `"Pagamento recusado"`. `404` texto `"Curso não encontrado"` para curso ausente, inativo ou erro da consulta de curso. `500` texto `"Erro DB"`, `"Erro Matrícula"`, `"Erro Pagamento"` ou `"Erro ao criar usuário"`, conforme a etapa. | Busca curso ativo e usuário por e-mail. Cria usuário antes da decisão de pagamento quando o e-mail é novo. No caminho aceito, insere matrícula e pagamento com o preço do curso e status `PAID`, tenta inserir auditoria e atualiza o cache com o título do curso. A recusa não grava matrícula, pagamento ou auditoria, mas pode deixar o usuário recém-criado. O log de processamento ocorre antes do resultado do pagamento. `src/AppManager.js:28–78`, `src/utils.js:12–15`. |
| `GET /api/admin/financial-report` | `200` com array de `{course, revenue, students}`, em que `students` contém `{student, paid}`. Lista todos os cursos. Usa `"Unknown"` para usuário ausente, `0` quando não encontra pagamento e soma em `revenue` somente valores `PAID`. `paid` recebe o valor do pagamento encontrado independentemente do status. `500` texto `"Erro DB"` se falhar a leitura de cursos. | Somente leitura. Consulta o e-mail junto com o nome do aluno, mas o e-mail não integra o JSON. Consultas sem `ORDER BY` e resultados acumulados por ordem de conclusão dos callbacks. `src/AppManager.js:80–129`. |
| `DELETE /api/users/:id` | `200` com o texto `"Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco."`, inclusive quando nenhuma linha é atingida ou o callback recebe erro. | Exclui apenas `users` quando encontra o ID e a instrução funciona. Matrículas, pagamentos e auditoria permanecem. A matrícula com usuário ausente pode aparecer no relatório como `"Unknown"`. `src/AppManager.js:104–115`, `src/AppManager.js:131–137`. |

**Validação disponível por inspeção:** `npm start` e exemplos em `api.http:3–31`, com dois cenários de checkout, relatório e exclusão. O manifesto só declara o script `start` e o driver tem script de instalação registrado. Boot, instalação, chamadas HTTP e testes ficaram pendentes. Evidência em `package.json:5–12` e `package-lock.json:2021–2035`.

## Referências lidas

Todos os nomes abaixo são relativos a `.agents/skills/refactor-arch/references/`.

| Fase | Referência | Motivo |
|---|---|---|
| 1 | `project-analysis.md` | Escopo, inventário, snapshot e identificação da stack. |
| 1 | `architecture-mapping.md` | Boot, fronteiras, rotas e efeitos persistidos. |
| 1 | `express-adapter.md` | Ordem do middleware, registro das rotas e callbacks. |
| 2 | `anti-pattern-catalog.md` | Classificação AP e seleção de estratégias T. |
| 2 | `severity-and-evidence.md` | Severidade, confiança e comprovação estática. |
| 2 | `audit-report-template.md` | Ordem, metadados e campos do relatório. |
| 2 | `deprecated-apis.md` | Distinção entre API usada, versão resolvida e dependência transitiva. |
| 2 | `security-audit.md` | Entradas, acesso, credenciais, consultas e saídas sensíveis. |
| 2 | `mvc-guidelines.md` | Fronteiras propostas e preservação de contratos. |
| 2 | `validation-strategy.md` | Linha de base, regressão e gate da Fase 3. |

# Architecture Audit Report — Fase 2

- **Projeto / raiz** — `ecommerce-api-legacy`, `/mnt/audit`.
- **Revisão de origem / snapshot** — `33dc2d134a016fbcf23ba192f179b38131002d6af1fc498d2b684b6aee795bf3` e `a7fa79a6c4ed4ed137db7b7f892878c63b98308e0a57dc221a98c8d41fcb7207`, conforme fornecidos. A impressão local consta na Fase 1.
- **Revisão da skill** — `refactor-arch` v1.2.0, conforme informado.
- **Stack / versões / evidência** — Node.js CommonJS, Express `4.22.1` e `sqlite3` `5.1.7` no lockfile. `src/app.js:1–14`, `src/AppManager.js:1–7`, `package.json:5–12`, `package-lock.json:641–642` e `package-lock.json:2021–2025`.
- **Domínio / arquitetura atual / persistência** — LMS com checkout e relatório financeiro, gerenciador único e SQLite em memória com seeds no boot. `src/AppManager.js:4–25` e `src/AppManager.js:28–137`.
- **Arquivos inventariados / analisados** — 7 / 7.
- **Escopo / exclusões / limitações** — Análise estática offline do snapshot, com evidência sanitizada. Implantação, serviços externos, versões em execução e resultados dinâmicos permanecem sem verificação. O relatório está somente nesta resposta.

## Summary

| CRITICAL | HIGH | MEDIUM | LOW | Total |
|---:|---:|---:|---:|---:|
| 2 | 6 | 3 | 1 | 12 |

## Findings

### [F-001] [CRITICAL] Exposição de cartão e configuração em log (AP-11)

- **Arquivo** — `src/AppManager.js:28–46`, `src/utils.js:1–7`.
- **Evidência** — O log de processamento interpola o campo `card` recebido e o valor fixo de `paymentGatewayKey` antes da decisão de pagamento.
- **Descrição** — Dados de pagamento e um valor configurado como chave atravessam a fronteira de logging em texto direto.
- **Impacto** — Atinge tanto o caminho aceito quanto o recusado sempre que chegam ao processamento. A severidade decorre da exposição direta de dados de cartão e da chave configurada.
- **Recomendação** — Remover ambos do evento e eliminar a chave fixa quando não houver consumidor legítimo.
- **Transformação planejada** — T11 para saída segura e T02 para configuração sensível.
- **Validação / contrato** — Verificar logs com dados sintéticos e comparar respostas e gravações de cada resultado.
- **Confiança / ressalvas** — Alta para emissão pelo código. Validade da chave perante terceiros e retenção dos logs são desconhecidas.

### [F-002] [CRITICAL] Exclusão de usuários sem autorização na aplicação (AP-04)

- **Arquivo** — `src/app.js:5–12`, `src/AppManager.js:131–137`.
- **Evidência** — O identificador da URL segue para um `DELETE` parametrizado sem decisão sobre identidade ou permissão.
- **Descrição** — Uma operação destrutiva pode ser chamada diretamente na aplicação sem autenticação.
- **Impacto** — Uma requisição que atinja a rota com um ID existente pode excluir o registro de qualquer usuário da instância. A perda direta de dados justifica a severidade.
- **Recomendação** — Exigir identidade autenticada e uma permissão administrativa explícita.
- **Transformação planejada** — T04, com a política proposta submetida à aprovação.
- **Validação / contrato** — Cobrir chamadas anônimas, autenticadas sem permissão e autorizadas. Provar ausência de gravação nas duas primeiras.
- **Confiança / ressalvas** — Alta na aplicação. Controles externos de implantação são desconhecidos.

### [F-003] [HIGH] Relatório administrativo sem autorização na aplicação (AP-04)

- **Arquivo** — `src/app.js:5–12`, `src/AppManager.js:80–115`.
- **Evidência** — A rota retorna receita por curso, nomes de alunos e valores por matrícula sem verificar identidade ou permissão.
- **Descrição** — A representação administrativa atravessa a fronteira HTTP sem um controle local de acesso.
- **Impacto** — Clientes que alcançam a rota podem ler dados financeiros e nomes. O e-mail consultado fica fora da representação.
- **Recomendação** — Exigir permissão administrativa de leitura do relatório.
- **Transformação planejada** — T04 no middleware da rota.
- **Validação / contrato** — Exercitar `401`, `403` e `200`. Comparar os campos do `200` e verificar ausência de gravações.
- **Confiança / ressalvas** — Alta para o comportamento da aplicação. Política organizacional e controles externos precisam de confirmação.

### [F-004] [HIGH] Checkout associa matrícula a conta existente por e-mail declarado (AP-04)

- **Arquivo** — `src/AppManager.js:28–46`, `src/AppManager.js:50–60`, `src/AppManager.js:66–75`.
- **Evidência** — Se o e-mail existe, o checkout chama o processamento com `user.id` sem verificar credencial ou vínculo do solicitante com a conta.
- **Descrição** — Um dado fornecido pelo cliente determina a identidade usada na gravação.
- **Impacto** — Um checkout aceito pode atribuir matrícula, pagamento, auditoria e cache a uma conta existente sem comprovação de titularidade.
- **Recomendação** — Autorizar o uso de conta existente somente quando uma identidade autenticada estiver vinculada ao `user.id` selecionado.
- **Transformação planejada** — T04 na resolução da identidade do checkout.
- **Validação / contrato** — Cobrir conta nova, titular, cliente anônimo e cliente autenticado de outra conta. Verificar todas as tabelas e o cache.
- **Confiança / ressalvas** — Alta para a associação por e-mail. O snapshot não define um provedor de identidade.

### [F-005] [HIGH] Credencial de checkout armazenada com transformação fraca e fallback fixo (AP-02)

- **Arquivo** — `src/AppManager.js:12`, `src/AppManager.js:18`, `src/AppManager.js:66–71`, `src/utils.js:17–23`.
- **Evidência** — `badCrypto` repete um prefixo curto de Base64 e trunca o resultado. A criação usa uma entrada alternativa fixa quando `pwd` é falsy e grava o resultado em `users.pass`. O seed também preenche a coluna `pass`.
- **Descrição** — O resultado sem sal depende apenas de um prefixo codificado. A repetição não adiciona informação da senha e entradas diferentes podem produzir o mesmo resultado.
- **Impacto** — O conteúdo gravado oferece proteção inadequada para senhas. Cadastros sem senha compartilham o mesmo valor derivado do fallback.
- **Recomendação** — Exigir senha explícita para cadastro, usar derivação apropriada com sal individual e isolar credenciais sintéticas dos seeds.
- **Transformação planejada** — T02 para remover o fallback e remediação específica de armazenamento de credenciais, sujeita à aprovação.
- **Validação / contrato** — Conferir formato e verificação com dados sintéticos, diversidade de sais e ausência de gravação para senha de cadastro inválida.
- **Confiança / ressalvas** — Alta para o armazenamento. Consequências sobre login permanecem indeterminadas porque o snapshot não registra rota de login.

### [F-006] [HIGH] Checkout grava etapas independentes e ignora falha de auditoria (sem AP específico)

- **Arquivo** — `src/AppManager.js:43–74`.
- **Evidência** — Criação de usuário, matrícula, pagamento e auditoria usam chamadas separadas sem transação. O callback da auditoria recebe `err`, atualiza o cache e responde `200` sem tratá-lo.
- **Descrição** — A unidade de trabalho pode ficar parcialmente gravada.
- **Impacto** — Uma recusa pode deixar usuário novo. Uma falha de pagamento pode deixar matrícula. Uma falha de auditoria pode produzir `200` sem registro de auditoria.
- **Recomendação** — Tratar as gravações como uma unidade atômica e atualizar o cache após o commit.
- **Transformação planejada** — T05 para extrair o caso de uso, com transação SQLite e T11 para mapear falhas.
- **Validação / contrato** — Induzir falhas controladas em cada etapa em ambiente isolado, verificar rollback e repetir com requisições concorrentes.
- **Confiança / ressalvas** — Alta para as possibilidades de estado parcial. Frequência de falhas em execução não medida.

### [F-007] [HIGH] Exclusão deixa matrículas sem usuário associado (sem AP específico)

- **Arquivo** — `src/AppManager.js:12–16`, `src/AppManager.js:104–115`, `src/AppManager.js:131–137`.
- **Evidência** — O esquema permite `enrollments.user_id` sem vínculo referencial e o `DELETE` remove apenas a linha de usuário. A leitura admite o usuário ausente e retorna `"Unknown"`.
- **Descrição** — O fluxo perde a referência ao aluno da matrícula e conserva os registros financeiros associados.
- **Impacto** — O relatório pode manter valores financeiros e perder a identificação do aluno. O `200` também não distingue exclusão efetiva, ausência do ID e erro de escrita.
- **Recomendação** — Propor exclusão restrita para usuários com matrícula, preservando o histórico financeiro, e mapear o resultado real do `DELETE`.
- **Transformação planejada** — T05 para separar a operação e T11 para mapear ausência, conflito e erro. Aplicar a restrição de forma atômica.
- **Validação / contrato** — Comparar tabelas e relatório para usuário vinculado, usuário sem vínculo, ID inexistente e falha do banco.
- **Confiança / ressalvas** — Alta para a perda de referência. A regra de retenção proposta exige decisão do responsável pelo domínio.

### [F-008] [HIGH] Gerenciador concentra composição, regras, transporte e persistência (AP-01)

- **Arquivo** — `src/app.js:8–10`, `src/AppManager.js:1–25`, `src/AppManager.js:28–78`, `src/AppManager.js:80–137`.
- **Evidência** — O gerenciador abre a conexão, cria esquema e seeds, registra as três rotas, executa SQL, aplica regras e serializa a resposta.
- **Descrição** — Mudanças na matrícula, no pagamento, no relatório ou na exclusão atravessam as mesmas fronteiras do módulo. Decisões do checkout vivem dentro de callbacks HTTP e SQLite.
- **Impacto** — Casos de uso e falhas de persistência ficam difíceis de caracterizar isoladamente. A severidade é HIGH porque o acoplamento é material e, considerado separadamente, tem impacto arquitetural.
- **Recomendação** — Montar dependências no ponto de entrada, separar controladores, casos de uso e acesso a dados.
- **Transformação planejada** — T01, T05 e T06, mantendo a entrada e a stack.
- **Validação / contrato** — Comparar boot, montagem das rotas, respostas e efeitos de cada método e caminho.
- **Confiança / ressalvas** — Alta para o acoplamento; custo de manutenção não quantificado.

### [F-009] [MEDIUM] Consultas N+1 no relatório financeiro (AP-08)

- **Arquivo** — `src/AppManager.js:83–106`, `src/AppManager.js:108–125`.
- **Evidência** — Uma consulta lista os cursos, outra roda por curso e duas consultas adicionais rodam por matrícula.
- **Descrição** — Para `C` cursos e `E` matrículas retornadas, o caminho normal dispara `1 + C + 2E` consultas.
- **Impacto** — O trabalho do banco cresce com a cardinalidade, mesmo para produzir um único relatório.
- **Recomendação** — Buscar dados em lote e agrupar preservando cursos sem alunos e matrículas sem registros relacionados.
- **Transformação planejada** — T08, com seleção de um pagamento por matrícula compatível com a linha de base. Se houver múltiplos pagamentos, a regra de seleção precisa de confirmação antes da troca.
- **Validação / contrato** — Medir consultas e comparar conteúdo, multiplicidade, tratamento de ausências e ordem observada em fixtures isoladas.
- **Confiança / ressalvas** — Alta para a contagem; latência não medida.

### [F-010] [MEDIUM] Checkout aceita tipos incompatíveis com operações posteriores (AP-09)

- **Arquivo** — `src/AppManager.js:28–46`, `src/AppManager.js:66–71`, `src/utils.js:17–22`.
- **Evidência** — A guarda testa presença por truthiness. `card` segue para `startsWith` em callback SQLite e `pwd` pode seguir para `Buffer.from` sem verificação de tipo.
- **Descrição** — Entradas fornecidas pelo cliente podem chegar a operações com pressupostos de tipo que o parser JSON não garante.
- **Impacto** — Entradas incompatíveis podem gerar exceção fora do fluxo de erro HTTP previsto. A disponibilidade do processo após a exceção precisa de observação isolada.
- **Recomendação** — Validar tipos e campos antes de consultar, gravar ou registrar eventos.
- **Transformação planejada** — T09 no limite HTTP, com regras explícitas de compatibilidade.
- **Validação / contrato** — Cobrir corpo ausente, tipos incompatíveis e entradas válidas. Conferir `400` e ausência de gravações.
- **Confiança / ressalvas** — Alta para a lacuna e o caminho de exceção; reinício ou interrupção do serviço não observados.

### [F-011] [MEDIUM] Falhas de leitura recebem respostas inconsistentes (AP-11)

- **Arquivo** — `src/app.js:5–14`, `src/AppManager.js:37–41`, `src/AppManager.js:83–115`.
- **Evidência** — O checkout responde `404` tanto para falha da consulta de curso quanto para ausência. No relatório, a consulta de matrículas usa `enrollments.length` sem tratar `err`; falhas nas leituras seguintes podem aparecer como dados ausentes.
- **Descrição** — A aplicação confunde erros de infraestrutura com inexistência de dados e trata falhas de forma diferente entre consultas.
- **Impacto** — Há caminhos de falso `404`, relatório aparentemente válido com valores substitutos ou exceção em callback.
- **Recomendação** — Propagar falhas de leitura a um middleware de erro e reservar os valores substitutos para ausências efetivas.
- **Transformação planejada** — T11, com fronteira Express registrada após as rotas.
- **Validação / contrato** — Injetar falhas por consulta e distinguir `404`, `500` e substitutos legítimos na resposta `200`.
- **Confiança / ressalvas** — Alta para as decisões de controle de fluxo. Resultado do processo em caso de exceção não observado.

### [F-012] [LOW] Nome público `paid` tem semântica diferente da receita (AP-14)

- **Arquivo** — `src/AppManager.js:106–115`.
- **Evidência** — `revenue` acumula valores com status `PAID`. `students[].paid` copia o valor de qualquer pagamento encontrado.
- **Descrição** — O nome do campo pode levar leitores a interpretar o valor como confirmação de pagamento.
- **Impacto** — Ambiguidade no contrato. Os fluxos inspecionados que efetivamente inserem pagamentos usam `PAID`, portanto a divergência é condicional a outros dados.
- **Recomendação** — Nomear o valor internamente como montante do pagamento e mapeá-lo para o campo público existente.
- **Transformação planejada** — T14 no modelo de leitura e no serializador.
- **Validação / contrato** — Comparar a chave `paid`, seu tipo e seus valores com e sem pagamento e numa fixture com status diferente de `PAID`.
- **Confiança / ressalvas** — Alta para a semântica do código. Presença de outro status nos dados reais não demonstrada.

## Unconfirmed candidates (not counted)

| Candidato | Observação e evidência necessária |
|---|---|
| APIs descontinuadas e vulnerabilidades de dependências | A aplicação chama `express.json()`, APIs de resposta Express, `sqlite3.verbose()`, `Database`, `serialize`, `run`, `get` e `all`. Não há comprovação local de descontinuação dessas chamadas para as versões resolvidas. O lockfile marca dependências transitivas, incluindo `prebuild-install`, `glob` e `tar`, como descontinuadas. Aplicabilidade de vulnerabilidades específicas e caminhos efetivos em instalação ou execução exigem evidência adicional. `src/app.js:1–14`, `src/AppManager.js:1–22`, `src/AppManager.js:28–137`, `package-lock.json:827–831`, `package-lock.json:1569–1573`, `package-lock.json:2025–2035`, `package-lock.json:2113–2117`. |
| Uso de outras credenciais ou dados do seed fora da aplicação | `dbUser`, `dbPass` e `smtpUser` são constantes do módulo. O banco observado abre `:memory:`. O seed preenche `users.pass`. Vínculo com serviço externo, conta real ou autenticação válida requer evidência adicional. `src/utils.js:1–7`, `src/AppManager.js:1–18`. |
| Obrigação de processar pagamentos reais | O código decide localmente o status com base no cartão e grava apenas o resultado aceito. A intenção de integrar um gateway real depende de requisito do produto. `src/AppManager.js:43–55`. |
| Consequência de cache compartilhado e corridas de cadastro | Há escrita em cache de processo e o cadastro faz consulta seguida de inserção sem unicidade de e-mail no esquema. A auditoria observou a estrutura. Vazamento entre requisições, duplicação em execução e impacto dependem do interleaving e dos consumidores. `src/utils.js:9–15`, `src/AppManager.js:12`, `src/AppManager.js:40–41`, `src/AppManager.js:57–75`. |

As consultas rastreadas que recebem valores de requisição usam parâmetros do driver. O SQL de criação de esquema e seeds é fixo. A inspeção não confirmou AP-03 nesses caminhos. `src/AppManager.js:10–21`, `src/AppManager.js:37–40`, `src/AppManager.js:50–69`, `src/AppManager.js:131–134`.

## MVC target and incremental plan

1. **Caracterizar o original.** Capturar boot, esquema e seeds e aplicar a matriz de método e caminho em ambiente descartável com dados sintéticos. Registrar respostas, gravações, auditoria, cache e logs sanitizados.
2. **Separar fronteiras.** Usar `src/app.js` como ponto de composição. Montar rotas Express com controladores pequenos e um middleware de erro após as rotas. Mover regras de checkout, leitura financeira e exclusão para casos de uso e acesso SQLite para módulos de dados. Cobrir F-008 e preparar a validação dos demais.
3. **Corrigir segurança e escrita.** Remover dados sensíveis dos logs, aplicar a política de identidade aprovada, corrigir o armazenamento de senha, tornar o checkout atômico e tratar a exclusão de forma consistente. Cobrir F-001 a F-007 e F-010.
4. **Ajustar relatório e falhas.** Trocar as consultas por leituras em lote, preservar a representação pública e mapear falhas distinguindo ausências e indisponibilidade. Cobrir F-009, F-011 e F-012. Executar a matriz completa e reauditar todos os IDs.

## Risks, approved-scope proposal and expected contract changes

**Escopo proposto para aprovação:** F-001 a F-012, limitado à aplicação auditada e aos testes e evidências da refatoração. As três combinações de método e caminho permanecem. O boot continua via `npm start`, com SQLite em memória e porta padrão 3000. A decisão local de pagamento permanece no escopo proposto. A Fase 3 depende de uma política de identidade aprovada e de um mecanismo de identidade confiável disponível no ambiente isolado. Os controles de acesso representam mudança intencional do contrato.

| Área | Desvio de contrato proposto |
|---|---|
| Acesso a relatório e exclusão | Retornar `401` texto `"Não autenticado"` para identidade ausente ou inválida e `403` texto `"Acesso negado"` para identidade sem a permissão administrativa da operação. |
| Checkout de conta existente | Retornar os mesmos `401` e `403` para identidade ausente ou inválida e para identidade válida vinculada a outra conta, respectivamente. A restrição incide quando a busca por e-mail encontra uma conta. |
| Validação do checkout | Retornar `400` texto `"Bad Request"` para corpo incompatível, `usr`, `eml` ou `card` fora do tipo string não vazia e `c_id` fora do formato de inteiro positivo. Aceitar inteiro JSON ou sua representação decimal em string. Exigir `pwd` como string não vazia para criar conta. Os nomes `usr`, `eml`, `pwd`, `c_id` e `card` permanecem. |
| Resultado e efeitos do checkout | Preservar `200` JSON `{msg: "Sucesso", enrollment_id}` e `400` texto `"Pagamento recusado"`. Em recusa ou falha de escrita, não deixar novas linhas em `users`, `enrollments`, `payments` ou `audit_logs`, nem atualizar o cache. Em sucesso, confirmar as gravações antes do cache e do `200`. O armazenamento interno de `users.pass` muda para a nova derivação. |
| Falhas de checkout e relatório | Usar `500` texto `"Erro DB"` para falhas de persistência do checkout e de leitura do relatório. Isso substitui a classificação incorreta da falha de busca de curso como `404`, os textos de erro específicos de escrita e a possibilidade de `200` quando falha a auditoria. Preservar `"Curso não encontrado"` no `404` de curso ausente ou inativo. |
| Relatório autorizado | Preservar `{course, revenue, students}` e `{student, paid}`, incluindo valores substitutos por ausência legítima. Comparar a ordem na linha de base e manter a ordem observável quando ela for estável. Qualquer regra nova de ordenação ou seleção entre vários pagamentos requer confirmação. |
| Exclusão autorizada | `200` texto `"Usuário deletado"` ao excluir usuário sem matrículas, `404` texto `"Usuário não encontrado"` para ID inexistente, `409` texto `"Usuário possui matrículas"` quando houver vínculo e `500` texto `"Erro DB"` em falha. Em `409`, conservar usuário, matrículas, pagamentos e auditoria. |
| Logs | Remover cartão e chave do evento de processamento. Usar somente metadados operacionais sem esses valores. |

Os principais riscos de regressão estão na seleção de pagamentos e na ordem do relatório, no isolamento de transações concorrentes sobre a conexão SQLite e no uso de fixtures antigas com credenciais legadas. As rotas protegidas dependem da integração de identidade aprovada. A política de retenção proposta restringe exclusões que hoje seriam aceitas.

## Validation plan

- **Gate inicial:** confirmar o snapshot e o subconjunto aprovado, revisar `npm start` e o ciclo de instalação do driver nativo, e preparar porta, dados e identidade isolados. Se o boot original ou a linha de base obrigatória não puder ser observado, registrar `BLOCKED` antes de implementar.
- **Linha de base:** registrar boot real e um caso válido para cada método e caminho, com status, representação e efeitos. Cobrir checkout aceito, recusado, curso ausente ou inativo, conta nova e existente, relatório com curso vazio e exclusão com e sem vínculo. Usar requisições e credenciais sintéticas.
- **Por lote:** verificar diff, repetir os cenários afetados e testar autorização, validação, logs sanitizados, derivação de senha, integridade da exclusão, rollback de cada etapa e concorrência. Comparar o relatório e a quantidade de consultas com cardinalidades diferentes.
- **Validação final:** executar verificações aplicáveis, boot real e matriz HTTP original. Registrar comando, revisão, ambiente, código de saída e resultado. Reauditar F-001 a F-012 e registrar a disposição de cada achado. A aprovação dos desvios de contrato deve constar da evidência.
- **Destino previsto:** salvar o relatório original em `../reports/audit-project-2.md` somente após aprovação da Fase 3 e confirmação de acesso ao destino. A localização das evidências de validação fica sujeita à aprovação separada.

## Decision requested

**Status: `AWAITING_APPROVAL`.**

Você aprova a Fase 3 para este projeto, com o escopo, o plano e as mudanças de contrato apresentados?
