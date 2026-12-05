# M0 — Foundation

**Veredito: APPROVED. Milestone concluída em 2026-12-05.** O responsável humano aprovou formalmente a fundação e autorizou a consolidação da `v1.0.0`, com publicação exclusiva no remote `origin`.

## Objetivo, entradas e arquivos

Identificar o checkout, o snapshot legado e o ambiente, preparar as aplicações originais e estabelecer os gates seguintes. Entradas lidas integralmente: [enunciado](../challenge.md), [especificação](../spec.md) e planos M0–M6. O enunciado foi preservado e a especificação recebeu a revisão arquitetural autorizada. Entregas de M0: três diretórios originais, `reports/.gitkeep`, planos reconciliados, [ADR-0001](../adr/0001-monorepo-com-aplicacoes-independentes.md) e [registro da correção](milestone-fix-0.md).

## Tarefas e critérios de aceite

1. Confirmar root, revisão, os três remotes e o fork em `mba` com Git e metadados do GitHub.
2. Importar apenas os três diretórios declarados na revisão oficial e verificar integridade.
3. Inspecionar limites de aplicação, dependências e entry points sem executar os projetos.
4. Revisar a especificação e os planos, registrar o ADR e aplicar o gate.


| Critério | Requisito | Estado | Evidência |
|---|---|---|---|
| Presença dos três legados originais | R01, R06, R16 | PASS | 6, 7 e 17 arquivos presentes nos roots esperados, com os inventários do upstream conferidos. |
| Organização do monorepo | R12, R13, R18 | PASS | Os três roots resolvem para o mesmo Git, sem Git aninhado ou submodules. `specs/`, `reports/` e README na raiz. |
| Ausência de acoplamento entre aplicações | R06, R18 | PASS | Revisão estática de manifests, imports, entry points e persistência. Nenhum vínculo entre as aplicações identificado. |
| Preservação integral do código legado | R16, R18 | PASS | Todos os 30 caminhos, modos e blobs conferem com a revisão oficial. |
| Cobertura obrigatória do desafio | R01–R14 | PASS | M1–M6 cobrem distribuição da revisão manual, skill, três fases e execuções, checklists, relatórios, README e entrega em fork. |
| Coerência e rastreabilidade dos planos | R01–R18 | PASS | Planos com dependências, entregáveis e critérios verificáveis. M3–M5 conciliam a contagem de arquivos efetivamente analisados e M6 valida os três checklists. |
| Isolamento de contexto | R08, R15, R17, R18 | PASS | Spec §3, ADR e M2–M6 separam root operacional, referências por necessidade, gabarito, julgamento e destino autorizado de relatório. |
| Reutilização e agnosticidade | R02–R06, R12, R15, R17 | PASS | Cópia canônica e duas réplicas byte a byte, descoberta dinâmica e verificação E10/E13 previstas. |
| Ausência de implementação e refatoração antecipadas | R18 | PASS | Sem diff sobre README rastreado, nenhuma skill, nenhum relatório de execução e legado idêntico. |
| Fork público do original | R14 | PASS | API do GitHub para `mba` retornou `private=false`, `fork=true` e `parent.full_name=devfullcycle/mba-ia-refactor-projects-skill`. A comparação SHA-1 confirmou a mesma ponta para `mba/main` e `upstream/main`. |

## Evidência local e remota

