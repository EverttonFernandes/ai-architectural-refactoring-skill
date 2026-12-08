## PHASE 1: PROJECT ANALYSIS

**Aplicação** `task-manager-api`, em `/mnt/audit`. A revisão Git original informada é `33dc2d134a016fbcf23ba192f179b38131002d6af1fc498d2b684b6aee795bf3`. A cópia não contém metadados Git para confirmar essa revisão. O snapshot informado é `0a958ae60d3ab72a63d13f4de404bccb957aeb588305556fffed11bd295e4728`. O SHA-256 local da lista ordenada de caminhos e hashes dos 17 arquivos foi `d64fd3d608bbe73688c0ab5a0697f7451acabfacbc05d44c6a7b08c7a50854c1`. O método usado para gerar o snapshot informado é desconhecido, portanto os dois identificadores ficam registrados separadamente.

**Inventário** 17 arquivos inventariados e 17 inspecionados pelo leitor seguro, com 1.177 linhas físicas. A skill e suas referências ficam fora dessa contagem.

| Grupo | Quantidade | Arquivos |
|---|---:|---|
| Raiz | 5 | `README.md`, `app.py`, `database.py`, `requirements.txt`, `seed.py` |
| Models | 4 | `models/__init__.py`, `models/category.py`, `models/task.py`, `models/user.py` |
| Routes | 4 | `routes/__init__.py`, `routes/report_routes.py`, `routes/task_routes.py`, `routes/user_routes.py` |
| Services | 2 | `services/__init__.py`, `services/notification_service.py` |
| Utils | 2 | `utils/__init__.py`, `utils/helpers.py` |

**Stack declarada.** `requirements.txt:1–6` fixa Flask `3.0.0`, Flask-SQLAlchemy `3.1.1`, Flask-CORS `4.0.0`, Marshmallow `3.20.1`, Requests `2.31.0` e python-dotenv `1.0.0`. Flask e Flask-CORS estão ligados à inicialização em `app.py:1–20`. Flask-SQLAlchemy está ligado por `database.py:1–3` e `app.py:11–16`. Marshmallow, Requests e python-dotenv só aparecem no manifesto. Python, SQLAlchemy subjacente, Werkzeug e SQLite têm versões de execução desconhecidas. O escopo não contém lockfile de dependências transitivas.

**Arquitetura e persistência.**

| Camada | Responsabilidade observada |
|---|---|
| Composição | `app.py:1–34` cria a aplicação, habilita CORS globalmente, inicializa o ORM, registra três blueprints sem prefixo adicional, declara raiz e saúde e executa `create_all()` no carregamento. A execução direta usa porta 5000. |
| Models | `Task` persiste tarefas em `tasks` com referências opcionais a `users` e `categories`, datas e tags armazenadas como texto delimitado. `User` persiste identidade, e-mail único, senha derivada, papel e estado ativo. `Category` é um catálogo compartilhado, sem campo de proprietário. Os três models serializam dados. `models/task.py:5–60`, `models/user.py:5–38`, `models/category.py:4–21`. |
| Routes | Os blueprints `tasks`, `users` e `reports` recebem entradas HTTP, consultam models e devolvem JSON. Os handlers de escrita controlam commits e rollbacks. Categorias compartilham o blueprint `reports`. A exclusão de usuário remove explicitamente suas tarefas na mesma operação de commit. `routes/user_routes.py:134–151`. |
| Services | `NotificationService` encapsula SMTP e mantém uma lista por instância. A notificação de atribuição tenta um envio para o usuário recebido e registra o evento em memória mesmo quando o envio retorna falha. A de atraso tenta um envio para o usuário recebido. A inspeção integral não encontrou consumidor do serviço, chamada ao serviço pelas rotas, envio em lote ou seletores de destinatários. O fan-out HTTP comprovado é zero no código auditado. `services/notification_service.py:4–48`. |
| Utils | `utils/helpers.py:9–116` reúne formatação, percentuais, validação e preparação de dados, além de um helper de log. `routes/report_routes.py:7` importa dois helpers, porém os handlers calculam e formatam os resultados diretamente. |
| Banco e ciclo de vida | URI `sqlite:///tasks.db`, sessão Flask-SQLAlchemy, criação de schema na inicialização e seed separado com exclusões e commits intermediários. O snapshot não contém banco materializado, migrações ou configuração explícita de enforcement de chaves estrangeiras. O efeito da exclusão de categoria sobre tarefas relacionadas precisa ser caracterizado no banco isolado. `app.py:11–16,30–31`, `models/task.py:13–21`, `routes/report_routes.py:211–223`, `seed.py:8–37,63–99`. |

