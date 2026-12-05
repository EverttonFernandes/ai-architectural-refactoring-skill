# mba-ia-refactor-projects-skill
Skill de IA agnóstica de tecnologia para análise arquitetural automatizada, detecção de anti-patterns, auditoria de segurança e refatoração para o padrão MVC. Desenvolvida com Progressive Disclosure, Conditional Details, Spec-Driven Development e Harness Engineering. Projeto do MBA em Engenharia de Software com IA da Full Cycle.

## Análise Manual

**M1 — análise estática assistida, com os 25 achados aprovados pelo estudante.** O assistente levantou os achados. O estudante revisou os 15 achados iniciais, solicitou o complemento de segurança e aprovou o conjunto de 25 achados.

**Baseline de referência:** commit de importação `33dc2d134a016fbcf23ba192f179b38131002d6af1fc498d2b684b6aee795bf3`, proveniente do upstream `6d1ce6248c3e956801010a89d8bdaab48029bf30`. Os caminhos abaixo partem da raiz deste repositório e os intervalos são inclusivos. O inventário descreve o contrato declarado no código. Dependências não foram instaladas e as aplicações não foram iniciadas. Os comandos são candidatos a integrar o futuro baseline executável, após aprovação para a Fase 3.

### code-smells-project

**Inventário.** API de loja em Python, com Flask 3.1.1 e Flask-CORS 5.0.1 fixados em `requirements.txt`. `app.py` registra rotas, `controllers.py` trata requisições, `models.py` combina operações de domínio e SQL, e `database.py` inicializa SQLite local. Comando indicado pelo projeto: `python app.py`.

**Contrato estático.** Produtos: listar, buscar, obter, criar, editar e excluir. Usuários: listar, obter, cadastrar e autenticar. Pedidos: criar, listar globalmente ou por usuário e alterar status. A interface também declara relatório de vendas, consulta e reset administrativos, saúde e raiz. O pedido envolve produtos, itens e estoque, com persistência nas quatro tabelas definidas em `database.py`.

| ID | Severidade | Localização no snapshot | Evidência e impacto |
|---|---|---|---|
| CS-01 | HIGH | `code-smells-project/models.py:133-169` | O mesmo fluxo consulta disponibilidade, calcula total, grava o pedido e os itens, baixa estoque e confirma a transação. Regras de domínio ficam ligadas ao cursor SQLite, dificultando testá-las ou alterar a política de estoque isoladamente. |
| CS-02 | MEDIUM | `code-smells-project/models.py:203-232` | A listagem abre uma consulta por pedido e outra por item para obter o nome do produto. O número de consultas cresce com pedidos e itens, além da consulta inicial. |
| CS-03 | MEDIUM | `code-smells-project/models.py:235-254` | O relatório percorre a mesma tabela com cinco agregações separadas para contagem, faturamento e totais por situação. Isso adiciona consultas e leituras evitáveis para montar uma só resposta. |
| CS-04 | LOW | `code-smells-project/models.py:256-262` | Pontos de corte e percentuais de desconto aparecem como literais sem nomes que identifiquem as faixas. Revisar a regra exige interpretar os números no próprio cálculo. |
| CS-05 | LOW | `code-smells-project/app.py:83-88` | A mensagem de inicialização repete a porta no texto, separada do argumento de `app.run`. Uma mudança em só um deles torna a orientação de acesso incorreta. |

### ecommerce-api-legacy

**Inventário.** API de checkout de cursos em Node.js/Express. `package.json` declara Express `^4.18.2` e sqlite3 `^5.1.6`; o lockfile resolve `4.22.1` e `5.1.7`. `src/app.js` inicia o servidor e delega ao `AppManager` a inicialização do SQLite em memória e o registro dos handlers. `src/utils.js` concentra configuração e funções auxiliares. Comando declarado: `npm start`.

**Contrato estático.** `POST /api/checkout` recebe dados de usuário, curso e cartão e pode criar usuário, matrícula e pagamento. `GET /api/admin/financial-report` consolida cursos, matrículas, alunos e receita. `DELETE /api/users/:id` remove o registro de usuário.

