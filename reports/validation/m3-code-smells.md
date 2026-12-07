# M3 — Validação de code-smells-project

Relatório histórico da Fase 2: [audit-project-1.md](../audit-project-1.md). Fonte original `33dc2d134a016fbcf23ba192f179b38131002d6af1fc498d2b684b6aee795bf3`. Snapshot SHA-256 `73578c900d635646c924ca596a2de90cbd691f4e55e185853e19149756378253`. Skill `v1.2.0`.

## Autorização e ambiente

- As Fases 1 e 2 ocorreram em modo leitura. A checagem comparou 6 arquivos do alvo e 15 da skill com o manifesto original e confirmou o alvo e os relatórios sem alterações antes da confirmação humana.
- Em 2026-12-07, o responsável confirmou a Fase 3 para o snapshot acima, os 13 findings, a gravação do relatório, os contratos HTTP ajustados, o reset com papel persistido e a migração em cópia descartável. O checkpoint registra a autorização no evento de desbloqueio de M3.
- As execuções usam Python 3.14.4, Flask 3.1.1, Flask-CORS 5.0.1 e SQLite isolado. A matriz inicia um processo Flask em loopback, em porta dinâmica. Os testes de migração usam dados sintéticos. Nenhum banco de uso real foi aberto ou migrado.
- O Harness preserva os logs por SHA-256 no diretório de evidências do Git. Comandos, revisão candidata e códigos de saída ficam nos registros dos checks de M3. Os logs da matriz registram métodos, status e chaves de resposta, sem gravar senhas, hashes, dados de contas ou configuração interna.

## Matriz HTTP

Use [m3-http-contracts.py](m3-http-contracts.py) com um interpretador que tenha as dependências do projeto. O primeiro argumento é o root da cópia da aplicação. O segundo é `baseline` ou `final`.

| Método e rota | Original | Candidato | Aspecto verificado |
|---|---:|---:|---|
| GET `/` | 200 | 200 | Mensagem, versão da API e mapa público |
| GET `/health` | 200 | 200 | Status e contagens. Campos de configuração interna retirados |
| GET `/produtos` | 200 | 200 | Lista com catálogo inicial |
| GET `/produtos/busca` | 200 | 200 | Combinação de termo, categoria e preço |
| GET `/produtos/<id>` | 200/404 | 200/404 | Schema do produto, estoque e ausência |
| POST `/produtos` | 201 | 201 | ID criado e consulta posterior |
| PUT `/produtos/<id>` | 200 | 200 | Preço usado pelo pedido |
| DELETE `/produtos/<id>` | 200 | 200 | Produto removido. Pedido preserva fallback do nome |
| GET `/usuarios` | 200 | 200 | Lista. Campo `senha` retirado |
| GET `/usuarios/<id>` | 200/404 | 200/404 | Detalhe sem senha. Resposta de ausência contém apenas `erro` |
| POST `/usuarios` | 201 | 201 | Criação com papel cliente |
| POST `/login` | 200 | 200 | Identidade e papel do usuário |
| POST `/pedidos` | 201 | 201 | Itens repetidos válidos, total e baixa em estoque |
| GET `/pedidos` | 200 | 200 | Pedido agrupado com itens na ordem original |
| GET `/pedidos/usuario/<usuario_id>` | 200 | 200 | Mesma representação filtrada por usuário |
| PUT `/pedidos/<pedido_id>/status` | 200 | 200 | Estado refletido no relatório de vendas |
| GET `/relatorios/vendas` | 200 | 200 | Totais, ticket médio e quantidades por estado |
| POST `/admin/query` | 200 | 410 | Operação SQL genérica desativada |
| POST `/admin/reset-db` | 200 | 401/403/200 | Acesso anônimo, cliente e administrador. Exclusão atômica |

O seed de contas fixas foi removido. Objetos inválidos, filtros não finitos, quantidades incompatíveis e JSON malformado retornam erros de cliente. Erros internos recebem mensagens sanitizadas. O reset verifica o papel persistido na mesma transação da exclusão e exige a troca explícita da senha para habilitar um administrador legado. O navegador não recebe permissão CORS para o reset, que também rejeita origens diferentes da API.

## Testes intermediários

| Lote | Verificação executada após o lote |
|---|---|
| Persistência, rotas e controllers | Matriz HTTP em processo Flask com saída 0 |
| Reforços de reset, migração e sanitização | Nove testes de regressão aprovados |
| Rotação da senha e preservação dos registros legados | Nove testes de regressão aprovados |
| Correção do contrato 404 e classificação da reauditoria | Matriz HTTP original e final com o caso de usuário inexistente, mais os checks obrigatórios da M3 |

Os registros sanitizados do plano aprovado, da confirmação humana e da checagem pós-pausa estão em `phase3-chat-approval.json` na área privada de evidências. O índice `phase3-batch-validation.json` aponta para as saídas originais de cada lote. O primeiro parecer e os critérios corretivos estão no [plano de correção](../../specs/milestones/milestone-fix-3.md).

## Reauditoria do candidato

| Finding | Classificação | Tratamento aplicado | Evidência |
|---|---|---|---|
| F-001 | FIXED | Rota administrativa responde 410 sem consultar o banco | Matriz HTTP e `test_privileged_reset_and_retired_query` |
| F-002 | FIXED | SQL com parâmetros de driver para valores. Filtros escolhem cláusulas fixas | Revisão de `models.py` e `test_plain_text_with_quotes_and_typed_errors` |
| F-003 | FIXED | Basic Auth e papel administrativo persistido. Reset autorizado dentro da transação | Matriz e testes de reset e rotação legada |
| F-004 | FIXED | Health omite chave, caminho do banco e debug | Matriz e teste de respostas públicas |
| F-005 | FIXED | Hash scrypt no cadastro e migração explícita com backup, rollback e idempotência | Testes de cadastro, migração e rollback |
| F-006 | FIXED | Configuração externa, debug desligado por padrão e seed exclusivamente de catálogo | Inspeção de `config.py` e `database.py`, contagem de contas novas na matriz |
| F-007 | FIXED | Conexão SQLite por contexto e teardown | Testes de ciclo de vida e pedidos concorrentes |
| F-008 | FIXED | Campos públicos do usuário selecionados explicitamente | Matriz e teste de ausência de senha e hash |
| F-009 | FIXED | Quantidades positivas inteiras, demanda agregada e estoque consistente em transação | Testes de pedido repetido, concorrência e rollback, além da matriz |
| F-010 | FIXED | Entrada Flask, configuração, rotas/representações, controllers e models separados | Estrutura e boot real |
| F-011 | FIXED | Uma consulta com junções para listar pedidos e itens | Teste de contagem de consultas e fallback do produto excluído na matriz |
| F-012 | FIXED | Fronteira de erro centralizada, resposta genérica e log sem valores da exceção | Teste de falha interna simulada |
| F-013 | FIXED | Validação de JSON, textos, números, IDs, filtros e estados | Testes de validação e de quantidades inválidas |

Correspondência confirmada em contexto independente no snapshot original: CS-02/F-011, CS-06/F-002, CS-07/F-006, CS-08/F-005 e CS-09/F-008. A revisão da correção e do aceite final é registrada pelo julgador independente no Harness.
