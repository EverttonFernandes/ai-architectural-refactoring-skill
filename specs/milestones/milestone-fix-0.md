# Correção de M0 — Confirmar o fork oficial

**Status:** PASS em 2026-12-05. **Veredito de M0:** APPROVED.

## Causa e correção

O remote `origin` havia sido associado ao nome de um repositório público autoral que a API classificava como independente. Após o usuário renomear o autoral e criar o fork oficial, o checkout existente foi configurado com três remotes.

| Remote | Repositório | Uso |
|---|---|---|
| `origin` | `EverttonFernandes/ai-architectural-refactoring-skill` | Desenvolvimento autoral |
| `mba` | `EverttonFernandes/mba-ia-refactor-projects-skill` | Entrega do MBA |
| `upstream` | `devfullcycle/mba-ia-refactor-projects-skill` | Referência oficial |

## Critérios e evidências

| Critério | Estado | Evidência |
|---|---|---|
| Fork público oficial | PASS | API `GET /repos/EverttonFernandes/mba-ia-refactor-projects-skill` retornou `private=false`, `fork=true` e `parent.full_name=devfullcycle/mba-ia-refactor-projects-skill`. |
| Checkout preservado e remotes configurados | PASS | `git remote -v` confirmou as três URLs. `main` manteve HEAD `d3ea7c40525b50ff7e46c090a1ce7712bd64f88cc8ed53a16cc893f1957adc92` e rastreamento `origin/main`. Índice, branches locais, tags e lista de alterações conferidos antes e depois. |
| Linhagens identificadas | PASS | `rev-list --left-right --count main...origin/main` retornou `0 0`. Em Git bare SHA-1, `mba/main...upstream/main` também retornou `0 0` e `merge-base` confirmou `6d1ce6248c3e956801010a89d8bdaab48029bf30`. Os dois históricos têm raízes independentes. |
| Estratégia segura definida | PASS | Fetch direto de `mba` e `upstream` retornou `mismatched algorithms: client sha256; server sha1`. A verificação foi concluída em Git bare temporário sem checkout. O ADR prevê transferência por diffs revisados para uma branch descendente de `mba/main`, com rastreabilidade dos commits e publicação autorizada. |
| Gate completo de M0 reexecutado | PASS | Dez critérios em PASS. Revisão documental, links, R01–R18, raiz Git única, independência estática e 30 caminhos/modos/blobs verificados. Nenhuma alteração no legado, commit, tag, merge, rebase ou push. |

A futura entrega SHA-1 depende de autorização e nova verificação da base. O próximo marco exige autorização explícita. [Gate de M0](milestone-0.md) · [ADR-0001](../adr/0001-monorepo-com-aplicacoes-independentes.md).