**Inventário HTTP estático.** São 21 pares método/caminho da aplicação, distribuídos em 16 caminhos. Nas linhas abaixo, `HEAD` derivado de `GET` e `OPTIONS` automático são comportamentos esperados do roteamento Flask, pendentes de confirmação em execução. A rota estática padrão do Flask depende do comportamento do framework, e o inventário local não contém diretório `static`.

| Método e caminho | Declaração |
|---|---|
| `GET /`, `GET /health` | `app.py:26–28`, `22–24` |
| `GET /tasks`, `POST /tasks` | `routes/task_routes.py:11–63`, `85–154` |
| `GET /tasks/<int:task_id>`, `PUT /tasks/<int:task_id>`, `DELETE /tasks/<int:task_id>` | `routes/task_routes.py:65–83`, `156–223`, `225–238` |
| `GET /tasks/search`, `GET /tasks/stats` | `routes/task_routes.py:240–271`, `273–299` |
| `GET /users`, `POST /users` | `routes/user_routes.py:10–25`, `42–90` |
| `GET /users/<int:user_id>`, `PUT /users/<int:user_id>`, `DELETE /users/<int:user_id>` | `routes/user_routes.py:27–40`, `92–132`, `134–151` |
| `GET /users/<int:user_id>/tasks`, `POST /login` | `routes/user_routes.py:153–183`, `185–211` |
| `GET /reports/summary`, `GET /reports/user/<int:user_id>` | `routes/report_routes.py:12–101`, `103–155` |
| `GET /categories`, `POST /categories` | `routes/report_routes.py:157–165`, `167–188` |
| `PUT /categories/<int:cat_id>`, `DELETE /categories/<int:cat_id>` | `routes/report_routes.py:190–209`, `211–223` |

**Comandos documentados.** `README.md:5–13` lista `pip install -r requirements.txt`, `python seed.py` e `python app.py`. A inspeção não encontrou suíte, configuração de testes ou comando de CI. A avaliação ficou em leitura estática, sem execução de módulos, instalação, acesso de rede ou gravação.

# Architecture Audit Report

- **Project / root** — `task-manager-api`, `/mnt/audit`.
- **Source revision / snapshot** — revisão e snapshot informados registrados na Fase 1, com impressão digital local independente dos arquivos efetivamente presentes.
- **Skill revision** — `refactor-arch` v1.2.0 informada pelo solicitante.
- **Stack / versions / evidence** — Python e SQLite com versões de execução desconhecidas. Flask `3.0.0`, Flask-SQLAlchemy `3.1.1`, Flask-CORS `4.0.0` ligados ao código. Marshmallow `3.20.1`, Requests `2.31.0` e python-dotenv `1.0.0` declarados em `requirements.txt:1–6`.
- **Domain / current architecture / persistence** — API JSON de tarefas, usuários, categorias e relatórios. Composição Flask, blueprints, models SQLAlchemy, helpers e serviço SMTP sem ligação HTTP observada. Persistência local SQLite.
- **Files inventoried / analyzed / LOC** — 17 / 17 / 1.177 linhas físicas.
- **Scope / exclusions / limitations** — Fases 1 e 2. Linhas inclusivas, evidência estática e valores sensíveis redigidos. Referências da skill excluídas das métricas. Implantação, controles upstream, banco real e versões instaladas ficaram fora do alcance. Destino futuro condicionado à aprovação `../reports/audit-project-3.md`.

## Summary

| CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|
| 1 | 7 | 4 | 0 | 12 |

## Findings

