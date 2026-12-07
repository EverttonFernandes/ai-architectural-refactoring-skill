# Architecture Audit Report

- Projeto e root: `code-smells-project/`.
- Revisão de origem: `33dc2d134a016fbcf23ba192f179b38131002d6af1fc498d2b684b6aee795bf3`.
- Snapshot SHA-256: `73578c900d635646c924ca596a2de90cbd691f4e55e185853e19149756378253`.
- Skill canônica: `v1.2.0`, revisão `9d2bde89ab420a2a2da7ede86873bacf370c2b3d138165d79503649700b767fe`.
- Stack: Python, Flask 3.1.1 e Flask-CORS 5.0.1 conforme `requirements.txt`. Persistência SQLite com `sqlite3` conforme `database.py`.
- Domínio: API de e-commerce para catálogo, usuários, pedidos e vendas. O entry point registra 19 operações HTTP. Os handlers em `controllers.py` chamam `models.py` e acessam a conexão global de `database.py`.
- Inventário: 6 arquivos de origem. Análise efetiva: `app.py` (88), `controllers.py` (292), `database.py` (86), `models.py` (314) e `requirements.txt` (2), total de 782 linhas.
- Escopo: revisão estática da aplicação original. O README local foi inventariado. A skill, aplicações irmãs, gabaritos, README raiz e relatórios anteriores ficaram fora dos arquivos analisados. As evidências omitem valores sensíveis.
- Referências consultadas: `project-analysis`, `architecture-mapping`, `flask-adapter`, `anti-pattern-catalog`, `severity-and-evidence`, `audit-report-template`, `deprecated-apis`, `security-audit`, `mvc-guidelines` e `validation-strategy`.

## Summary

| CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|
| 3 | 7 | 3 | 0 | 13 |

## Findings

### [F-001] [CRITICAL] Execução arbitrária de SQL (AP-03)

- Arquivo: `app.py:59-78`
- Evidência: A rota recebe uma consulta do corpo e a executa diretamente no banco.
- Descrição: Execução arbitrária de SQL no snapshot auditado.
- Impacto: Leitura ou alteração irrestrita de dados.
- Recomendação: Desativar a execução genérica e manter a rota como resposta 410.
- Transformação planejada: Desativar a execução genérica e manter a rota como resposta 410.
- Validação e contrato: Checar 410 e ausência de mutação no banco.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-002] [CRITICAL] Concatenação SQL (AP-03)

- Arquivo: `models.py:24-69, 89-168, 171-204, 275-299`
- Evidência: Operações de dados incorporam IDs, strings e filtros diretamente nas consultas.
- Descrição: Concatenação SQL no snapshot auditado.
- Impacto: Entradas HTTP podem alterar o significado das consultas.
- Recomendação: Vincular valores como parâmetros e selecionar apenas fragmentos de SQL fixos.
- Transformação planejada: Vincular valores como parâmetros e selecionar apenas fragmentos de SQL fixos.
- Validação e contrato: Conferir operações com texto entre aspas e filtros combinados.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-003] [CRITICAL] Reset sem autorização (AP-04)

- Arquivo: `app.py:47-57`
- Evidência: A rota exclui todas as linhas sem consultar identidade ou papel.
- Descrição: Reset sem autorização no snapshot auditado.
- Impacto: Perda integral de dados.
- Recomendação: Autenticar e verificar o papel administrativo persistido antes de excluir.
- Transformação planejada: Autenticar e verificar o papel administrativo persistido antes de excluir.
- Validação e contrato: 401 para identidade ausente ou inválida, 403 para cliente e 200 para administrador autorizado.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-004] [HIGH] Exposição de configuração na saúde (AP-11)

