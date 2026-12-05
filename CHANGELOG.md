# Changelog

As mudanças relevantes do projeto são registradas neste arquivo. O formato segue [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) e o versionamento segue [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Harness de engenharia com retomada por checkpoint, julgamento separado e gates de execução e release.

## [1.0.0] - 2026-12-05

### Added

- Importação íntegra dos três projetos legados em um monorepo com aplicações independentes.
- Especificação, planos M0–M6 e ADR de organização do monorepo, isolamento de contexto e distribuição futura da skill.
- Política obrigatória de commits atômicos, Conventional Commits, Semantic Versioning e Release Quality Gate em `AGENTS.md` e na especificação.
- Registro de mudanças do projeto neste changelog.

### Changed

- Configuração de `origin` para desenvolvimento autoral, `mba` para entrega e `upstream` para consulta. A sincronização definitiva ficou reservada a M6, com ensaio e conferência de equivalência antes da publicação.
- Instruções de governança em inglês no `AGENTS.md`, com referências sob demanda para execução das milestones, isolamento, aprovação humana e validação.