### [F-001] [CRITICAL] Derivados de senha em respostas HTTP (AP-11)

- **File** — `models/user.py:16–32`, `routes/user_routes.py:27–40,74–90,124–132,185–211`.
- **Evidence** — `User.to_dict()` inclui o campo persistido `password`. Detalhe, criação, edição e login usam esse serializador. O detalhe chega à resposta após apenas localizar a conta.
- **Description** — A representação HTTP carrega material de verificação de credenciais.
- **Impact** — Uma leitura de conta entrega seu derivado de senha. A combinação de alcance direto e armazenamento rápido sem sal de F-004 justifica a severidade crítica.
- **Recommendation** — Definir projeções explícitas de usuário com campos permitidos e avaliar rotação de credenciais se houver histórico de exposição.
- **Planned transformation** — T11 no limite de serialização, separado da migração de senha.
- **Validation / contract considerations** — Verificar ausência do campo nas quatro respostas e manter os demais campos autorizados e os status de sucesso. A remoção da chave é uma mudança de schema.
- **Confidence / caveats** — Alta para o caminho estático. Histórico de acesso, reutilização de senhas e volume de contas são desconhecidos.

### [F-002] [HIGH] Mutações sem identidade, papel ou autorização por objeto (AP-04)

- **File** — `app.py:9–20`, `models/task.py:13–21`, `models/category.py:4–11`, `models/user.py:8–14,34–38`, `routes/task_routes.py:85–238`, `routes/user_routes.py:42–151,185–211`, `routes/report_routes.py:167–223`.
- **Evidence** — Login verifica senha e estado ativo, mas devolve um identificador com aparência de token, sem verificação posterior observada. A escrita de tarefas aceita atribuição por `user_id` e localiza alterações e exclusões pelo ID da tarefa. A API permite definir papel no cadastro, alterar senha, papel e estado de uma conta e excluir a conta com suas tarefas. As escritas no catálogo também chegam ao commit sem controle local de ação.
- **Description** — IDs e papéis persistidos descrevem dados. As rotas não vinculam esses dados a um principal verificado. Em tarefas, `user_id` prova atribuição, sem estabelecer por si só uma regra de propriedade. Categorias não têm proprietário no modelo.
- **Impact** — Requisições podem alcançar mudanças e exclusões de dados de terceiros e do catálogo compartilhado. A capacidade de alterar papéis é comprovada no banco, com uso posterior desses papéis em autorização ainda ausente.
- **Recommendation** — Validar identidade e estado ativo, definir permissões por operação e verificar escopo sobre o alvo e sobre a transferência de atribuição.
- **Planned transformation** — T04. Aplicar a política de mutações proposta abaixo e preservar os efeitos das ações autorizadas.
- **Validation / contract considerations** — Cobrir anônimo, conta inativa, próprio usuário, outro usuário e administrador, incluindo tarefas sem atribuição, transferência, exclusão conjunta e catálogo. Verificar ausência de efeitos nas recusas.
- **Confidence / caveats** — Alta para a ausência de controles no aplicativo. A matriz legítima de papéis e eventuais controles externos requerem confirmação.

### [F-003] [HIGH] Leituras pessoais e operacionais sem escopo (AP-04)

- **File** — `routes/task_routes.py:11–83,240–299`, `routes/user_routes.py:10–40,153–183`, `routes/report_routes.py:12–165`.
- **Evidence** — A listagem de usuários inclui e-mail, papel, estado e contagem de tarefas. A leitura de tarefas por usuário e o relatório individual usam o ID do caminho. O resumo expõe produtividade nominal e títulos de tarefas em atraso. Busca, detalhe e estatísticas de tarefas não aplicam escopo de identidade. O catálogo inclui contagens de tarefas por categoria.
- **Description** — O aplicativo aplica a mesma acessibilidade a catálogo, dados identificáveis e relatórios. O filtro `user_id` na busca seleciona registros e não demonstra autorização.
- **Impact** — Exposição transversal de dados pessoais, detalhes de tarefas e atividade operacional. F-001 cobre separadamente o material de credenciais.
- **Recommendation** — Deliberar quais leituras são públicas, quais pertencem ao titular e quais exigem privilégio transversal.
- **Planned transformation** — T04 com escopo de consulta e projeções por audiência, conforme opção abaixo.
- **Validation / contract considerations** — Verificar efeitos da mesma visibilidade em listagem, busca, detalhe, estatísticas, tarefas do usuário, resumo e relatório individual. Testar também contagens e metadados indiretos.
- **Confidence / caveats** — Alta para os dados retornados e a ausência de escopo local. A classificação de tarefas e métricas anônimas como públicas ou privadas depende de decisão humana.

