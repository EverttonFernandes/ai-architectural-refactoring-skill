# ecommerce-api-legacy

API Node.js/Express para checkout de cursos e relatório financeiro. O SQLite roda em memória, com catálogo e um registro de demonstração sem credenciais. Os dados duram enquanto o processo estiver ativo.

## Executar

```bash
npm ci
npm start
```

A porta padrão é 3000. Use `PORT` para configurá-la. Injete credenciais distintas pelo ambiente de execução para as rotas administrativas.

| Variável | Permissão |
|---|---|
| `LMS_REPORT_TOKEN` | Ler `GET /api/admin/financial-report` |
| `LMS_DELETE_TOKEN` | Executar `DELETE /api/users/:id` |

Envie a credencial correspondente em `Authorization: Bearer <token>`. A exclusão de um usuário com matrículas retorna `409` e preserva o histórico financeiro.

O checkout usa `usr`, `eml`, `pwd`, `c_id` e `card`. A senha comprova a titularidade para contas existentes. O pagamento segue a simulação local do desafio. Use dados sintéticos. `students[].paid` é o valor do pagamento encontrado, ou zero quando ausente. `revenue` soma apenas pagamentos com status `PAID`.

Os exemplos estão em [api.http](api.http).

## Testar

```bash
npm test
```