- Arquivo: `controllers.py:264-292`
- Evidência: A resposta inclui chave, caminho do banco e estado de depuração.
- Descrição: Exposição de configuração na saúde no snapshot auditado.
- Impacto: Exposição de informações operacionais e de uma chave da aplicação.
- Recomendação: Remover os campos internos e manter status, contagens e versão.
- Transformação planejada: Remover os campos internos e manter status, contagens e versão.
- Validação e contrato: Comparar a forma pública da resposta antes e depois.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-005] [HIGH] Senhas em texto simples (AP-02)

- Arquivo: `models.py:105-131`
- Evidência: Cadastro salva a senha recebida, e login compara o valor diretamente.
- Descrição: Senhas em texto simples no snapshot auditado.
- Impacto: Acesso ao banco revela credenciais reutilizáveis.
- Recomendação: Derivar hashes com scrypt e migrar senhas legadas localmente com backup.
- Transformação planejada: Derivar hashes com scrypt e migrar senhas legadas localmente com backup.
- Validação e contrato: Checar login, migração repetível, papel e IDs preservados.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-006] [HIGH] Segredos fixos e depuração ativada (AP-02)

- Arquivo: `app.py:6-9, 80-88; database.py:54-86`
- Evidência: Código configura uma chave fixa e cria contas com credenciais fixas no seed.
- Descrição: Segredos fixos e depuração ativada no snapshot auditado.
- Impacto: Instalações novas compartilham credenciais e expõem depuração por padrão.
- Recomendação: Ler configuração do ambiente, desativar debug por padrão e retirar o seed de contas.
- Transformação planejada: Ler configuração do ambiente, desativar debug por padrão e retirar o seed de contas.
- Validação e contrato: Verificar banco novo sem contas e fluxo explícito de provisionamento.
- Confiança: alta, baseada na leitura direta. A presença dos valores é confirmada. O escopo evidencia o seed e o ambiente local, sem evidência de implantação externa, motivo para manter HIGH no relatório original. Os testes de execução pertencem à Fase 3.

### [F-007] [HIGH] Conexão SQLite global (AP-07)

- Arquivo: `database.py:4-12, 54-86`
- Evidência: Uma conexão global ignora a proteção de thread.
- Descrição: Conexão SQLite global no snapshot auditado.
- Impacto: Requisições podem interferir nas transações umas das outras.
- Recomendação: Usar conexão por contexto Flask e fechamento no teardown.
- Transformação planejada: Usar conexão por contexto Flask e fechamento no teardown.
- Validação e contrato: Checar concorrência na compra e isolamento entre contextos.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-008] [HIGH] Credenciais na representação de usuário (AP-11)

- Arquivo: `models.py:72-103; controllers.py:128-144`
- Evidência: Listagem e detalhe serializam o campo senha.
- Descrição: Credenciais na representação de usuário no snapshot auditado.
- Impacto: Respostas expõem senhas, e uma troca isolada para hash manteria exposição.
- Recomendação: Selecionar campos permitidos e reservar hash à autenticação.
- Transformação planejada: Selecionar campos permitidos e reservar hash à autenticação.
- Validação e contrato: Checar as chaves retornadas em lista, detalhe e login.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-009] [HIGH] Validação e atomicidade de estoque (AP-09)

- Arquivo: `controllers.py:188-206; models.py:133-169`
- Evidência: Cada linha é validada isoladamente e a leitura de saldo precede a escrita sem reserva transacional.
- Descrição: Validação e atomicidade de estoque no snapshot auditado.
- Impacto: Quantidade incorreta, linhas repetidas ou concorrência podem comprometer saldo e preço.
- Recomendação: Validar quantidades, agregar demanda e efetuar validação e escrita em transação.
- Transformação planejada: Validar quantidades, agregar demanda e efetuar validação e escrita em transação.
- Validação e contrato: Verificar repetição de itens, saldo insuficiente, rollback e concorrência.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-010] [HIGH] Acoplamento HTTP, regras e persistência (AP-05)