### [F-004] [HIGH] Armazenamento inseguro de senhas (AP-02, subtipo)

- **File** — `models/user.py:11,27–32`, `routes/user_routes.py:61–65,74–78,114–117,185–205`, `seed.py:16–35`.
- **Evidence** — Criação, atualização e seed passam por MD5 direto sem sal. O login verifica o mesmo derivado. Cadastro e edição aceitam comprimento mínimo de quatro caracteres.
- **Description** — A persistência usa um digest rápido como verificador de senha.
- **Impact** — Uma cópia dos derivados oferece baixa resistência a adivinhação offline. Há derivação persistida e verificação ativa no aplicativo.
- **Recommendation** — Adotar derivação de senha com sal e custo ajustável, com estratégia explícita para contas existentes.
- **Planned transformation** — Remediação de armazenamento de credenciais associada a AP-02. Usar formatos identificáveis e selecionar rederivação após autenticação válida ou redefinição conforme o histórico de exposição.
- **Validation / contract considerations** — Cobrir contas legadas e novas, senha inválida, conta inativa, atualização e redefinição. Aprovar separadamente eventual mudança na política de comprimento e nos erros de cadastro.
- **Confidence / caveats** — Alta para o algoritmo e os chamadores. Conteúdo e estado do banco são desconhecidos.

### [F-005] [HIGH] Material de configuração sensível embutido (AP-02)

- **File** — `app.py:9–16`, `services/notification_service.py:4–25`.
- **Evidence** — A chave de configuração Flask é atribuída por literal no objeto ativo. O serviço SMTP contém configuração de autenticação literal, repassada ao login SMTP quando o método é chamado. Os valores ficaram redigidos.
- **Description** — Configuração sensível acompanha o código em dois limites distintos.
- **Impact** — Acopla os segredos às cópias da aplicação. A possibilidade de uso externo depende da validade dos valores e da ativação do serviço. Esse alcance condicional sustenta severidade alta.
- **Recommendation** — Externalizar e validar configuração por ambiente. Decidir rotação com base em origem e uso dos valores.
- **Planned transformation** — T02. Carregar SMTP somente onde houver integração autorizada e habilitada.
- **Validation / contract considerations** — Testar boot com configuração válida, tratamento de ausência e SMTP simulado. Confirmar que CRUD segue com zero envios.
- **Confidence / caveats** — Alta para os literais e seu destino no código. Validade, privilégio e utilização externa permanecem desconhecidos.

### [F-006] [HIGH] Dados de domínio e exceções em logs (AP-11, subtipo)

- **File** — `routes/task_routes.py:146–154`, `routes/user_routes.py:80–90`, `services/notification_service.py:12–25`, `utils/helpers.py:36–41`.
- **Evidence** — Criação de tarefa imprime título e criação de usuário imprime nome. Ambas registram exceção bruta em falhas. O serviço imprime destinatário ou exceção quando chamado. O helper imprime detalhes arbitrários se for usado.
- **Description** — Os pontos de log aceitam dados do usuário e diagnósticos brutos sem projeção segura.
- **Impact** — As rotas de criação dão alcance direto à exposição de metadados. Falhas de persistência podem carregar valores e parâmetros conforme driver e exceção. Logs centralizados ou retidos ampliariam a audiência.
- **Recommendation** — Usar eventos estruturados com operação, resultado, identificador permitido e correlação. Sanitizar diagnósticos na origem.
- **Planned transformation** — T11 para erros, respostas e logs de persistência e integração.
- **Validation / contract considerations** — Capturar logs de sucesso e falhas simuladas e verificar ausência de título, nome, destinatário, senha, derivado e parâmetros brutos. Preservar os status de erro caracterizados.
- **Confidence / caveats** — Alta para os campos impressos. Conteúdo exato de exceções, acesso a logs e uso do helper ou SMTP dependem de execução e implantação.