- Root confirmado por `git rev-parse --show-toplevel`: `/home/everton/projetosPessoais/mba-ia-refactor-projects-skill`.
- A branch `main` acompanha `origin/main`. HEAD local e HEAD publicado do origin: `d3ea7c40525b50ff7e46c090a1ce7712bd64f88cc8ed53a16cc893f1957adc92`. Árvore local: `543e0eb352a83c2fdf20c4aac76112ec5a5b9518c07984be971ac6f09d15a720`.
- `git ls-tree HEAD` e `git ls-files --stage` listaram somente `README.md`. `git status --porcelain=v1 --untracked-files=all` listou inicialmente as duas especificações fora do índice. Os três diretórios estavam ausentes antes da importação. Ao fim de M0, estão presentes no working tree, ainda fora do índice.
- Os três remotes públicos foram verificados. `origin` é [autoral](https://github.com/EverttonFernandes/ai-architectural-refactoring-skill), `mba` é o [fork oficial](https://github.com/EverttonFernandes/mba-ia-refactor-projects-skill) e `upstream` é a [referência da Full Cycle](https://github.com/devfullcycle/mba-ia-refactor-projects-skill). As branches padrão são `main`. `mba/main` e `upstream/main` apontam para `6d1ce6248c3e956801010a89d8bdaab48029bf30`, árvore `9440fc69c069349c69c7ea02fc912896a8298c4e`.
- Inventário por `git ls-tree -r --name-only HEAD <projeto>` e versões declaradas por `git show HEAD:<manifest>` na cópia temporária. As contagens incluem documentação e manifests e representam arquivos rastreados.

| Projeto upstream | Estrutura observada | Manifest |
|---|---|---|
| `code-smells-project` | 6 arquivos. `app.py`, `controllers.py`, `models.py`, `database.py` | Flask 3.1.1, Flask-CORS 5.0.1 |
| `ecommerce-api-legacy` | 7 arquivos. `src/app.js`, `src/AppManager.js`, `src/utils.js`, `api.http`, lockfile | Express ^4.18.2, sqlite3 ^5.1.6, `npm start` usa `node src/app.js` |
| `task-manager-api` | 17 arquivos. `app.py`, `database.py`, `seed.py`, `models/`, `routes/`, `services/`, `utils/` | Flask 3.0.0, Flask-SQLAlchemy 3.1.1, Flask-CORS 4.0.0, Marshmallow 3.20.1, Requests 2.31.0, python-dotenv 1.0.0 |

A importação usou `git archive` da revisão oficial, restrito aos três diretórios, a partir de clone temporário sem checkout. O destino foi validado antes da cópia. A verificação comparou a lista completa e modos obtidos por `git ls-tree -rz` e os blobs com `git hash-object --no-filters` no contexto do Git upstream (SHA-1). O Git local usa SHA-256. As subárvores oficiais são:

| Projeto | Tree upstream |
|---|---|
| `code-smells-project` | `2a6dd2e631dbd7d1266664d13fd2d0afb0dce3c9` |
| `ecommerce-api-legacy` | `a24d7a58b0b1fdd3b57a456a576aff7069a15f22` |
| `task-manager-api` | `028909091b9c8f44b47add85549d1ae4aa1930a3` |

A verificação estática examinou 24 arquivos de código e manifests e revisou imports e configuração de persistência. Cada aplicação tem seu próprio manifest e entry point. A persistência é local a cada app: `loja.db`, SQLite em memória e `tasks.db`, respectivamente. Os dois Flask declaram porta 5000. Executá-los em momentos ou ambientes separados preserva os entry points originais. Após configurar os remotes, a checagem foi reexecutada contra `upstream/main` usando Git bare SHA-1 sem checkout. O índice, as refs locais de branches e tags e a lista de alterações permaneceram iguais. A evidência deste gate é estrutural. Testes e boot pertencem a M3–M5.

### Ambiente observado

| Comando | Resultado |
|---|---|
| `git --version` | 2.53.0 |
| `codex --version`, `codex login status` | 0.174.0-alpha.17, sessão autenticada via ChatGPT |
| `python3 --version`, import de `sqlite3` e `venv` | Python 3.14.4, SQLite 3.46.1 e módulo venv importável |
| `python3 -m ensurepip --version`, `command -v uv pip3` | ensurepip ausente, uv e pip3 fora do PATH. Setup Python e compatibilidade das dependências ainda sem validação. |
| `type -a node npm nodejs` | Nenhum dos comandos localizado. Impede a validação Express neste ambiente. |

A documentação oficial confirma `.agents/skills/`, invocação explícita com `$` ou `/skills`, política `allow_implicit_invocation: false` e frontmatter com `name` e `description`. M2 deverá verificar descoberta efetiva na instalação usada. O roteamento por fase e condição de §3.3 orienta o plano. [Codex Build skills](https://learn.chatgpt.com/docs/build-skills), [Agent Skills Specification](https://agentskills.io/specification).

### Integridade das entradas

```text
965cdf05ff415f4b621e272fa1b5aa645585776854c8c0cc01ea11263ab610b1  README.md
f2d9a7887f9a83e7eebc57396cb885d758c8536057cd8a1aca7a2cd24f3bd0f2  specs/challenge.md
5cd2aa731e2406e1ae47626538627a747945f46fcb9116c400df43c16dd812c3  specs/spec.md
```

## Governança e gate de release

**Versão aprovada:** `v1.0.0`. A aprovação humana explícita foi registrada em 2026-12-05 nesta milestone. O parecer técnico APPROVED e o estado de preparação READY são as evidências de entrada do fechamento.

| Critério adicional da fundação | Evidência |
|---|---|
| Política obrigatória de commits e SemVer documentada | [AGENTS.md](../../AGENTS.md) e [especificação §9.1](../spec.md#91-governança-git-e-release-quality-gate). |
| Gate de release rastreável nos sete marcos | M0–M6 declaram a versão prevista e remetem aos oito critérios comuns. |
| Changelog inicial coerente com as mudanças efetivas | [CHANGELOG.md](../../CHANGELOG.md) com mudanças em `Unreleased`. A entrada datada depende do fechamento autorizado. |
| Escopo de M0 preservado | Validação documental e conferência de Git aplicáveis. Evals da skill e testes de runtime das aplicações pertencem aos marcos posteriores. |

Antes de etiquetar, registrar a revisão candidata e revalidar os oito itens do gate, incluindo o parecer independente sobre a revisão candidata, a aprovação humana e o changelog. Após a autorização, fechar a entrada `1.0.0`, criar um commit de release se necessário e aplicar a tag anotada `v1.0.0` ao commit final aprovado.

## Revisão final da fundação

**Veredito técnico:** APPROVED. A revisão da fundação determinou que a preparação da `v1.0.0` estava READY. O responsável humano aprovou o fechamento após esse parecer, mantendo M1 sujeita a autorização própria.

| Critério | Estado | Evidência |
|---|---|---|
| Requisitos obrigatórios | PASS | R01–R18 cobertos pelos gates de M1–M6. M0 entrega a fundação. As evidências de execução da skill e das aplicações pertencem aos marcos correspondentes. |
| Coerência documental | PASS | Enunciado preservado por hash, especificação, ADR e milestones alinhados. Links de governança, versões previstas e gates conferidos. |
| Integridade do legado | PASS | Comparação com `6d1ce6248c3e956801010a89d8bdaab48029bf30`: 30 caminhos, modos e blobs idênticos. |
| Remotes | PASS | `git remote -v` e rastreamento de `main` confirmam `origin` autoral, `mba` de entrega e `upstream` de referência. |
| Fork público | PASS | API confirmou `private=false`, `fork=true` e parent Full Cycle. As pontas oficiais consultadas coincidem. |
| Governança em AGENTS.md | PASS | Instruções em inglês, referências sob demanda e governança externa à skill. |
| Conventional Commits | PASS | Política e proposta de commits atômicos em português verificadas. O commit inicial é histórico anterior à política. Conferir os commits efetivos antes da tag. |
| SemVer | PASS | Previsões M0–M6 coerentes e `v1.0.0` ausente no Git local e nos três remotes consultados. |
| Changelog | PASS | `Unreleased` descreve somente mudanças efetivas. Fechar a seção datada após autorização. |
| Estratégia de sincronização | PASS | Spec, ADR e M6 reservam a entrega para M6. Gate exige ensaio local SHA-1, ancestralidade, mapeamento e equivalência antes da publicação. |
| Isolamento de contexto | PASS | Aplicações sem referências cruzadas identificadas. Política limita o corpus e mantém gabaritos e relatórios prévios separados. |
| Quality Gates bloqueantes | PASS | Revisão independente, testes e evals aplicáveis, evidências e autorização humana são condições de aceite. |
| Ausência de implementação antecipada | PASS | Legados íntegros, nenhum `SKILL.md` nem resultados de auditoria gerados. M1 não iniciada. |
| Higiene da candidata | PASS | Entre 45 arquivos candidatos, nenhum artefato de runtime ou assinatura conhecida de credencial foi identificado. Literais hardcoded de demonstração pertencem ao snapshot oficial e permanecem preservados. A varredura estática não testa credenciais em serviços externos. |

A lista candidata exclui `.mypy_cache/` e deve continuar excluindo caches, dependências instaladas, ambientes virtuais, arquivos de ambiente, bancos, logs e credenciais. O cache local já é ignorado pelo Git. Revisar os caminhos ao preparar o índice.

### Proposta de commits

1. `chore(foundation): importar os três projetos legados oficiais` para os três diretórios legados.
2. `docs(foundation): registrar arquitetura e governança do monorepo` para `AGENTS.md`, `specs/` e `reports/.gitkeep`.
3. `chore(release): consolidar a fundação na versão 1.0.0` para o changelog datado, quando o gate for concluído e o fechamento autorizado.

A revisão técnica antecedeu os commits, a tag e o push. Durante o fechamento autorizado, conferir os diffs, as mensagens, o changelog e o alvo da tag anotada.

## Riscos, bloqueios e decisão pendente

- O checkout SHA-256 e os remotes oficiais SHA-1 não negociam fetch direto. A confirmação de M0 usou Git bare SHA-1. A futura transferência por diffs de entrega segue o ADR e requer revisão e autorização. [Evidências da correção](milestone-fix-0.md).
- Preparar Node.js/npm compatíveis antes da execução do projeto 2. Verificar o ambiente Python isolado e as dependências fixadas antes dos projetos 1 e 3. Essas lacunas dizem respeito aos testes de runtime, enquanto M1 exige leitura estática da fonte original.
- Aguardar autorização expressa antes de iniciar a análise manual e validar suas evidências com o estudante.

## Planos e rastreabilidade

| Marco | Requisitos com entregas previstas |
|---|---|
| [M1 — Manual Analysis](milestone-1.md) | R01, R11, R13, R16–R18 |
| [M2 — Skill Design & Build](milestone-2.md) | R02–R05, R08, R15–R18 |
| [M3 — Project 1](milestone-3.md) | R06–R11, R13–R14, R16–R18 |
| [M4 — Project 2](milestone-4.md) | R06–R14, R16–R18 |
| [M5 — Project 3](milestone-5.md) | R06–R14, R16–R18 |
| [M6 — Final Judge & Delivery](milestone-6.md) | R01–R18 |
