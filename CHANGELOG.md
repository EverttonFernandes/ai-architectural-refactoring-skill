# Changelog

As mudanças relevantes do projeto são registradas neste arquivo. O formato segue [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) e o versionamento segue [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.5.0] - 2026-12-07

### Added
- Primeira entrega validada de `task-manager-api`, com cópia integral da skill `refactor-arch`, auditoria de 12 achados, matriz de 22 operações HTTP e 14 testes de regressão.
- Comandos locais para provisionar administradores e redefinir senhas de contas legadas. A redefinição preserva IDs, papéis e vínculos.

### Changed

- API Flask com fábrica de aplicação, configuração por ambiente, controladores separados e tratamento centralizado de erros.
- O seed grava dados sintéticos em um arquivo SQLite novo em uma única transação e recusa caminhos existentes. O envio SMTP é opcional e usa configuração por ambiente.

### Security

- Login com token Bearer assinado e expiração. A API aplica permissões por papel e titularidade nas tarefas, contas, categorias e relatórios. Respostas de usuário omitem senhas e o catálogo público omite contagens de tarefas.
- Senhas novas usam scrypt com sal individual. Contas legadas com hash MD5 exigem redefinição local antes do login.
- Os logs de acesso registram o status HTTP sem parâmetros de busca ou dados de autenticação. Erros internos retornam uma resposta genérica.

## [1.4.0] - 2026-12-07

### Added

- Primeira entrega validada de `ecommerce-api-legacy`, com cópia integral da skill `refactor-arch`, auditoria de 12 achados, matriz das três rotas HTTP e 11 testes de regressão.
- Configuração por ambiente para a porta e as credenciais administrativas de leitura e exclusão.

### Changed

- API Express organizada em rotas, controladores, modelos e acesso ao SQLite, com tratamento centralizado de erros.
- Checkout exige senha explícita e comprovação da senha para contas existentes. A exclusão retorna 404 para usuários ausentes e 409 para usuários com matrículas.
- Relatório financeiro consulta os dados em lote, mantendo o formato das respostas e a semântica de `students[].paid`.

### Fixed

- Checkout grava usuário, matrícula, pagamento e auditoria de forma transacional. A exclusão protege vínculos e o histórico financeiro.

### Security

- Relatório financeiro e exclusão de usuários exigem credenciais Bearer com permissões distintas. A API armazena senhas com scrypt e sal individual. Dados de cartão e segredos saíram dos logs.

## [1.3.0] - 2026-12-07

### Added

- Auditoria de `code-smells-project`, com 13 achados, matriz de 19 operações HTTP e nove testes de regressão para validar a refatoração.
- Migração explícita do SQLite legado com backup, conversão de senhas para hash e rotação das credenciais administrativas legadas.

### Changed

- API Flask de e-commerce com configuração externa, fábrica da aplicação e separação entre rotas, controladores e persistência.
- O reset do banco exige autenticação HTTP Basic e papel de administrador persistido. O processamento de pedidos valida a demanda agregada e atualiza estoque e pedido na mesma transação.

### Security

- Desativada a consulta SQL genérica administrativa com resposta HTTP 410. Consultas da aplicação passaram a usar parâmetros.
- Respostas de usuários e de saúde omitem credenciais e configuração interna. A inicialização deixou de criar contas fixas, e os erros internos recebem resposta genérica.

## [1.2.0] - 2026-12-06

### Added

- Skill canônica `refactor-arch` com análise de arquitetura, auditoria e refatoração MVC sujeita a aprovação humana.
- Catálogo de 14 padrões, playbook com 14 transformações e suite de eval com fixtures isoladas.

### Fixed

- Persistência privada de evidências do harness por SHA-256, incluindo saídas parciais de checks interrompidos.
- Contabilização de tempo ativo e recuperação de interrupções sem liberar a execução enquanto o worker anterior estiver ativo.
- Isolamento das fixtures da suíte do harness em relação aos recibos de manutenção do checkpoint real.

## [1.1.0] - 2026-12-05

### Added

- Harness de engenharia com retomada por checkpoint, julgamento separado e gates de execução e release.
- Análise estática assistida de 25 achados nos três projetos legados, com baseline rastreável e confirmação humana.

### Fixed

- Cálculo do prazo do harness em submissões e correções, com regressão de expiração.
- Separação do julgamento de manutenção e do candidato da milestone, com retomada pelo checkpoint e delegação automática em contexto independente.

## [1.0.0] - 2026-12-05

### Added

- Importação íntegra dos três projetos legados em um monorepo com aplicações independentes.
- Especificação, planos M0–M6 e ADR de organização do monorepo, isolamento de contexto e distribuição futura da skill.
- Política obrigatória de commits atômicos, Conventional Commits, Semantic Versioning e Release Quality Gate em `AGENTS.md` e na especificação.
- Registro de mudanças do projeto neste changelog.

### Changed

- Configuração de `origin` para desenvolvimento autoral, `mba` para entrega e `upstream` para consulta. A sincronização definitiva ficou reservada a M6, com ensaio e conferência de equivalência antes da publicação.
- Instruções de governança em inglês no `AGENTS.md`, com referências sob demanda para execução das milestones, isolamento, aprovação humana e validação.