| ID | Severidade | Localização no snapshot | Evidência e impacto |
|---|---|---|---|
| EC-01 | HIGH | `ecommerce-api-legacy/src/AppManager.js:37-76` | O handler concentra consulta de curso, criação de usuário, decisão de pagamento, escrita em múltiplas tabelas e resposta HTTP. Exercitar a regra do checkout isoladamente exige atravessar callbacks ligados ao banco e à camada HTTP. |
| EC-02 | MEDIUM | `ecommerce-api-legacy/src/AppManager.js:83-106` | O relatório consulta matrículas para cada curso e busca usuário e pagamento para cada matrícula. O volume de consultas cresce em dois níveis do relatório. |
| EC-03 | MEDIUM | `ecommerce-api-legacy/src/AppManager.js:29-48` | O cartão é checado apenas quanto à presença e depois tratado como string. Um valor JSON presente de outro tipo pode chegar a `startsWith` e falhar em vez de receber a resposta prevista de validação. |
| EC-04 | LOW | `ecommerce-api-legacy/src/AppManager.js:28-35` | Nomes locais como `u`, `e`, `p` e `cc` perdem o significado dos campos logo na entrada do handler, dificultando acompanhar seu uso no restante do fluxo. |
| EC-05 | LOW | `ecommerce-api-legacy/src/AppManager.js:112-115` | A propriedade `paid` recebe o valor numérico do pagamento ou zero. O nome sugere um booleano e obscurece o significado do campo. O nome externo `paid` e seu tipo numérico fazem parte do contrato HTTP observado e devem ser preservados. |

### task-manager-api

**Inventário.** API de tarefas em Python com Flask 3.0.0 e Flask-SQLAlchemy 3.1.1 fixados em `requirements.txt`. `app.py` inicializa SQLAlchemy com SQLite local e registra três blueprints. Os modelos ficam em `models/`, os handlers em `routes/` e há módulos auxiliares em `services/` e `utils/`. `seed.py` é separado do entry point. Comando indicado pelo projeto: `python app.py`.

**Contrato estático.** Tarefas: listar, obter, criar, editar, excluir, buscar e obter estatísticas. Usuários: listar, obter, criar, editar, excluir, listar tarefas por usuário e login. Há CRUD de categorias, relatório consolidado, relatório por usuário, saúde e raiz.

| ID | Severidade | Localização no snapshot | Evidência e impacto |
|---|---|---|---|
| TM-01 | HIGH | `task-manager-api/routes/report_routes.py:12-101` | O handler de resumo consulta vários modelos, calcula atrasos e produtividade e formata o contrato JSON. A agregação de negócio fica acoplada a SQLAlchemy e Flask, dificultando testar ou reaproveitar os cálculos sem o handler. |
| TM-02 | MEDIUM | `task-manager-api/routes/task_routes.py:41-59` | Dentro do laço de tarefas, o handler resolve usuário e categoria a partir de suas chaves. Quando as entidades não estão na sessão, o número de consultas pode crescer com a listagem. |
| TM-03 | MEDIUM | `task-manager-api/routes/task_routes.py:96-114`; `task-manager-api/routes/task_routes.py:166-184` | Criação e edição repetem limites de título, estados aceitos e faixa de prioridade. Uma mudança em apenas um handler pode fazer o mesmo valor ser aceito em um fluxo e rejeitado no outro. |
| TM-04 | LOW | `task-manager-api/models/task.py:45-48` | O parâmetro `p` do validador não expressa que o dado representa a prioridade, reduzindo a clareza isolada da função. |
| TM-05 | LOW | `task-manager-api/routes/report_routes.py:24-28`; `task-manager-api/routes/report_routes.py:83-89` | Os nomes `p1` a `p5` indicam a prioridade numérica contada; o significado de negócio de cada contador, como `critical` ou `minimal`, aparece apenas nos rótulos da resposta. |

### Complemento de segurança

As evidências abaixo foram examinadas no mesmo snapshot, por leitura estática. Valores de credenciais, hashes e dados sensíveis foram omitidos. A presença de um valor embutido no legado não comprova que ele seja válido em um ambiente real.