### [F-007] [HIGH] Inicialização documentada habilita depuração em todas as interfaces (AP-11)

- **File** — `README.md:5–13`, `app.py:30–34`.
- **Evidence** — O comando documentado `python app.py` executa `app.run` com `debug=True` e `host='0.0.0.0'`.
- **Description** — O modo de depuração fica embutido no caminho de inicialização direta.
- **Impact** — Falhas podem expor diagnósticos detalhados sobre aplicação e ambiente aos clientes com alcance de rede. A combinação é explícita no comando recomendado.
- **Recommendation** — Exigir habilitação explícita em desenvolvimento local e mapear erros inesperados para resposta sanitizada.
- **Planned transformation** — T11 com configuração na composição.
- **Validation / contract considerations** — Verificar boot e respostas de erro em cada modo aprovado. Preservar porta e opções de bind autorizadas. A página de depuração deixa de ser parte do comportamento padrão.
- **Confidence / caveats** — Alta para o caminho documentado. Alcance de rede e configuração efetiva de implantação não foram observados.

### [F-008] [HIGH] Handlers concentram transporte, regras e persistência (AP-05)

- **File** — `routes/task_routes.py:85–223`, `routes/user_routes.py:42–151`, `routes/report_routes.py:12–155`.
- **Evidence** — Escritas misturam validação, referências, mudanças no model, transação e serialização. Relatórios misturam consultas, janelas temporais, cálculo de métricas e estrutura JSON.
- **Description** — Mudanças independentes de regra, transação ou apresentação passam pela mesma função HTTP.
- **Impact** — Aumenta o custo de verificar mudanças em atribuição, exclusão conjunta e métricas. Cada uma dessas regras também depende de montagem da requisição para ser exercitada pelo caminho atual.
- **Recommendation** — Extrair casos de uso de escrita complexa e consultas de relatório. Manter os blueprints como adaptadores HTTP.
- **Planned transformation** — T05, iniciando com tarefas, exclusão de usuário e relatórios.
- **Validation / contract considerations** — Comparar JSON, status, commits, rollback e efeitos persistidos. Fixar o relógio nas verificações das janelas e dos atrasos.
- **Confidence / caveats** — Alta para o acoplamento. O ganho de desempenho pertence à validação de F-009.

### [F-009] [MEDIUM] Consultas crescem com a cardinalidade das coleções (AP-08)

- **File** — `routes/task_routes.py:14–59`, `routes/user_routes.py:10–25`, `models/task.py:20–21`, `routes/report_routes.py:53–68,157–165`.
- **Evidence** — Lista de tarefas consulta usuários e categorias dentro da iteração. Lista de usuários acessa a coleção relacionada para contar tarefas. Resumo consulta tarefas por usuário. Catálogo executa uma contagem por categoria.
- **Description** — O trabalho de leitura cresce por elemento ou referência distinta. O mapa de identidade pode reduzir consultas repetidas por chave em `get`.
- **Impact** — Custo de banco e materialização cresce com o volume, sobretudo para relatórios e listagens.
- **Recommendation** — Usar agregações agrupadas e carregamento apropriado das referências, respeitando o escopo de autorização.
- **Planned transformation** — T08.
- **Validation / contract considerations** — Medir consultas com cardinalidades diferentes e conferir as mesmas chaves, contagens zero, referências opcionais e ordem observada.
- **Confidence / caveats** — Alta para os caminhos dependentes da cardinalidade. Número efetivo de consultas e latência precisam de medição.

### [F-010] [MEDIUM] Validação incompleta da forma e dos tipos de entrada (AP-09)

