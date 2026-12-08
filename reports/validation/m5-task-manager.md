# M5 — Validação de task-manager-api

[A auditoria original](../audit-project-3.md) foi produzida com `refactor-arch` v1.2.0 para a revisão `33dc2d134a016fbcf23ba192f179b38131002d6af1fc498d2b684b6aee795bf3` e o snapshot `0a958ae60d3ab72a63d13f4de404bccb957aeb588305556fffed11bd295e4728`. A conferência independente por AST do inventário contou 22 operações explícitas em 14 caminhos. O relatório isolado foi preservado e recebeu uma errata explícita.

## Autorização, ambiente e reprodução

- A análise isolada usou 17 arquivos do alvo e 15 da skill somente para leitura. A autorização da Fase 3 foi vinculada ao snapshot e ao plano. O recibo privado `phase3-chat-approval.json` preserva os trechos primários e a confirmação pós-pausa. O relatório foi gravado depois do aceite e antes do primeiro lote.
- Python 3.14.4 com Flask 3.0.0, Flask-SQLAlchemy 3.1.1 e Flask-CORS 4.0.0 do manifesto. O baseline resolveu SQLAlchemy 2.1.10 e Werkzeug 3.1.9. O manifesto da aplicação permaneceu igual. A biblioteca padrão confirmou a depreciação de `datetime.utcnow()`. O baseline confirma o aviso de API legada de `Query.get`, agora substituído por `db.session.get` nos fluxos do candidato.
- [Matriz executável](m5-http-contracts.py). Com um interpretador que tenha as dependências, passe a raiz da aplicação como primeiro argumento e `baseline` ou `final` como segundo. O roteiro copia o código, abre um processo Flask em loopback, usa uma porta dinâmica e constrói SQLite e fixtures sintéticos. Ele compara as operações implícitas de `HEAD` e `OPTIONS` com o roteamento original e valida JSON e efeitos persistidos. Nenhum SMTP real é usado.
- A suíte nativa roda com `python -B -m unittest discover -s tests -v` a partir do root do projeto. O Harness registra comando, fingerprint, saída e SHA-256 para cada gate.

## Matriz de contratos

As 34 observações do original e as 41 do candidato cobrem todos os pares explícitos. Os resultados autorizados de sucesso preservam a representação original, exceto pelos campos e visibilidade indicados abaixo.

| Rotas | Contrato e efeito verificados |
|---|---|
| GET `/` e `/health` | Continuam públicas. Versão da API, mensagem, status e timestamp preservados. |
| POST `/login` | Mantém `message`, `user` e `token`. Token assinado com expiração substitui o identificador anterior. O usuário omite `password`. Credencial inválida retorna 401. Conta inativa com credencial válida retorna 403. |
| GET e POST `/users` | Listagem administrativa conserva `task_count`. Cadastro público básico mantém 201 e e-mail duplicado mantém 409. Cadastro privilegiado exige administrador. A resposta de cadastro omite `password`. |
| GET, PUT e DELETE `/users/<id>` e GET `/users/<id>/tasks` | Titular ou administrador acessa as projeções autorizadas, com `password` removido. Mudanças de papel e estado e exclusão de conta exigem administrador. A exclusão continua removendo as tarefas ligadas. |
| GET e POST `/tasks`, GET e PUT e DELETE `/tasks/<id>`, GET `/tasks/search` e GET `/tasks/stats` | Consultas e agregados usam escopo de titular e papel. Administrador mantém atribuição transversal e tarefas sem titular. Criação por usuário comum assume seu ID quando omitido. Transferência indevida não grava. Campos e cálculos de atraso mantidos por rota. |
| GET `/reports/summary` e GET `/reports/user/<id>` | Resumo global exclusivo de administrador. Relatório individual de titular ou administrador. Contagens, percentuais, janelas de sete dias e representação de tarefas em atraso preservados. |
| GET e POST `/categories`, PUT e DELETE `/categories/<id>` | Catálogo público sem `task_count`. Autenticados veem a contagem de tarefas em seu escopo, inclusive global para administradores. Escritas são administrativas. Excluir categoria continua desvinculando as tarefas associadas. |

Falhas de autenticação em operações protegidas retornam 401. Acesso direto fora do escopo de visibilidade retorna 404, e ação proibida em recurso visível retorna 403. Requisições inválidas são tratadas com respostas de cliente e falhas internas recebem 500 sanitizado. A conversão para horários UTC preserva os valores de armazenamento sem fuso e o formato JSON legado.

## Lotes e reauditoria

- Lote de configuração, autorização e extração de casos de uso. A matriz do candidato passou com 41 verificações.
- Lote de compatibilidade, notificação e seed. A matriz voltou a passar, e 13 regressões cobriram ownership, credenciais, concorrência, rollback, contagem de consultas e SMTP simulado. O índice privado `phase3-batch-validation.json` vincula os resultados às saídas de cada lote.
- A [revisão independente inicial](../../specs/milestones/milestone-fix-5.md) detectou o registro do parâmetro de busca pelo servidor Werkzeug. A correção substitui a saída de acesso por status HTTP e mantém as mensagens de boot. A regressão captura stdout e stderr dos dois entry points reais, confirma a busca autenticada e verifica a ausência dos dados brutos da requisição. A suíte final contém 14 testes.

| Finding | Classificação | Verificação |
|---|---|---|
| F-001 | FIXED | As quatro projeções de usuário omitiram a chave e o material de autenticação. Matriz HTTP e teste de projeções. |
| F-002 | FIXED | Bearer com prova de identidade e papel consultado a cada requisição. Casos negativos de escrita, concorrência e transferência. |
| F-003 | FIXED | Detalhes, busca, relatórios e estatísticas respeitam titular e papel. Catálogo público omite contagem. |
| F-004 | FIXED | Scrypt com sal individual, sem aceitar MD5 no login. Redefinição local manteve ID e papel e invalidou token anterior. |
| F-005 | FIXED | Chave Flask e credenciais SMTP externalizadas. Autenticação falha de forma segura sem chave. Serviço opt-in testado com transporte simulado. |
| F-006 | FIXED | Erros e logs da API e do SMTP omitem dados de domínio, stack e parâmetros. Logs de acesso dos entry points `python app.py` e `flask run` emitiram apenas o status para a busca autenticada. Testes com falhas sintéticas e subprocessos reais. |
| F-007 | FIXED | Debug desativado no boot padrão e loopback configurável. Boot real e erro 500 sanitizado. |
| F-008 | FIXED | Blueprints e modelos existentes preservados. Controladores concentram casos de uso, com configuração e erros na composição Flask. Matriz integral. |
| F-009 | FIXED | Carregamento de referências e agregações sem consultas por linha. Contagem independe da cardinalidade nos quatro endpoints medidos. |
| F-010 | FIXED | Guardas de JSON, tipos, datas, relações e filtros. Casos inválidos retornam 400, preservando ausência 404, mídia 415 e conflito 409. |
| F-011 | FIXED | `Task.is_overdue` centraliza a regra. Testes fixam o instante e cobrem ausência de prazo, fronteira e estados finais. |
| F-012 | FIXED | Seed restrito a banco novo, com dados sintéticos e transação única. Reexecução recusa arquivo existente, e falha simulada preserva zero linhas. |
