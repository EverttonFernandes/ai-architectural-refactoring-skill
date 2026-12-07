# Changelog

As mudanças relevantes do projeto são registradas neste arquivo. O formato segue [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) e o versionamento segue [Semantic Versioning](https://semver.org/).

## [Unreleased]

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