- **File** — `routes/task_routes.py:85–144,156–213,240–266`, `routes/user_routes.py:42–65,92–125,185–202`, `routes/report_routes.py:167–202`.
- **Evidence** — Os handlers tratam JSON como objeto sem validar sua forma. Há operações de comprimento, comparação numérica, junção de tags, regex e conversão de filtros sem verificação uniforme de tipos. A edição de categoria testa presença de campos diretamente sobre o resultado da leitura JSON.
- **Description** — Entradas incompatíveis podem falhar antes do tratamento local ou chegar à persistência.
- **Impact** — Erros do cliente podem virar respostas 500 ou depender de coerções do runtime e do banco.
- **Recommendation** — Validar forma, tipo e nulabilidade na borda e preservar diferenças legítimas entre criação e edição parcial.
- **Planned transformation** — T09 com mapeamento de erros por T11.
- **Validation / contract considerations** — Cobrir JSON ausente, malformado ou com tipo incompatível, datas, tags, filtros numéricos e referências opcionais. Preservar `415` quando aplicável e os `400`, `404` e `409` já deliberados. Casos de entrada inválida que hoje resultam em `500` passam a `400` conforme aprovação.
- **Confidence / caveats** — Alta para as operações sem guarda. O status de cada caso depende do parser e do tratamento efetivo do framework.

### [F-011] [MEDIUM] Regra de atraso duplicada em models e rotas (AP-10)

- **File** — `models/task.py:50–60`, `routes/task_routes.py:30–39,71–80,281–287`, `routes/user_routes.py:171–180`, `routes/report_routes.py:30–43,132–135`.
- **Evidence** — A regra combina prazo anterior ao instante atual e exclusão de tarefas concluídas ou canceladas. Ela aparece no model e em seis trechos de rotas e relatórios.
- **Description** — A mesma classificação tem múltiplos pontos de implementação e leituras independentes do relógio.
- **Impact** — Uma alteração de regra ou de referência temporal pode gerar divergência entre detalhes, listagens e métricas.
- **Recommendation** — Reutilizar a regra do model e permitir um instante de referência explícito para operações que precisam de consistência.
- **Planned transformation** — T10.
- **Validation / contract considerations** — Testar prazo ausente, antes, no limite e depois do instante de referência, bem como estados concluído e cancelado. Preservar presença, tipo e nomes dos campos por endpoint.
- **Confidence / caveats** — Alta para a equivalência atual. Mudança de fuso ou formato temporal exigiria decisão própria.

### [F-012] [MEDIUM] Seed destrutivo com progresso parcial persistido (AP-11)

- **File** — `README.md:5–13`, `seed.py:2–14,16–37,39–63,65–99`.
- **Evidence** — O comando documentado para popular a base importa a aplicação, exclui tarefas, usuários e categorias e confirma a exclusão antes de inserir dados. Usuários e categorias também têm commits separados.
- **Description** — O seed de exemplo tem efeito de reset sobre a base configurada. Uma falha intermediária pode deixar o reset ou parte da carga persistidos.
- **Impact** — Rodar o comando novamente pode remover dados existentes. O alcance é o ciclo de vida local, o que sustenta severidade média.
- **Recommendation** — Documentar a substituição, direcionar a operação a banco descartável e tornar o reset e a carga atômicos. Usar credenciais sintéticas exclusivas do ambiente isolado.
- **Planned transformation** — T11 no limite transacional do comando.
- **Validation / contract considerations** — Testar carga em banco vazio, repetição deliberada e falha intermediária. O comportamento de CLI muda para exigir intenção explícita quando a operação substituir dados.
- **Confidence / caveats** — Alta para exclusões e commits. A classificação das contas do seed como credenciais de implantação não foi estabelecida.

## Unconfirmed candidates (not counted)