- Arquivo: `controllers.py:24-96, 237-292; app.py:47-57`
- Evidência: Handlers combinam leitura do protocolo, validação, consultas e serialização.
- Descrição: Acoplamento HTTP, regras e persistência no snapshot auditado.
- Impacto: Uma mudança local tem impacto amplo e exige testes pela camada HTTP.
- Recomendação: Separar rotas, coordenação de operações e persistência, com configuração externa e erros centralizados.
- Transformação planejada: Separar rotas, coordenação de operações e persistência, com configuração externa e erros centralizados.
- Validação e contrato: Inspecionar dependências e rodar a matriz das 19 operações.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-011] [MEDIUM] Consultas N+1 em pedidos (AP-08)

- Arquivo: `models.py:171-233`
- Evidência: Cada pedido dispara consulta de itens, e cada item dispara consulta de produto.
- Descrição: Consultas N+1 em pedidos no snapshot auditado.
- Impacto: Quantidade de consultas cresce com o volume de resultados.
- Recomendação: Carregar pedidos, itens e nomes em uma consulta com junções.
- Transformação planejada: Carregar pedidos, itens e nomes em uma consulta com junções.
- Validação e contrato: Medir contagem de consultas e preservar agrupamento e produto ausente.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-012] [MEDIUM] Exceções e dados sensíveis em respostas e logs (AP-11)

- Arquivo: `app.py:68-78; controllers.py:7-10, 49-54, 124-126, 157-186, 208-225, 289-292`
- Evidência: Handlers devolvem texto da exceção e registram valores associados a contas.
- Descrição: Exceções e dados sensíveis em respostas e logs no snapshot auditado.
- Impacto: Falhas podem expor detalhes internos, segredos ou dados pessoais.
- Recomendação: Centralizar respostas de erro e manter somente diagnósticos sanitizados.
- Transformação planejada: Centralizar respostas de erro e manter somente diagnósticos sanitizados.
- Validação e contrato: Forçar uma falha interna sintética e conferir log e corpo.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

### [F-013] [MEDIUM] Validação incompleta de dados HTTP (AP-09)

- Arquivo: `controllers.py:24-54, 64-90, 111-126, 146-175, 188-206, 237-243`
- Evidência: Handlers atribuem tipos esperados implicitamente e convertem filtros sem tratar valores inválidos.
- Descrição: Validação incompleta de dados HTTP no snapshot auditado.
- Impacto: Solicitações malformadas geram falhas internas ou alterações inválidas.
- Recomendação: Validar forma e tipos antes da persistência, preservando as regras de entradas válidas.
- Transformação planejada: Validar forma e tipos antes da persistência, preservando as regras de entradas válidas.
- Validação e contrato: Checar objetos, booleanos, números fora do domínio e estados inválidos.
- Confiança: alta, baseada na leitura direta. Os testes de execução pertencem à Fase 3.

## Unconfirmed candidates (not counted)

A verificação estática de APIs descontinuadas não confirmou um achado aplicável às versões declaradas.

## MVC target and incremental plan

Isolar a configuração e o ciclo de vida do banco, separar o adaptador HTTP da coordenação e dos models, proceder por catálogo, usuários, pedidos e administração e conferir os contratos a cada lote.

## Risks, approved-scope proposal and expected contract changes

Conservar os métodos e caminhos públicos e o comportamento das operações válidas. A proposta inclui responder 410 em `/admin/query`, autenticar e autorizar `/admin/reset-db`, retirar campos internos e senhas das respostas e retornar erros seguros para entradas inválidas. O seed de contas deixa de ocorrer. A migração de senhas exige ação explícita em ambiente local com backup.

## Validation plan

Capturar o boot original e as 19 operações com SQLite descartável. Repetir a matriz após a refatoração, verificar regras e efeitos no banco e reavaliar cada finding pelo ID em evidência separada.

## Decision requested

Autorizar a gravação deste relatório e a execução da Fase 3 dentro do root, do snapshot e das mudanças de contrato propostos.
