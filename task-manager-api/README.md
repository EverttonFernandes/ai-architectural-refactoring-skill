# Task Manager API

API Flask para tarefas, usuários, categorias e relatórios, com SQLite e Flask-SQLAlchemy.

## Executar localmente

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export TASK_MANAGER_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python app.py
```

A API usa `127.0.0.1:5000` por padrão. Configure `TASK_MANAGER_HOST`, `TASK_MANAGER_PORT` e `TASK_MANAGER_DATABASE` conforme o ambiente. O SQLite padrão é `instance/tasks.db`, inicializado na primeira operação que usa o banco. Preserve a chave de assinatura do ambiente entre reinícios.

## Acesso e credenciais

`POST /login` retorna um token assinado pelo servidor, válido por uma hora. Envie o token em `Authorization: Bearer <token>`. Usuários ativos, inclusive `manager`, acessam os próprios dados e tarefas. Administradores gerenciam atribuições, contas, categorias e o resumo global. O cadastro público cria contas com papel `user`. O catálogo público omite contagens de tarefas.

Crie um administrador local ou redefina a senha de uma conta existente com prompt oculto. As contas com hash MD5 precisam de redefinição antes de entrar. A redefinição preserva os papéis, IDs e vínculos e invalida tokens emitidos com a credencial anterior.

```bash
python -m flask --app app provision-admin --email admin@example.invalid --name "Admin local"
python -m flask --app app reset-password --email usuario@example.invalid
```

O serviço SMTP usa `TASK_MANAGER_SMTP_HOST`, `TASK_MANAGER_SMTP_USER`, `TASK_MANAGER_SMTP_PASSWORD` e a porta opcional `TASK_MANAGER_SMTP_PORT`. Ele é independente das rotas HTTP.

## Dados de demonstração e testes

```bash
python seed.py --database /caminho/novo/demo.db
python -B -m unittest discover -s tests -v
```

O seed cria um arquivo SQLite novo e recusa caminhos existentes. A carga grava todas as linhas na mesma transação. As contas de demonstração são sintéticas e usam senhas aleatórias. Para testar login em uma conta do seed, selecione o banco de demonstração em `TASK_MANAGER_DATABASE` e redefina sua credencial pelo comando local.