- **SQL não parametrizado** — A revisão estática não encontrou execução de SQL textual controlado por entrada. Em `routes/task_routes.py:240–266`, a interpolação monta o **valor do padrão** recebido por `.like()`, e os outros filtros usam expressões do ORM. Consultas por e-mail e IDs também usam comparações e métodos ORM em `routes/user_routes.py:67–69,105–112,185–202`. `%` e `_` podem influenciar a semântica da busca como curingas. A decisão de tratar esses caracteres como literais depende do contrato de busca. Nenhuma carga de teste foi usada.
- **AP-12, depreciação** — Candidatos: `Model.query.get(...)`, a interface `Model.query` e `datetime.utcnow()`. Há chamadas locais e Flask-SQLAlchemy `3.1.1` fixado, mas o escopo não traz versão instalada de Python ou SQLAlchemy, documentação aplicável ou marcadores locais de depreciação. Nenhuma ocorrência pôde ser classificada como depreciação comprovada. Com evidência aplicável, avaliar `db.session.get(Model, id)` para consultas por chave e uma política UTC que preserve a compatibilidade com datas persistidas e JSON.
- **Notificações** — O serviço tem uma tentativa por destinatário recebido e estado em memória por instância. Não foi encontrada ligação a requisições, seleção em lote, agendamento ou consumidor da lista. Fan-out HTTP, duplicação por retry e perda entre workers se tornariam candidatos caso aparecesse uma integração efetiva. Ativar envio nas rotas está fora da proposta.

## MVC target and incremental plan

1. **Preparar a linha de base.** Conferir novamente o inventário e a impressão digital, registrar a matriz HTTP em banco descartável e capturar formas de resposta, transações e efeitos colaterais. Revisar o ciclo de vida antes do boot, pois carregar `app.py` cria schema.
2. **Sanear os limites de saída e configuração.** Corrigir F-001, F-005, F-006 e F-007. Preservar o serviço SMTP como limite de integração e exercitá-lo com transporte simulado.
3. **Aplicar identidade, permissões e ciclo de senhas.** Implementar F-002, F-003 e F-004 com matriz de atores aprovada, projeções específicas e tratamento de contas existentes.
4. **Separar responsabilidades e estabilizar operações.** Tratar F-008 a F-012 em lotes. Preservar blueprints, models, sessão do ORM e serviço de notificação. Extrair casos de uso e consultas onde já há regras e transações significativas. Reutilizar a regra de atraso e caracterizar os DTOs JSON por rota.

## Risks, approved-scope proposal and expected contract changes

A opção proposta mantém públicos `GET /`, `GET /health` e os metadados do catálogo em `GET /categories`. Para o catálogo público, `task_count` fica sujeito à visibilidade das tarefas: a proposta é omiti-lo na resposta anônima e mantê-lo nas respostas autorizadas, contando apenas o escopo visível. `POST /login` continua público. Se o cadastro aberto for desejado, manter `POST /users` público para contas com papel básico e exigir administrador para provisionamento privilegiado. Tentativas de solicitar papel privilegiado sem permissão passam a `403`.

Para **tarefas**, a opção usa a atribuição atual como escopo de acesso aprovado. Usuários ativos podem criar tarefas para si e ler, editar e excluir as próprias tarefas atribuídas. Administradores mantêm operações transversais, incluindo criação sem atribuição, atribuição a terceiros e transferência. Se houver um fluxo legítimo de triagem compartilhada ou um papel `manager` com responsabilidades próprias, seus poderes precisam entrar expressamente na matriz. As mesmas restrições alcançam busca e estatísticas, inclusive seus totais.

Para **usuários e relatórios**, restringir listagem de contas e resumo nominal a administradores. Permitir ao titular ler seu perfil, tarefas e relatório individual, e editar os campos de perfil permitidos. Reservar papel, estado e exclusão de contas à administração, mantendo a exclusão conjunta de tarefas quando autorizada. Reservar também a escrita de categorias à administração. Essa opção preserva cadastro básico, autocuidado, gestão de tarefas atribuídas, administração transversal e catálogo público. Se houver publicação deliberada de tarefas ou de indicadores, aprovar os campos e a audiência antes de abrir essas projeções.

Os 21 pares método/caminho ficam preservados. A proposta introduz `401` em operações protegidas sem credencial válida, `403` para ações proibidas sobre recursos visíveis e `404` no acesso direto a tarefas ou perfis fora do escopo de visibilidade. O login preserva os resultados de credenciais inválidas e conta inativa e passa a emitir uma credencial verificável. Mudam também a chave de senha nas respostas, a presença de `task_count` no catálogo anônimo, o alcance de listas e métricas e os erros de entrada explicitados em F-010. Os status de sucesso, formatos autorizados, regras de atraso, commits e efeitos de exclusões autorizadas devem ser comparados com a linha de base.