| ID | Severidade | Localização no snapshot | Evidência e impacto |
|---|---|---|---|
| CS-06 | CRITICAL | `code-smells-project/controllers.py:167-176`; `code-smells-project/models.py:105-112` | O login repassa os campos JSON de e-mail e senha ao modelo, que concatena ambos em uma instrução SQL. A entrada deixa de ser tratada apenas como dado, comprometendo a consulta que decide a autenticação. |
| CS-07 | HIGH | `code-smells-project/app.py:5-9` | A chave de configuração do Flask é definida por literal versionado. Instâncias que reutilizarem esse valor compartilham um segredo previsível para mecanismos que dependam dessa chave. |
| CS-08 | CRITICAL | `code-smells-project/models.py:105-112`; `code-smells-project/models.py:122-130` | O cadastro persiste diretamente a senha recebida e a autenticação compara o valor original. Uma cópia do banco pode revelar credenciais sem exigir recuperação de hash. |
| CS-09 | CRITICAL | `code-smells-project/models.py:72-102`; `code-smells-project/controllers.py:128-140` | As respostas de listagem e detalhe de usuários retornam o valor armazenado no campo de senha. Nesse projeto, trata-se de senha em texto claro, conforme CS-08. Corrigir o armazenamento sozinho não elimina a exposição do campo. |
| EC-06 | HIGH | `ecommerce-api-legacy/src/utils.js:2-7` | A configuração versionada inclui uma senha de banco e uma chave de gateway como literais. O código expõe esses valores a quem tem acesso à fonte. A inspeção estática não comprova uso da senha pela instância SQLite. |
| EC-07 | HIGH | `ecommerce-api-legacy/src/AppManager.js:28-33`; `ecommerce-api-legacy/src/AppManager.js:43-48` | O checkout envia aos logs o valor completo recebido no campo de cartão e a chave configurada do gateway. A exposição ocorre antes da decisão de pagamento e pode propagar dados sensíveis para a infraestrutura de logs. |
| EC-08 | HIGH | `ecommerce-api-legacy/src/utils.js:17-23`; `ecommerce-api-legacy/src/AppManager.js:66-71` | O cadastro no checkout armazena uma transformação determinística que repete um prefixo Base64 e trunca o resultado. Isso não oferece proteção criptográfica de senha e reduz a informação usada na derivação. |
| TM-06 | HIGH | `task-manager-api/models/user.py:16-25`; `task-manager-api/routes/user_routes.py:27-40`; `task-manager-api/routes/user_routes.py:85-86`; `task-manager-api/routes/user_routes.py:127-130`; `task-manager-api/routes/user_routes.py:207-211` | O serializador inclui o hash no campo `password`, que chega às respostas de detalhe, criação, edição e login. Quem tem acesso a essas respostas pode obter material para tentativas de recuperação offline. |
| TM-07 | HIGH | `task-manager-api/models/user.py:27-32`; `task-manager-api/routes/user_routes.py:74-82` | A senha é armazenada como MD5 sem sal e confirmada pelo mesmo cálculo. O algoritmo rápido e determinístico facilita a verificação offline de palpites e produz o mesmo hash para senhas iguais. |
| TM-08 | HIGH | `task-manager-api/services/notification_service.py:6-17` | O serviço mantém um par de credenciais SMTP no código e o encaminha à autenticação do cliente. A origem versionada dificulta isolar a credencial por ambiente e restringir seu acesso. |

**Revisão humana de M1.** O estudante declarou: “Aprovo os findings da Milestone 1.” A confirmação abrange CS-01–09, EC-01–08 e TM-01–08, contra o baseline acima. A correção pedida pelo julgador em TM-05 acrescenta uma referência e explicita a distinção entre prioridade numérica e rótulo, preservando o achado aprovado. Este material deve ficar fora das execuções avaliadas da skill. Os achados documentam o comportamento observado. Qualquer mudança futura no contrato HTTP, inclusive no tratamento de campos sensíveis, requer revisão e autorização próprias.
