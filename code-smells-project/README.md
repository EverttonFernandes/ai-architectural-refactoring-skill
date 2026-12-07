# code-smells-project

API de e-commerce em Python, Flask e SQLite. Execute os comandos a partir de `code-smells-project/`.

## Executar localmente

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

O servidor local usa `127.0.0.1:5000` e cria `loja.db` com o catálogo de exemplo no primeiro acesso a uma operação que usa o banco. Configure `LOJA_DATABASE`, `LOJA_HOST` e `LOJA_PORT` para mudar esses padrões. `LOJA_SECRET_KEY` é opcional para integrações que usam assinatura Flask.

## Migrar um banco legado

Com a instância parada, aponte `LOJA_DATABASE` para o banco e informe um caminho novo em diretório privado para o backup.

```bash
python -m flask --app app migrate-passwords --backup /caminho/privado/loja.pre-migracao.db
```

A migração preserva IDs, papéis e demais registros e converte as senhas para hashes scrypt. Uma nova execução informa que o banco já está migrado. O backup contém os dados originais, inclusive as senhas legadas. Mantenha-o com acesso restrito e aplique a política de retenção do ambiente.

## Administrar o banco

A aplicação inicia sem contas predefinidas. Provisione uma conta administrativa ou troque a senha de um administrador legado com o comando local abaixo. A senha é solicitada em prompt oculto. Cadastros HTTP recebem o papel `cliente`. O reset de um banco legado fica disponível ao administrador após a troca explícita da senha.

```bash
python -m flask --app app provision-admin --nome "Admin local" --email admin@example.invalid
```

`POST /admin/reset-db` usa HTTP Basic com o email e a senha do administrador persistido e exclui usuários, catálogo e pedidos de forma atômica. Use HTTPS se a requisição sair do loopback. Após um reset bem-sucedido, provisione novamente o administrador quando necessário. `POST /admin/query` responde com HTTP 410.

## Testar

```bash
python -B -m unittest discover -s tests -v
```