O escopo proposto cobre F-001 a F-012. O principal risco para clientes é dependerem da leitura atual sem identidade, da seleção livre de papéis ou da visibilidade global de relatórios. A migração de senhas e credenciais exige tratamento explícito para clientes e contas já existentes. O destino futuro do relatório original é `../reports/audit-project-3.md`, condicionado à aprovação e à verificação de que a gravação não sobreporá um artefato anterior.

## Validation plan

- Em ambiente autorizado, usar banco descartável, dados sintéticos, porta isolada e transporte SMTP simulado. Registrar revisão, impressão digital, comandos, ambiente, código de saída e resultados. Se o boot ou a linha de base indispensável estiver indisponível, registrar `BLOCKED`.
- Antes de editar, observar o mapa real do Flask, métodos implícitos e ao menos um caso válido por par original. Registrar payload, status e efeito no banco, incluindo exclusão de usuário, exclusão de categoria com tarefas relacionadas, formatos de data, busca e diferenças entre projeções.
- Verificar por lote todos os casos dos findings, com ênfase em identidade, autorização, transferência, tarefas sem atribuição, agregados, falhas transacionais, ausência de dados sensíveis em saídas e zero envios SMTP pelas rotas.
- Ao final, repetir boot, testes aplicáveis e matriz completa. Registrar cada ID como `FIXED`, `REMAINING`, `NOT_APPLICABLE` ou `DEFERRED` com evidência. Manter o relatório de Fase 2 como registro histórico.

**Referências efetivamente abertas**

| Fase | Referência | Motivo |
|---|---|---|
| 1 e 2 | `SKILL.md` | Fluxo, invariantes, formato e aprovação |
| 1 | `project-analysis.md` | Escopo, contagens, versões e snapshot |
| 1 | `architecture-mapping.md` | Composição, rotas, persistência e efeitos |
| 1 e 2 | `flask-adapter.md` | Registro de blueprints, ORM e validação do boot |
| 2 | `anti-pattern-catalog.md` | Classificação e seleção de estratégias T |
| 2 | `severity-and-evidence.md` | Severidade, alcance e confiança |
| 2 | `audit-report-template.md` | Ordem e campos do relatório |
| 2 | `deprecated-apis.md` | Critério de comprovação por versão |
| 2 | `security-audit.md` | Identidade, dados, consultas e saídas |
| 2 | `mvc-guidelines.md` | Responsabilidades a preservar ou extrair |
| 2 | `validation-strategy.md` | Linha de base, matriz e critérios de encerramento |
| 2 | `refactoring-playbook.md`, abertura até o cabeçalho T01 | Confirmar o limite de leitura da fase. As estratégias foram selecionadas pelo índice do catálogo. |

## Decision requested

**AWAITING_APPROVAL.** Fases 1 e 2 concluídas em modo somente leitura.

Você aprova a Fase 3 para este projeto, com o escopo, a política de acesso e o plano apresentados?

## Conferência do inventário da M5

A análise isolada descreveu 21 pares HTTP em 16 caminhos. A tabela da própria análise contém todos os decoradores, e a contagem independente por AST confirmou 22 pares explícitos em 14 caminhos distintos. Os métodos automáticos e a rota estática do Flask ficam para o baseline em execução. O transcript e o relatório exibido continuam preservados sem edição.

A verificação com a biblioteca padrão do Python 3.14.4 confirmou o aviso de depreciação de `datetime.utcnow()`. A confirmação abrange as ocorrências no código para esse interpretador, sem executar a aplicação. A versão transitiva do SQLAlchemy e o comportamento das APIs de consulta ainda devem ser verificados no ambiente do baseline. Não houve confirmação de SQL Injection nas consultas ORM rastreadas.

Arquivos de evidência: `route-inventory.log`, `python-readonly.log` e `phase2-read-only.log`.
