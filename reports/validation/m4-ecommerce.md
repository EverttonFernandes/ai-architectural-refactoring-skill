# M4 — Validação de ecommerce-api-legacy

[A auditoria original](../audit-project-2.md) foi produzida pela skill canônica `v1.2.0` na revisão `33dc2d134a016fbcf23ba192f179b38131002d6af1fc498d2b684b6aee795bf3`. Snapshot SHA-256 `a7fa79a6c4ed4ed137db7b7f892878c63b98308e0a57dc221a98c8d41fcb7207`.

## Autorização e ambiente

- A análise usou 7 arquivos do alvo e 15 arquivos da skill, em uma sessão isolada e somente leitura. O recibo `phase3-chat-approval.json` preserva a aprovação humana da Fase 3 e a checagem pós-pausa, sem dados sensíveis. A auditoria foi gravada após a aprovação e antes da alteração do código.
- Node.js 24.22.3, npm 11.6.2, Express 4.22.1 e sqlite3 5.1.7 com SQLite 3.44.2. O lockfile existente permanece como fonte de resolução. O script de instalação nativo de sqlite3 foi identificado após `npm ci --ignore-scripts` em cópia descartável. A instalação foi completada de forma dirigida com `npm rebuild sqlite3`. A instalação emitiu DEP0176 pela chamada a `fs.R_OK` em `prebuild-install/download.js:21`. A chamada é transitiva e ocorre na instalação, fora da API. O boot e a matriz passaram. O escopo F-001 a F-012 preserva a árvore de dependências.
- A matriz inicia o entry point real em um processo filho. Um adaptador de teste reserva porta dinâmica no loopback. Em seguida, a matriz executa as mesmas rotas com fixtures sintéticas e confere o SQLite em memória. O Harness registra comando, snapshot, código de saída e SHA-256 do log.
- O diretório da skill foi copiado por caminho e conteúdo para o alvo. Os 15 arquivos locais coincidem com os da skill canônica e da cópia usada na auditoria.

## Contratos HTTP e efeitos

O [script da matriz](m4-http-contracts.cjs) recebe o caminho da aplicação com dependências instaladas e o modo `baseline` ou `final`. Ele valida as três rotas e a inicialização HTTP. A suíte do projeto roda com `npm test`.

| Método e rota | Baseline | Candidato | Evidência de contrato e efeito |
|---|---|---|---|
| POST `/api/checkout` | 200 para checkout aceito, 400 para entrada ausente ou recusa, 404 para curso ausente/inativo | 200, 400 e 404 preservados nas situações equivalentes. 401 se a conta existir e a senha não for comprovada | Preserva o corpo JSON `{msg, enrollment_id}`, `c_id` inteiro ou string decimal e as mensagens públicas de recusa e curso ausente. A recusa e falhas de escrita já não deixam linhas parciais. A senha explícita é necessária no cadastro. |
| GET `/api/admin/financial-report` | 200 público | 200 autorizado, 401 para credencial ausente/inválida e 403 para credencial sem permissão | Mantém `{course, revenue, students}` e `{student, paid}`. `paid` recebe o valor do pagamento encontrado, inclusive quando o status difere de `PAID`, ou zero na ausência. A receita soma somente pagamentos `PAID`. |
| DELETE `/api/users/:id` | 200 para ID removido, inexistente ou com vínculo. A remoção deixa matrículas e pagamentos | 200 com texto `Usuário deletado` para usuário sem matrículas, 404 para inexistente, 409 com vínculos, 401/403 por acesso, 500 em falha do banco | Usuário com vínculo e histórico financeiro permanecem em caso de conflito. Exclusões sem vínculo removem exclusivamente a linha correspondente. |

Na fixture com mais de um pagamento para a mesma matrícula, o SQLite original retornou o registro de menor ID. O candidato mantém esse resultado nessa fixture e a aplicação continua gravando um pagamento por checkout realizado. A ordenação dos cursos variou entre chamadas de baseline com os mesmos dados. A API continua sem contrato de ordenação.

O catálogo e o pagamento de demonstração continuam disponíveis no boot. O registro de demonstração não tem identificador de login nem senha. A emissão de cartão e chave foi eliminada dos logs. A configuração substitui valores fixos por credenciais administrativas externas de permissões distintas.

## Validações intermediárias

- Após a separação de camadas, o boot e 17 verificações HTTP passaram. A matriz mediu efeitos no SQLite e ausência de cartão no log.
- Após a revisão do tratamento de erros e a adição de regressões, 11 testes passaram. A suíte cobre as quatro etapas transacionais, concorrência, leitura em lote, autorização, senhas e validação.
- O gate final reaplica a matriz ao original e ao candidato e reexecuta a suíte completa. Os recibos do Harness preservam os resultados por revisão.

## Reauditoria

| Finding | Classificação | Tratamento e evidência |
|---|---|---|
| F-001 | FIXED | Cartão e chave fora de logs. Matriz e teste de recusa cobrindo ausência do valor sintético no log. |
| F-002 | FIXED | Permissão de exclusão verificada antes de acessar dados. Matriz e regressão de permissões separadas. |
| F-003 | FIXED | Permissão de leitura restrita ao token de relatório. Matriz com 200, 401 e 403. |
| F-004 | FIXED | A senha precisa corresponder à conta selecionada por e-mail antes de gravar. Regressão de titularidade e contagem do SQLite. |
| F-005 | FIXED | Hash scrypt com sais individuais, senha explícita e seed sem credenciais. Teste de derivação e ausência de hash na representação. |
| F-006 | FIXED | Checkout com gravações dentro de uma transação e fila exclusiva na conexão. Testes de falha em usuário, matrícula, pagamento e auditoria. |
| F-007 | FIXED | Restrição referencial e exclusão transacional com status de ausência e conflito. Matriz e concorrência com `PRAGMA foreign_key_check`. |
| F-008 | FIXED | `app.js` compõe configuração e módulos de rotas, controladores, credenciais, modelos e acesso ao SQLite. Boot e matriz. |
| F-009 | FIXED | Consulta em lote com uma execução SQL. Teste de contagem, cursos vazios e pagamentos múltiplos de fixture. |
| F-010 | FIXED | Guarda de forma e tipos antes de acessar SQLite. Testes de entrada inválida, curso ausente e dados válidos. |
| F-011 | FIXED | Falhas de leitura e escrita propagadas a um middleware sanitizado. Testes de 500 e preservação de 404 legítimo. |
| F-012 | FIXED | O nome interno `payment_amount` é mapeado para `students[].paid`. Teste independente de valor `DENIED`, soma `PAID` e pagamento ausente. |
